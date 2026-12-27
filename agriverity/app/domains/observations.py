"""Observations, Laboratory & IoT Sensor domain (OGC SensorThings API 2.0 compatible)."""
from __future__ import annotations

import sqlite3
from typing import Any, Optional
from fastapi import HTTPException

from ..db import connect, transaction
from .common import normalize_unit, now_iso, write_audit_and_outbox

# Default physiological/storage sanity ranges for anomaly detection
DEFAULT_PROPERTY_BOUNDS: dict[str, tuple[float, float]] = {
    "moisture_content": (0.0, 100.0),
    "relative_humidity": (0.0, 100.0),
    "temperature": (-30.0, 70.0),
    "aflatoxin_ppb": (0.0, 1000.0),
    "co2_ppm": (200.0, 100000.0),
}


def list_devices() -> list[dict[str, Any]]:
    with connect() as c:
        rows = c.execute("SELECT * FROM sensor_devices ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]


def create_device(data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    ts = now_iso()
    try:
        with transaction() as c:
            cur = c.execute(
                """INSERT INTO sensor_devices(
                    org_id, project_id, lot_id, device_uid, name, device_type, observed_property,
                    unit, location, calibration_ref, calibrated_at, min_valid_value, max_valid_value,
                    status, created_at
                ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?)""",
                (
                    actor.get("org_id"),
                    data.get("project_id"),
                    data.get("lot_id"),
                    data["device_uid"].strip(),
                    data["name"].strip(),
                    data.get("device_type", "iot_sensor"),
                    data["observed_property"].strip(),
                    data["unit"].strip(),
                    data.get("location", ""),
                    data.get("calibration_ref", ""),
                    data.get("calibrated_at", ""),
                    data.get("min_valid_value"),
                    data.get("max_valid_value"),
                    ts,
                ),
            )
            did = cur.lastrowid
            write_audit_and_outbox(
                c, actor["id"], "created", "sensor_device", did, {"device_uid": data["device_uid"]}, ts=ts
            )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, f"Sensor device UID '{data['device_uid']}' already exists.") from exc
    with connect() as c:
        return dict(c.execute("SELECT * FROM sensor_devices WHERE id=?", (did,)).fetchone())


def list_observations(
    project_id: Optional[int] = None,
    lot_id: Optional[int] = None,
    quality_status: str = "",
    limit: int = 200,
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    if project_id is not None:
        clauses.append("project_id = ?")
        params.append(project_id)
    if lot_id is not None:
        clauses.append("lot_id = ?")
        params.append(lot_id)
    if quality_status:
        clauses.append("quality_status = ?")
        params.append(quality_status)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(max(1, min(limit, 500)))
    with connect() as c:
        rows = c.execute(
            f"SELECT * FROM observations {where} ORDER BY id DESC LIMIT ?", params
        ).fetchall()
    return [dict(r) for r in rows]


def _check_anomaly(
    prop: str,
    normalized_val: float,
    device: Optional[dict[str, Any]],
) -> tuple[str, str]:
    min_v = device["min_valid_value"] if device and device["min_valid_value"] is not None else None
    max_v = device["max_valid_value"] if device and device["max_valid_value"] is not None else None
    if min_v is None and max_v is None:
        bounds = DEFAULT_PROPERTY_BOUNDS.get(prop.lower().replace(" ", "_"))
        if bounds:
            min_v, max_v = bounds
    if min_v is not None and normalized_val < min_v:
        return "flagged_anomaly", f"Value {normalized_val} is below valid minimum ({min_v})."
    if max_v is not None and normalized_val > max_v:
        return "flagged_anomaly", f"Value {normalized_val} exceeds valid maximum ({max_v})."
    return "valid", ""


def create_observation(data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    ts = now_iso()
    device = None
    if data.get("device_id"):
        with connect() as c:
            row = c.execute("SELECT * FROM sensor_devices WHERE id=?", (data["device_id"],)).fetchone()
            if row:
                device = dict(row)

    norm_val, norm_unit = normalize_unit(float(data["value"]), data["unit"])
    auto_status, anomaly_reason = _check_anomaly(data["property"], norm_val, device)
    provided_status = data.get("quality_status") or ""
    if anomaly_reason:
        quality_status = auto_status
    elif provided_status in ("", "unreviewed"):
        quality_status = auto_status
    else:
        quality_status = provided_status

    with transaction() as c:
        cur = c.execute(
            """INSERT INTO observations(
                org_id, device_id, lot_id, project_id, subject, property, value, unit,
                normalized_value, normalized_unit, method, instrument, observed_at, location,
                observer, uncertainty, calibration_ref, quality_status, anomaly_reason,
                client_uuid, sync_version, created_at, updated_at
            ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)""",
            (
                actor.get("org_id"),
                data.get("device_id"),
                data.get("lot_id") or (device["lot_id"] if device else None),
                data.get("project_id") or (device["project_id"] if device else None),
                data["subject"],
                data["property"],
                float(data["value"]),
                data["unit"],
                norm_val,
                norm_unit,
                data.get("method", "manual"),
                data.get("instrument") or (device["name"] if device else ""),
                data.get("observed_at") or ts,
                data.get("location") or (device["location"] if device else ""),
                data.get("observer") or actor["id"],
                data.get("uncertainty"),
                data.get("calibration_ref") or (device["calibration_ref"] if device else ""),
                quality_status,
                anomaly_reason,
                data.get("client_uuid"),
                ts,
                ts,
            ),
        )
        oid = cur.lastrowid
        write_audit_and_outbox(
            c,
            actor["id"],
            "created",
            "observation",
            oid,
            {"property": data["property"], "value": data["value"], "quality_status": quality_status},
            actor_role=actor.get("role", ""),
            outbox_event="observation.flagged" if anomaly_reason else "observation.created",
            ts=ts,
        )
    with connect() as c:
        return dict(c.execute("SELECT * FROM observations WHERE id=?", (oid,)).fetchone())


def review_observation(
    observation_id: int, quality_status: str, notes: str, actor: dict[str, Any]
) -> dict[str, Any]:
    if actor["role"] not in ("admin", "reviewer", "project_manager", "analyst"):
        raise HTTPException(403, "Insufficient permissions to review observation quality status.")
    with connect() as c:
        row = c.execute("SELECT * FROM observations WHERE id=?", (observation_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Observation not found.")
    ts = now_iso()
    anomaly_reason = "" if quality_status == "valid" else (notes.strip() or row["anomaly_reason"])
    with transaction() as c:
        c.execute(
            "UPDATE observations SET quality_status=?, anomaly_reason=?, updated_at=? WHERE id=?",
            (quality_status, anomaly_reason, ts, observation_id),
        )
        write_audit_and_outbox(
            c,
            actor["id"],
            "observation_reviewed",
            "observation",
            observation_id,
            {"quality_status": quality_status, "notes": notes},
            actor_role=actor.get("role", ""),
            outbox_event="observation.reviewed",
            ts=ts,
        )
    with connect() as c:
        return dict(c.execute("SELECT * FROM observations WHERE id=?", (observation_id,)).fetchone())


def ingest_sensorthings_observation(data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    """Ingests an OGC SensorThings API 2.0 Observation payload linked to a registered device."""
    with connect() as c:
        dev = c.execute(
            "SELECT * FROM sensor_devices WHERE device_uid=?", (data["device_uid"],)
        ).fetchone()
    if not dev:
        raise HTTPException(404, f"Sensor device '{data['device_uid']}' not registered.")
    dev_d = dict(dev)
    return create_observation(
        {
            "device_id": dev_d["id"],
            "project_id": dev_d["project_id"],
            "lot_id": dev_d["lot_id"],
            "subject": dev_d["name"],
            "property": dev_d["observed_property"],
            "value": float(data["result"]),
            "unit": dev_d["unit"],
            "method": dev_d["device_type"],
            "instrument": dev_d["device_uid"],
            "observed_at": data.get("phenomenonTime") or now_iso(),
            "location": dev_d["location"],
            "observer": f"sensorthings:{dev_d['device_uid']}",
            "calibration_ref": dev_d["calibration_ref"],
            "quality_status": data.get("resultQuality", "unreviewed"),
        },
        actor,
    )


def export_sensorthings_feed() -> dict[str, Any]:
    """Returns OGC SensorThings API 2.0 compliant Things + Observations feed."""
    devices = list_devices()
    obs = list_observations(limit=100)
    return {
        "@iot.standard": "OGC SensorThings API 2.0",
        "@iot.count": len(obs),
        "Things": [
            {
                "@iot.id": d["id"],
                "name": d["name"],
                "description": f"{d['device_type']} monitoring {d['observed_property']}",
                "properties": {
                    "device_uid": d["device_uid"],
                    "calibration_ref": d["calibration_ref"],
                    "location": d["location"],
                    "status": d["status"],
                },
                "Datastreams": [
                    {
                        "name": f"{d['name']} - {d['observed_property']}",
                        "unitOfMeasurement": {"symbol": d["unit"]},
                        "observedProperty": {"name": d["observed_property"]},
                    }
                ],
            }
            for d in devices
        ],
        "Observations": [
            {
                "@iot.id": o["id"],
                "phenomenonTime": o["observed_at"],
                "result": o["value"],
                "resultQuality": o["quality_status"],
                "parameters": {
                    "property": o["property"],
                    "unit": o["unit"],
                    "normalized_value": o["normalized_value"],
                    "normalized_unit": o["normalized_unit"],
                    "method": o["method"],
                    "anomaly_reason": o["anomaly_reason"],
                },
            }
            for o in obs
        ],
    }
