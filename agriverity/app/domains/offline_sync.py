"""Offline-First PWA Synchronisation & Domain Conflict Resolution domain.

Implements:
- Client-generated UUID idempotency (duplicate uploads are recognised safely)
- Measurement conflict detection (never silently overwrites conflicting field measurements)
- Explicit human/domain conflict resolution ('kept_existing', 'accepted_incoming', 'merged_both')
"""
from __future__ import annotations

import json
from typing import Any
from fastapi import HTTPException

from ..db import connect, transaction
from .common import loss_pct, normalize_unit, now_iso, parse_json_fields, write_audit_and_outbox
from .loss_diagnosis import create_loss_assessment
from .observations import _check_anomaly, create_observation
from .traceability import append_lot_event


def sync_offline_batch(
    device_id: str, operations: list[dict[str, Any]], actor: dict[str, Any]
) -> dict[str, Any]:
    applied: list[dict[str, Any]] = []
    duplicates: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []

    for op in operations:
        cuuid = op["client_uuid"]
        etype = op["entity_type"]
        payload = dict(op["payload"])
        payload["client_uuid"] = cuuid

        try:
            if etype == "loss_assessment":
                with connect() as c:
                    existing = c.execute(
                        "SELECT * FROM loss_assessments WHERE client_uuid=?", (cuuid,)
                    ).fetchone()
                if existing:
                    ex = parse_json_fields(dict(existing))
                    if (
                        float(ex["initial_quantity"]) == float(payload.get("initial_quantity", 0))
                        and float(ex["remaining_quantity"]) == float(payload.get("remaining_quantity", 0))
                    ):
                        duplicates.append({"client_uuid": cuuid, "record_id": ex["id"], "status": "idempotent_duplicate"})
                    else:
                        conflict = _record_conflict(
                            cuuid,
                            etype,
                            ex["id"],
                            ex,
                            payload,
                            "Conflicting field quantities for same client_uuid; preserved both for review.",
                            actor,
                        )
                        conflicts.append(conflict)
                    continue
                rec = create_loss_assessment(payload, actor)
                applied.append({"client_uuid": cuuid, "entity_type": etype, "record_id": rec["id"]})

            elif etype == "observation":
                with connect() as c:
                    existing = c.execute(
                        "SELECT * FROM observations WHERE client_uuid=?", (cuuid,)
                    ).fetchone()
                if existing:
                    ex = dict(existing)
                    if float(ex["value"]) == float(payload.get("value", 0)) and ex["unit"] == payload.get("unit"):
                        duplicates.append({"client_uuid": cuuid, "record_id": ex["id"], "status": "idempotent_duplicate"})
                    else:
                        conflict = _record_conflict(
                            cuuid,
                            etype,
                            ex["id"],
                            ex,
                            payload,
                            f"Conflicting measurement values ({ex['value']} vs {payload.get('value')}) for client_uuid.",
                            actor,
                        )
                        conflicts.append(conflict)
                    continue
                rec = create_observation(payload, actor)
                applied.append({"client_uuid": cuuid, "entity_type": etype, "record_id": rec["id"]})

            elif etype == "lot_event":
                lot_id = int(payload.pop("lot_id"))
                rec = append_lot_event(lot_id, payload, actor)
                applied.append({"client_uuid": cuuid, "entity_type": etype, "record_id": rec["id"]})

        except Exception as exc:
            errors.append({"client_uuid": cuuid, "entity_type": etype, "error": str(exc)})

    return {
        "device_id": device_id,
        "synced_at": now_iso(),
        "applied_count": len(applied),
        "duplicate_count": len(duplicates),
        "conflict_count": len(conflicts),
        "error_count": len(errors),
        "applied": applied,
        "duplicates": duplicates,
        "conflicts": conflicts,
        "errors": errors,
    }


def _record_conflict(
    client_uuid: str,
    entity_type: str,
    existing_id: int,
    existing_payload: dict[str, Any],
    incoming_payload: dict[str, Any],
    reason: str,
    actor: dict[str, Any],
) -> dict[str, Any]:
    ts = now_iso()
    with transaction() as c:
        cur = c.execute(
            """INSERT INTO sync_conflicts(
                client_uuid, entity_type, existing_record_id, existing_payload_json,
                incoming_payload_json, conflict_reason, resolution_status, created_at
            ) VALUES(?, ?, ?, ?, ?, ?, 'open', ?)""",
            (
                client_uuid,
                entity_type,
                existing_id,
                json.dumps(existing_payload, default=str),
                json.dumps(incoming_payload, default=str),
                reason,
                ts,
            ),
        )
        cid = cur.lastrowid
        write_audit_and_outbox(
            c,
            actor["id"],
            "sync_conflict_detected",
            "sync_conflict",
            cid,
            {"client_uuid": client_uuid, "entity_type": entity_type, "reason": reason},
            actor_role=actor.get("role", ""),
            outbox_event="sync.conflict_detected",
            ts=ts,
        )
    return {
        "conflict_id": cid,
        "client_uuid": client_uuid,
        "entity_type": entity_type,
        "existing_record_id": existing_id,
        "conflict_reason": reason,
        "resolution_status": "open",
    }


