"""Agricultural Lot Traceability & GS1 EPCIS 2.0 Interoperability domain."""
from __future__ import annotations

import json
import sqlite3
from typing import Any, Optional
from fastapi import HTTPException

from ..db import connect, transaction
from .common import (
    SUPPLY_CHAIN_EVENT_TYPES,
    now_iso,
    parse_json_fields,
    sha256_hex,
    write_audit_and_outbox,
)


def list_lots(project_id: Optional[int] = None, limit: int = 200) -> list[dict[str, Any]]:
    with connect() as c:
        if project_id is not None:
            lots = c.execute(
                "SELECT * FROM agricultural_lots WHERE project_id=? ORDER BY id DESC LIMIT ?",
                (project_id, max(1, min(limit, 500))),
            ).fetchall()
        else:
            lots = c.execute(
                "SELECT * FROM agricultural_lots ORDER BY id DESC LIMIT ?",
                (max(1, min(limit, 500)),),
            ).fetchall()
        events = c.execute(
            "SELECT * FROM supply_chain_events ORDER BY occurred_at ASC, id ASC"
        ).fetchall()
    ev_by_lot: dict[int, list[dict[str, Any]]] = {}
    for e in events:
        ed = parse_json_fields(dict(e))
        ev_by_lot.setdefault(ed["lot_id"], []).append(ed)
    out = []
    for row in lots:
        d = dict(row)
        d["events"] = ev_by_lot.get(d["id"], [])
        out.append(d)
    return out


def get_lot(lot_id: int) -> Optional[dict[str, Any]]:
    with connect() as c:
        row = c.execute("SELECT * FROM agricultural_lots WHERE id=?", (lot_id,)).fetchone()
        if not row:
            return None
        events = c.execute(
            "SELECT * FROM supply_chain_events WHERE lot_id=? ORDER BY occurred_at ASC, id ASC",
            (lot_id,),
        ).fetchall()
        obs = c.execute(
            "SELECT * FROM observations WHERE lot_id=? ORDER BY observed_at DESC LIMIT 50",
            (lot_id,),
        ).fetchall()
    d = dict(row)
    d["events"] = [parse_json_fields(dict(e)) for e in events]
    d["observations"] = [dict(o) for o in obs]
    return d


def create_lot(data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    ts = now_iso()
    code = data["code"].strip()
    qty = float(data["quantity"])
    qr_payload = json.dumps(
        {
            "protocol": "agriverity:lot:v1",
            "lot_code": code,
            "commodity": data["commodity"],
            "origin": data.get("origin", ""),
            "fingerprint": sha256_hex(f"{code}:{data['commodity']}:{ts}")[:16],
        },
        separators=(",", ":"),
    )
    try:
        with transaction() as c:
            cur = c.execute(
                """INSERT INTO agricultural_lots(
                    org_id, project_id, code, commodity, variety, quantity, current_quantity,
                    unit, origin, current_location, owner, quality_grade, status, qr_payload,
                    created_at, updated_at
                ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?, ?)""",
                (
                    actor.get("org_id"),
                    data.get("project_id"),
                    code,
                    data["commodity"],
                    data.get("variety", ""),
                    qty,
                    qty,
                    data.get("unit", "kg"),
                    data.get("origin", ""),
                    data.get("current_location") or data.get("origin", ""),
                    data.get("owner", actor["id"]),
                    data.get("quality_grade", "A"),
                    qr_payload,
                    ts,
                    ts,
                ),
            )
            lid = cur.lastrowid
            biz_step, disp = SUPPLY_CHAIN_EVENT_TYPES["lot_created"]
            c.execute(
                """INSERT INTO supply_chain_events(
                    lot_id, event_type, epcis_biz_step, epcis_disposition, occurred_at,
                    location, quantity, unit, actor, notes, evidence_ids_json,
                    sensor_snapshot_json, created_at
                ) VALUES(?, 'lot_created', ?, ?, ?, ?, ?, ?, ?, 'Lot registered in AgriVerity', '[]', '{}', ?)""",
                (
                    lid,
                    biz_step,
                    disp,
                    ts,
                    data.get("origin", ""),
                    qty,
                    data.get("unit", "kg"),
                    actor["id"],
                    ts,
                ),
            )
            write_audit_and_outbox(
                c,
                actor["id"],
                "created",
                "lot",
                lid,
                {"code": code, "commodity": data["commodity"], "quantity": qty},
                actor_role=actor.get("role", ""),
                org_id=actor.get("org_id"),
                outbox_event="lot.created",
                ts=ts,
            )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, f"Lot with code '{code}' already exists.") from exc
    return get_lot(lid)


