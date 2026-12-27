"""Whole-Chain Agricultural Loss Diagnosis & Hotspot Engine.

Keeps physical quantity loss, quality deterioration, economic value loss,
food-safety flags, duration, and environmental impacts explicitly separate.
"""
from __future__ import annotations

import csv
import io
import json
from collections import defaultdict
from typing import Any, Optional
from fastapi import HTTPException

from ..db import connect, transaction
from .common import loss_pct, normalize_unit, now_iso, parse_json_fields, write_audit_and_outbox


def list_loss_assessments(
    commodity: str = "",
    stage: str = "",
    country: str = "",
    project_id: Optional[int] = None,
    limit: int = 200,
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    if commodity:
        clauses.append("lower(commodity) LIKE ?")
        params.append(f"%{commodity.lower()}%")
    if stage:
        clauses.append("lower(stage) LIKE ?")
        params.append(f"%{stage.lower()}%")
    if country:
        clauses.append("lower(country) LIKE ?")
        params.append(f"%{country.lower()}%")
    if project_id is not None:
        clauses.append("project_id = ?")
        params.append(project_id)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(max(1, min(limit, 500)))
    with connect() as c:
        rows = c.execute(
            f"SELECT * FROM loss_assessments {where} ORDER BY id DESC LIMIT ?", params
        ).fetchall()
    return [parse_json_fields(dict(r)) for r in rows]


def create_loss_assessment(data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    initial = float(data["initial_quantity"])
    remaining = float(data["remaining_quantity"])
    try:
        pct = loss_pct(initial, remaining)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

    loss_qty = round(initial - remaining, 4)
    ts = now_iso()
    with transaction() as c:
        cur = c.execute(
            """INSERT INTO loss_assessments(
                org_id, project_id, lot_id, commodity, variety, stage, country, region,
                initial_quantity, remaining_quantity, unit, physical_loss_qty, physical_loss_pct,
                quality_grade_before, quality_grade_after, quality_deterioration_notes,
                estimated_value_loss, currency, stage_duration_hours, food_safety_flags,
                environmental_notes, method, provenance_class, cause, destination_of_loss,
                uncertainty_pct, evidence_ids_json, client_uuid, created_at, updated_at
            ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                actor.get("org_id"),
                data.get("project_id"),
                data.get("lot_id"),
                data["commodity"],
                data.get("variety", ""),
                data["stage"],
                data.get("country", ""),
                data.get("region", ""),
                initial,
                remaining,
                data.get("unit", "kg"),
                loss_qty,
                pct,
                data.get("quality_grade_before", ""),
                data.get("quality_grade_after", ""),
                data.get("quality_deterioration_notes", ""),
                float(data.get("estimated_value_loss", 0)),
                data.get("currency", "USD"),
                data.get("stage_duration_hours"),
                data.get("food_safety_flags", ""),
                data.get("environmental_notes", ""),
                data.get("method", "direct_measurement"),
                data.get("provenance_class", "direct_measurement"),
                data.get("cause", ""),
                data.get("destination_of_loss", ""),
                data.get("uncertainty_pct"),
                json.dumps(data.get("evidence_ids", [])),
                data.get("client_uuid"),
                ts,
                ts,
            ),
        )
        lid = cur.lastrowid
        write_audit_and_outbox(
            c,
            actor["id"],
            "created",
            "loss_assessment",
            lid,
            {
                "commodity": data["commodity"],
                "stage": data["stage"],
                "physical_loss_pct": pct,
                "estimated_value_loss": float(data.get("estimated_value_loss", 0)),
            },
            actor_role=actor.get("role", ""),
            org_id=actor.get("org_id"),
            outbox_event="loss_assessment.created",
            ts=ts,
        )
    with connect() as c:
        row = c.execute("SELECT * FROM loss_assessments WHERE id=?", (lid,)).fetchone()
    return parse_json_fields(dict(row))


def diagnose_hotspots(commodity: str = "", country: str = "") -> dict[str, Any]:
    """Identifies loss hotspots by value-chain stage, commodity, and cause without
    blindly merging incompatible measurement classes."""
    records = list_loss_assessments(commodity=commodity, country=country, limit=500)
    by_stage: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_commodity: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_cause: dict[str, int] = defaultdict(int)
    provenance_breakdown: dict[str, int] = defaultdict(int)

    for r in records:
        by_stage[r["stage"]].append(r)
        by_commodity[r["commodity"]].append(r)
        if r.get("cause"):
            by_cause[r["cause"]] += 1
        provenance_breakdown[r.get("provenance_class", "direct_measurement")] += 1

    stage_hotspots = []
    for stage, items in by_stage.items():
        avg_loss = round(sum(x["physical_loss_pct"] for x in items) / len(items), 2)
        total_kg_lost = 0.0
        for x in items:
            val, canon = normalize_unit(x["physical_loss_qty"], x["unit"])
            if canon == "kg":
                total_kg_lost += val
        total_val_loss = round(sum(x["estimated_value_loss"] for x in items), 2)
        quality_downgrades = sum(
            1
            for x in items
            if x.get("quality_grade_before")
            and x.get("quality_grade_after")
            and x["quality_grade_before"] != x["quality_grade_after"]
        )
        stage_hotspots.append(
            {
                "stage": stage,
                "observations": len(items),
                "avg_physical_loss_pct": avg_loss,
                "max_physical_loss_pct": max(x["physical_loss_pct"] for x in items),
                "total_physical_loss_kg": round(total_kg_lost, 2),
                "total_estimated_value_loss": total_val_loss,
                "quality_downgrade_count": quality_downgrades,
                "provenance_classes": sorted({x.get("provenance_class", "") for x in items}),
            }
        )
    stage_hotspots.sort(key=lambda s: s["avg_physical_loss_pct"], reverse=True)

    commodity_summary = []
    for comm, items in by_commodity.items():
        commodity_summary.append(
            {
                "commodity": comm,
                "observations": len(items),
                "avg_physical_loss_pct": round(
                    sum(x["physical_loss_pct"] for x in items) / len(items), 2
                ),
                "stages_observed": sorted({x["stage"] for x in items}),
            }
        )
    commodity_summary.sort(key=lambda s: s["avg_physical_loss_pct"], reverse=True)

    top_causes = sorted(
        [{"cause": k, "count": v} for k, v in by_cause.items()],
        key=lambda x: x["count"],
        reverse=True,
    )

    mixed_provenance_warning = len(provenance_breakdown) > 1
    return {
        "total_assessments": len(records),
        "stage_hotspots": stage_hotspots,
        "commodity_summary": commodity_summary,
        "top_causes": top_causes[:10],
        "provenance_breakdown": dict(provenance_breakdown),
        "methodological_note": (
            "Multiple provenance classes are present; interpret aggregated stage averages alongside individual study methods and units."
            if mixed_provenance_warning
            else "Physical quantity loss, quality downgrades, and economic value loss are reported as separate dimensions."
        ),
    }


def export_losses_csv() -> str:
    rows = list_loss_assessments(limit=500)
    out = io.StringIO()
    fields = [
        "id",
        "commodity",
        "variety",
        "stage",
        "country",
        "region",
        "initial_quantity",
        "remaining_quantity",
        "unit",
        "physical_loss_qty",
        "physical_loss_pct",
        "quality_grade_before",
        "quality_grade_after",
        "estimated_value_loss",
        "currency",
        "method",
        "provenance_class",
        "cause",
        "destination_of_loss",
        "uncertainty_pct",
    ]
    w = csv.DictWriter(out, fieldnames=fields, extrasaction="ignore")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return out.getvalue()


def import_losses_csv(csv_text: str, actor: dict[str, Any]) -> dict[str, Any]:
    reader = csv.DictReader(io.StringIO(csv_text))
    imported = []
    errors = []
    for idx, row in enumerate(reader, start=2):
        try:
            payload = {
                "commodity": row["commodity"].strip(),
                "variety": row.get("variety", "").strip(),
                "stage": row["stage"].strip(),
                "country": row.get("country", "").strip(),
                "region": row.get("region", "").strip(),
                "initial_quantity": float(row["initial_quantity"]),
                "remaining_quantity": float(row["remaining_quantity"]),
                "unit": row.get("unit", "kg").strip() or "kg",
                "quality_grade_before": row.get("quality_grade_before", "").strip(),
                "quality_grade_after": row.get("quality_grade_after", "").strip(),
                "estimated_value_loss": float(row.get("estimated_value_loss") or 0),
                "currency": row.get("currency", "USD").strip() or "USD",
                "method": row.get("method", "direct_measurement").strip() or "direct_measurement",
                "provenance_class": row.get("provenance_class", "survey_reported").strip() or "survey_reported",
                "cause": row.get("cause", "").strip(),
                "destination_of_loss": row.get("destination_of_loss", "").strip(),
            }
            imported.append(create_loss_assessment(payload, actor))
        except Exception as exc:
            errors.append({"row": idx, "error": str(exc)})
    return {"imported_count": len(imported), "error_count": len(errors), "errors": errors}