def list_conflicts(status: str = "") -> list[dict[str, Any]]:
    with connect() as c:
        if status:
            rows = c.execute(
                "SELECT * FROM sync_conflicts WHERE resolution_status=? ORDER BY id DESC", (status,)
            ).fetchall()
        else:
            rows = c.execute("SELECT * FROM sync_conflicts ORDER BY id DESC").fetchall()
    return [parse_json_fields(dict(r)) for r in rows]


def resolve_conflict(
    conflict_id: int, resolution: str, notes: str, actor: dict[str, Any]
) -> dict[str, Any]:
    with connect() as c:
        row = c.execute("SELECT * FROM sync_conflicts WHERE id=?", (conflict_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Sync conflict not found.")
    conflict = parse_json_fields(dict(row))
    if conflict["resolution_status"] != "open":
        raise HTTPException(409, "Conflict is already resolved.")

    ts = now_iso()
    incoming = conflict["incoming_payload"]
    if resolution == "accepted_incoming" and conflict["entity_type"] == "observation":
        val = float(incoming["value"])
        unit = incoming["unit"]
        norm_val, norm_unit = normalize_unit(val, unit)
        with connect() as c:
            obs_row = c.execute(
                "SELECT device_id, property FROM observations WHERE id=?",
                (conflict["existing_record_id"],),
            ).fetchone()
            dev_row = (
                c.execute("SELECT * FROM sensor_devices WHERE id=?", (obs_row["device_id"],)).fetchone()
                if obs_row and obs_row["device_id"]
                else None
            )
        prop = incoming.get("property") or (obs_row["property"] if obs_row else "")
        q_status, anom = _check_anomaly(prop, norm_val, dict(dev_row) if dev_row else None)
        with transaction() as c:
            c.execute(
                "UPDATE observations SET value=?, unit=?, normalized_value=?, normalized_unit=?, "
                "quality_status=?, anomaly_reason=?, sync_version=sync_version+1, updated_at=? WHERE id=?",
                (val, unit, norm_val, norm_unit, q_status, anom, ts, conflict["existing_record_id"]),
            )
    elif resolution == "accepted_incoming" and conflict["entity_type"] == "loss_assessment":
        init_q = float(incoming["initial_quantity"])
        rem_q = float(incoming["remaining_quantity"])
        pct = loss_pct(init_q, rem_q)
        lqty = round(init_q - rem_q, 4)
        with transaction() as c:
            c.execute(
                "UPDATE loss_assessments SET initial_quantity=?, remaining_quantity=?, physical_loss_qty=?, "
                "physical_loss_pct=?, estimated_value_loss=?, quality_grade_before=?, quality_grade_after=?, "
                "cause=?, updated_at=? WHERE id=?",
                (
                    init_q,
                    rem_q,
                    lqty,
                    pct,
                    float(incoming.get("estimated_value_loss", 0)),
                    incoming.get("quality_grade_before", ""),
                    incoming.get("quality_grade_after", ""),
                    incoming.get("cause", ""),
                    ts,
                    conflict["existing_record_id"],
                ),
            )
    elif resolution == "merged_both" and conflict["entity_type"] == "observation":
        copy_payload = dict(incoming)
        copy_payload["client_uuid"] = f"{conflict['client_uuid']}-merged-{conflict_id}"
        create_observation(copy_payload, actor)
    elif resolution == "merged_both" and conflict["entity_type"] == "loss_assessment":
        copy_payload = dict(incoming)
        copy_payload["client_uuid"] = f"{conflict['client_uuid']}-merged-{conflict_id}"
        create_loss_assessment(copy_payload, actor)

    with transaction() as c:
        c.execute(
            "UPDATE sync_conflicts SET resolution_status=?, resolved_by=?, resolution_notes=?, resolved_at=? WHERE id=?",
            (resolution, actor["id"], notes, ts, conflict_id),
        )
        write_audit_and_outbox(
            c,
            actor["id"],
            "sync_conflict_resolved",
            "sync_conflict",
            conflict_id,
            {"resolution": resolution, "notes": notes},
            actor_role=actor.get("role", ""),
            ts=ts,
        )
    with connect() as c:
        return parse_json_fields(dict(c.execute("SELECT * FROM sync_conflicts WHERE id=?", (conflict_id,)).fetchone()))