def append_lot_event(lot_id: int, data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    lot = get_lot(lot_id)
    if not lot:
        raise HTTPException(404, "Lot not found")

    ev_type = data["event_type"].strip()
    biz_step, disp = SUPPLY_CHAIN_EVENT_TYPES.get(
        ev_type,
        ("urn:epcglobal:cbv:bizstep:inspecting", "urn:epcglobal:cbv:disp:in_progress"),
    )
    ts = now_iso()
    occurred_at = data.get("occurred_at") or ts
    location = data.get("location") or lot["current_location"]
    event_qty = data.get("quantity")
    new_current_qty = lot["current_quantity"]
    if ev_type == "loss_recorded" and event_qty is not None:
        new_current_qty = max(0.0, round(float(lot["current_quantity"]) - float(event_qty), 4))
    elif ev_type == "weight_recorded" and event_qty is not None:
        new_current_qty = float(event_qty)

    with transaction() as c:
        cur = c.execute(
            """INSERT INTO supply_chain_events(
                lot_id, event_type, epcis_biz_step, epcis_disposition, occurred_at,
                location, quantity, unit, actor, notes, evidence_ids_json,
                sensor_snapshot_json, created_at
            ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                lot_id,
                ev_type,
                biz_step,
                disp,
                occurred_at,
                location,
                event_qty,
                data.get("unit") or lot["unit"],
                data.get("actor") or actor["id"],
                data.get("notes", ""),
                json.dumps(data.get("evidence_ids", [])),
                json.dumps(data.get("sensor_snapshot", {})),
                ts,
            ),
        )
        eid = cur.lastrowid
        c.execute(
            "UPDATE agricultural_lots SET current_location=?, current_quantity=?, updated_at=? WHERE id=?",
            (location, new_current_qty, ts, lot_id),
        )
        write_audit_and_outbox(
            c,
            actor["id"],
            "event_appended",
            "lot",
            lot_id,
            {"event_id": eid, "event_type": ev_type, "location": location, "quantity": event_qty},
            actor_role=actor.get("role", ""),
            outbox_event="lot.event_appended",
            ts=ts,
        )
    return get_lot(lot_id)


def export_lot_epcis2(lot_id: int) -> dict[str, Any]:
    """Exports lot history as a valid GS1 EPCIS 2.0 JSON-LD EPCISDocument."""
    lot = get_lot(lot_id)
    if not lot:
        raise HTTPException(404, "Lot not found")

    epc_class = f"urn:epc:class:lgtin:0000000.{lot['commodity'].lower().replace(' ', '')}.{lot['code']}"
    event_list = []
    for ev in lot["events"]:
        epcis_ev: dict[str, Any] = {
            "type": "ObjectEvent",
            "eventTime": ev["occurred_at"],
            "eventTimeZoneOffset": "+00:00",
            "action": "OBSERVE" if ev["event_type"] != "lot_created" else "ADD",
            "bizStep": ev["epcis_biz_step"],
            "disposition": ev["epcis_disposition"],
            "quantityList": [
                {
                    "epcClass": epc_class,
                    "quantity": ev["quantity"] if ev["quantity"] is not None else lot["current_quantity"],
                    "uom": ev["unit"] or lot["unit"],
                }
            ],
            "readPoint": {"id": f"urn:agriverity:location:{ev['location'] or 'unspecified'}"},
            "agriverity:eventType": ev["event_type"],
            "agriverity:actor": ev["actor"],
            "agriverity:notes": ev["notes"],
        }
        if ev.get("sensor_snapshot"):
            epcis_ev["sensorElementList"] = [
                {
                    "sensorMetadata": {"time": ev["occurred_at"]},
                    "sensorReport": [
                        {"type": k, "value": v} for k, v in ev["sensor_snapshot"].items()
                    ],
                }
            ]
        event_list.append(epcis_ev)

    return {
        "@context": [
            "https://ref.gs1.org/standards/epcis/2.0.0/epcis-context.jsonld",
            {"agriverity": "https://agriverity.org/ns/"},
        ],
        "type": "EPCISDocument",
        "schemaVersion": "2.0",
        "creationDate": now_iso(),
        "epcisBody": {"eventList": event_list},
    }


def import_lot_epcis2(lot_id: int, doc: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    """Imports GS1 EPCIS 2.0 events into an agricultural lot timeline."""
    lot = get_lot(lot_id)
    if not lot:
        raise HTTPException(404, "Lot not found")
    events = doc.get("epcisBody", {}).get("eventList", [])
    if not isinstance(events, list) or not events:
        raise HTTPException(422, "EPCISDocument epcisBody.eventList must be a non-empty list.")

    imported = 0
    for ev in events:
        qlist = ev.get("quantityList") or []
        qty = qlist[0].get("quantity") if qlist else None
        uom = qlist[0].get("uom", lot["unit"]) if qlist else lot["unit"]
        read_pt = (ev.get("readPoint") or {}).get("id", "")
        location = read_pt.replace("urn:agriverity:location:", "") if read_pt else ""
        ev_type = ev.get("agriverity:eventType") or ev.get("bizStep", "epcis_event").split(":")[-1]
        append_lot_event(
            lot_id,
            {
                "event_type": ev_type,
                "occurred_at": ev.get("eventTime") or now_iso(),
                "location": location,
                "quantity": qty,
                "unit": uom,
                "actor": ev.get("agriverity:actor") or actor["id"],
                "notes": ev.get("agriverity:notes") or f"Imported via GS1 EPCIS 2.0 ({ev.get('type', 'ObjectEvent')})",
            },
            actor,
        )
        imported += 1
    return {"lot_id": lot_id, "imported_events": imported, "lot": get_lot(lot_id)}
