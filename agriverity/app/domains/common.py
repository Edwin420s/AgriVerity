"""Shared domain primitives: timestamps, audit log, transactional outbox,
deterministic SHA-256 manifests, unit conversions, and domain taxonomies.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Optional

from ..db import connect, transaction

VALUE_CHAIN_STAGES = [
    "production",
    "harvest",
    "field_handling",
    "aggregation",
    "drying",
    "sorting_grading",
    "packaging",
    "storage",
    "loading_unloading",
    "transport",
    "wholesale",
    "processing",
    "retail_distribution",
]

EVIDENCE_CLASSES = [
    "direct_measurement",
    "survey_reported",
    "modelled",
    "literature_derived",
    "expert_assessed",
    "synthetic",
    "independently_verified",
]

SUPPLY_CHAIN_EVENT_TYPES = {
    "lot_created": ("urn:epcglobal:cbv:bizstep:commissioning", "urn:epcglobal:cbv:disp:active"),
    "harvest_completed": ("urn:epcglobal:cbv:bizstep:commissioning", "urn:epcglobal:cbv:disp:active"),
    "lot_received": ("urn:epcglobal:cbv:bizstep:receiving", "urn:epcglobal:cbv:disp:in_progress"),
    "weight_recorded": ("urn:epcglobal:cbv:bizstep:inspecting", "urn:epcglobal:cbv:disp:in_progress"),
    "quality_inspected": ("urn:epcglobal:cbv:bizstep:inspecting", "urn:epcglobal:cbv:disp:conformant"),
    "lot_divided": ("urn:epcglobal:cbv:bizstep:unpacking", "urn:epcglobal:cbv:disp:in_progress"),
    "lot_combined": ("urn:epcglobal:cbv:bizstep:packing", "urn:epcglobal:cbv:disp:in_progress"),
    "storage_started": ("urn:epcglobal:cbv:bizstep:storing", "urn:epcglobal:cbv:disp:in_progress"),
    "storage_ended": ("urn:epcglobal:cbv:bizstep:shipping", "urn:epcglobal:cbv:disp:in_progress"),
    "shipment_dispatched": ("urn:epcglobal:cbv:bizstep:shipping", "urn:epcglobal:cbv:disp:in_transit"),
    "shipment_received": ("urn:epcglobal:cbv:bizstep:receiving", "urn:epcglobal:cbv:disp:in_progress"),
    "loss_recorded": ("urn:epcglobal:cbv:bizstep:destroying", "urn:epcglobal:cbv:disp:damaged"),
    "intervention_applied": ("urn:epcglobal:cbv:bizstep:transforming", "urn:epcglobal:cbv:disp:active"),
    "final_sale_recorded": ("urn:epcglobal:cbv:bizstep:retail_selling", "urn:epcglobal:cbv:disp:sellable_accessible"),
}

# Dimensional unit conversion table -> canonical SI/base unit
UNIT_CONVERSIONS: dict[str, tuple[str, float]] = {
    # Mass -> kg
    "kg": ("kg", 1.0),
    "g": ("kg", 0.001),
    "t": ("kg", 1000.0),
    "tonne": ("kg", 1000.0),
    "tonnes": ("kg", 1000.0),
    "mt": ("kg", 1000.0),
    "lb": ("kg", 0.45359237),
    "bag_50kg": ("kg", 50.0),
    "bag_90kg": ("kg", 90.0),
    # Volume -> L
    "l": ("L", 1.0),
    "L": ("L", 1.0),
    "ml": ("L", 0.001),
    # Percentage -> %
    "%": ("%", 1.0),
    "pct": ("%", 1.0),
    "bps": ("%", 0.01),
    # Temperature handled specially
    "C": ("C", 1.0),
    "°C": ("C", 1.0),
    "F": ("C", 1.0),
    "°F": ("C", 1.0),
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_unit(value: float, unit: str) -> tuple[float, str]:
    u = unit.strip()
    if u in ("F", "°F"):
        return round((value - 32.0) * 5.0 / 9.0, 4), "C"
    if u in ("C", "°C"):
        return round(value, 4), "C"
    if u in UNIT_CONVERSIONS:
        canonical, factor = UNIT_CONVERSIONS[u]
        return round(value * factor, 6), canonical
    if u.lower() in UNIT_CONVERSIONS:
        canonical, factor = UNIT_CONVERSIONS[u.lower()]
        return round(value * factor, 6), canonical
    return value, u


def loss_pct(initial: float, remaining: float) -> float:
    if initial <= 0:
        raise ValueError("Initial quantity must be greater than zero")
    if remaining < 0 or remaining > initial:
        raise ValueError("Remaining quantity must be between zero and initial quantity")
    return round((initial - remaining) / initial * 100.0, 4)


def deterministic_manifest(payload: dict[str, Any], schema_version: int = 1) -> dict[str, Any]:
    envelope = {"schema_version": schema_version, "payload": payload}
    canonical = json.dumps(
        envelope, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str
    ).encode("utf-8")
    digest = hashlib.sha256(canonical).hexdigest()
    return {
        "algorithm": "sha256",
        "schema_version": schema_version,
        "digest": digest,
        "manifest": envelope,
    }


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write_audit_and_outbox(
    conn,
    actor: str,
    action: str,
    entity_type: str,
    entity_id: Optional[int],
    detail: dict[str, Any],
    *,
    actor_role: str = "",
    org_id: Optional[int] = None,
    outbox_event: Optional[str] = None,
    ts: Optional[str] = None,
) -> None:
    timestamp = ts or now_iso()
    conn.execute(
        "INSERT INTO audit_log(actor, actor_role, org_id, action, entity_type, entity_id, detail, created_at) "
        "VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
        (
            actor,
            actor_role,
            org_id,
            action,
            entity_type,
            entity_id,
            json.dumps(detail, sort_keys=True, default=str),
            timestamp,
        ),
    )
    if outbox_event:
        conn.execute(
            "INSERT INTO domain_events_outbox(event_type, aggregate_type, aggregate_id, payload_json, status, created_at) "
            "VALUES(?, ?, ?, ?, 'pending', ?)",
            (
                outbox_event,
                entity_type,
                entity_id,
                json.dumps(detail, sort_keys=True, default=str),
                timestamp,
            ),
        )


def parse_json_fields(row_dict: dict[str, Any], json_suffix: str = "_json") -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in row_dict.items():
        if k.endswith(json_suffix) and isinstance(v, str):
            clean_key = k[: -len(json_suffix)]
            try:
                out[clean_key] = json.loads(v)
            except Exception:
                out[clean_key] = v
        else:
            out[k] = v
    return out


def list_audit_log(limit: int = 100) -> list[dict[str, Any]]:
    with connect() as c:
        rows = c.execute(
            "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (max(1, min(limit, 500)),)
        ).fetchall()
    result = []
    for r in rows:
        d = dict(r)
        try:
            d["detail"] = json.loads(d["detail"])
        except Exception:
            pass
        result.append(d)
    return result


def list_outbox_events(limit: int = 100) -> list[dict[str, Any]]:
    with connect() as c:
        rows = c.execute(
            "SELECT * FROM domain_events_outbox ORDER BY id DESC LIMIT ?",
            (max(1, min(limit, 500)),),
        ).fetchall()
    return [parse_json_fields(dict(r)) for r in rows]
