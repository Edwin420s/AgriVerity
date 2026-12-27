"""Impact Evaluation, Causal Design, Economic ROI & Sensitivity Analysis domain."""
from __future__ import annotations

import json
from typing import Any, Optional
from fastapi import HTTPException

from ..db import connect, transaction
from .common import now_iso, parse_json_fields, write_audit_and_outbox


def list_evaluations(project_id: Optional[int] = None, limit: int = 200) -> list[dict[str, Any]]:
    with connect() as c:
        if project_id is not None:
            rows = c.execute(
                "SELECT * FROM evaluations WHERE project_id=? ORDER BY id DESC LIMIT ?",
                (project_id, max(1, min(limit, 500))),
            ).fetchall()
        else:
            rows = c.execute(
                "SELECT * FROM evaluations ORDER BY id DESC LIMIT ?",
                (max(1, min(limit, 500)),),
            ).fetchall()
    return [parse_json_fields(dict(r)) for r in rows]


def get_evaluation(eval_id: int) -> Optional[dict[str, Any]]:
    with connect() as c:
        row = c.execute("SELECT * FROM evaluations WHERE id=?", (eval_id,)).fetchone()
    return parse_json_fields(dict(row)) if row else None


def compute_evaluation_metrics(data: dict[str, Any]) -> dict[str, Any]:
    """Transparent, deterministic impact & economic calculation engine."""
    baseline = float(data["baseline_value"])
    followup = float(data["followup_value"])
    abs_change = round(followup - baseline, 4)
    rel_change = (
        None if baseline == 0 else round((followup - baseline) / abs(baseline) * 100.0, 4)
    )

    # Difference-in-Differences when control baseline & follow-up are provided
    c_base = data.get("control_baseline_value")
    c_foll = data.get("control_followup_value")
    did_effect = None
    if c_base is not None and c_foll is not None:
        treated_diff = followup - baseline
        control_diff = float(c_foll) - float(c_base)
        did_effect = round(treated_diff - control_diff, 4)

    # Uncertainty interval around follow-up value
    unc_pct = data.get("uncertainty_pct")
    ci_low = None
    ci_high = None
    if unc_pct is not None:
        margin = abs(followup) * (float(unc_pct) / 100.0)
        ci_low = round(followup - margin, 4)
        ci_high = round(followup + margin, 4)

    # Economic model
    qty_saved = float(data.get("additional_saleable_qty_kg", 0.0))
    price = float(data.get("realized_price_per_kg", 0.0))
    capex = float(data.get("intervention_capex", 0.0))
    opex = float(data.get("annual_opex", 0.0))
    revenue_recovered = round(qty_saved * price, 2)
    total_yr1_cost = capex + opex
    net_benefit = round(revenue_recovered - total_yr1_cost, 2)
    roi_pct = None if total_yr1_cost == 0 else round((net_benefit / total_yr1_cost) * 100.0, 2)
    monthly_net_operating = (revenue_recovered - opex) / 12.0
    payback_months = (
        round(capex / monthly_net_operating, 2)
        if capex > 0 and monthly_net_operating > 0
        else None
    )

    # Sensitivity analysis across market price & operational cost swings (-20%, base, +20%)
    sensitivity = {}
    for scenario, price_mult, cost_mult in [
        ("pessimistic_price_minus_20_cost_plus_15", 0.80, 1.15),
        ("base_case", 1.00, 1.00),
        ("optimistic_price_plus_20_cost_minus_10", 1.20, 0.90),
    ]:
        s_rev = round(qty_saved * price * price_mult, 2)
        s_cost = round(total_yr1_cost * cost_mult, 2)
        s_net = round(s_rev - s_cost, 2)
        s_roi = None if s_cost == 0 else round(s_net / s_cost * 100.0, 2)
        sensitivity[scenario] = {
            "revenue_recovered": s_rev,
            "total_cost": s_cost,
            "net_benefit": s_net,
            "roi_pct": s_roi,
        }

    design = data.get("design", "before_after_descriptive")
    if design == "before_after_descriptive":
        interpretation = (
            "Descriptive before/after comparison only; causal attribution cannot be established "
            "without controlling for seasonality, weather, variety, and market price shifts."
        )
    elif design == "difference_in_differences" and did_effect is not None:
        interpretation = (
            f"Difference-in-Differences estimate = {did_effect} {data.get('unit', '%')}. "
            "Valid causal inference still depends on the parallel-trends assumption and sample balance."
        )
    elif design == "randomised_evaluation":
        interpretation = (
            "Randomised evaluation design; check sample size, attrition, spillover effects, and verifier review."
        )
    else:
        interpretation = (
            f"Evaluation design '{design}'. Review comparison-group balance, uncertainty bounds, and confounding factors."
        )

    return {
        "absolute_change": abs_change,
        "relative_change_pct": rel_change,
        "did_effect": did_effect,
        "ci_low": ci_low,
        "ci_high": ci_high,
        "revenue_recovered": revenue_recovered,
        "net_economic_benefit": net_benefit,
        "roi_pct": roi_pct,
        "payback_months": payback_months,
        "sensitivity": sensitivity,
        "interpretation": interpretation,
    }


def create_evaluation(data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    with connect() as c:
        proj = c.execute("SELECT id FROM projects WHERE id=?", (data["project_id"],)).fetchone()
    if not proj:
        raise HTTPException(404, f"Project {data['project_id']} not found.")

    metrics = compute_evaluation_metrics(data)
    ts = now_iso()
    with transaction() as c:
        cur = c.execute(
            """INSERT INTO evaluations(
                org_id, project_id, indicator, unit, design, baseline_value, followup_value,
                control_baseline_value, control_followup_value, absolute_change,
                relative_change_pct, did_effect, sample_size, comparison_group,
                uncertainty_pct, ci_low, ci_high, additional_saleable_qty_kg,
                realized_price_per_kg, revenue_recovered, intervention_capex, annual_opex,
                net_economic_benefit, roi_pct, payback_months, sensitivity_json,
                environmental_co2e_saved_kg, environmental_water_saved_l,
                confounding_factors, interpretation, notes, created_at, updated_at
            ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                actor.get("org_id"),
                data["project_id"],
                data["indicator"],
                data.get("unit", "%"),
                data.get("design", "before_after_descriptive"),
                float(data["baseline_value"]),
                float(data["followup_value"]),
                data.get("control_baseline_value"),
                data.get("control_followup_value"),
                metrics["absolute_change"],
                metrics["relative_change_pct"],
                metrics["did_effect"],
                data.get("sample_size"),
                data.get("comparison_group"),
                data.get("uncertainty_pct"),
                metrics["ci_low"],
                metrics["ci_high"],
                float(data.get("additional_saleable_qty_kg", 0)),
                float(data.get("realized_price_per_kg", 0)),
                metrics["revenue_recovered"],
                float(data.get("intervention_capex", 0)),
                float(data.get("annual_opex", 0)),
                metrics["net_economic_benefit"],
                metrics["roi_pct"],
                metrics["payback_months"],
                json.dumps(metrics["sensitivity"]),
                float(data.get("environmental_co2e_saved_kg", 0)),
                float(data.get("environmental_water_saved_l", 0)),
                data.get("confounding_factors", ""),
                metrics["interpretation"],
                data.get("notes", ""),
                ts,
                ts,
            ),
        )
        eid = cur.lastrowid
        write_audit_and_outbox(
            c,
            actor["id"],
            "created",
            "evaluation",
            eid,
            {
                "project_id": data["project_id"],
                "design": data.get("design"),
                "absolute_change": metrics["absolute_change"],
                "net_economic_benefit": metrics["net_economic_benefit"],
            },
            actor_role=actor.get("role", ""),
            org_id=actor.get("org_id"),
            outbox_event="evaluation.created",
            ts=ts,
        )
    return get_evaluation(eid)
