"""Intervention Intelligence, Comparison & Decision Support domain.

Evaluates suitability across commodity, value-chain stage, climate, budget,
evidence strength, prerequisites, risks, and counter-evidence — explicitly
reporting 'insufficient_evidence' instead of fabricating confidence.
"""
from __future__ import annotations

import json
from typing import Any, Optional

from ..db import connect, transaction
from .common import now_iso, parse_json_fields, write_audit_and_outbox

EVIDENCE_STRENGTH_SCORE = {
    "strong": 1.0,
    "moderate": 0.75,
    "limited": 0.45,
    "conflicting": 0.35,
    "requires_contextual_review": 0.30,
    "unassessed": 0.15,
}


def list_interventions(commodity: str = "", category: str = "", limit: int = 200) -> list[dict[str, Any]]:
    with connect() as c:
        rows = c.execute(
            "SELECT * FROM interventions ORDER BY id DESC LIMIT ?", (max(1, min(limit, 500)),)
        ).fetchall()
    items = [parse_json_fields(dict(r)) for r in rows]
    if commodity:
        cl = commodity.lower()
        items = [
            x
            for x in items
            if any(cl in c.lower() for c in x.get("suitable_commodities", []))
        ]
    if category:
        catl = category.lower()
        items = [x for x in items if catl in x.get("category", "").lower()]
    return items


def get_intervention(intervention_id: int) -> Optional[dict[str, Any]]:
    with connect() as c:
        row = c.execute("SELECT * FROM interventions WHERE id=?", (intervention_id,)).fetchone()
    return parse_json_fields(dict(row)) if row else None


def create_intervention(data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    ts = now_iso()
    with transaction() as c:
        cur = c.execute(
            """INSERT INTO interventions(
                org_id, name, category, mechanism, suitable_commodities_json, suitable_stages_json,
                climate_suitability, prerequisites, estimated_cost, annual_opex, currency,
                expected_loss_reduction_min_pct, expected_loss_reduction_max_pct, lifecycle_notes,
                adoption_barriers, risks, counter_evidence, environmental_notes, scalability_notes,
                evidence_ids_json, evidence_strength, created_at, updated_at
            ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                actor.get("org_id"),
                data["name"],
                data["category"],
                data.get("mechanism", ""),
                json.dumps(data.get("suitable_commodities", [])),
                json.dumps(data.get("suitable_stages", [])),
                data.get("climate_suitability", "broad"),
                data.get("prerequisites", ""),
                float(data.get("estimated_cost", 0)),
                float(data.get("annual_opex", 0)),
                data.get("currency", "USD"),
                data.get("expected_loss_reduction_min_pct"),
                data.get("expected_loss_reduction_max_pct"),
                data.get("lifecycle_notes", ""),
                data.get("adoption_barriers", ""),
                data.get("risks", ""),
                data.get("counter_evidence", ""),
                data.get("environmental_notes", ""),
                data.get("scalability_notes", ""),
                json.dumps(data.get("evidence_ids", [])),
                data.get("evidence_strength", "unassessed"),
                ts,
                ts,
            ),
        )
        iid = cur.lastrowid
        write_audit_and_outbox(
            c,
            actor["id"],
            "created",
            "intervention",
            iid,
            {"name": data["name"], "category": data["category"]},
            actor_role=actor.get("role", ""),
            org_id=actor.get("org_id"),
            outbox_event="intervention.created",
            ts=ts,
        )
    return get_intervention(iid)


def recommend_interventions(query: dict[str, Any]) -> dict[str, Any]:
    """Context-aware intervention comparison and transparent scenario modelling."""
    commodity = query["commodity"].strip().lower()
    stage = query.get("stage", "").strip().lower()
    climate = query.get("climate", "").strip().lower()
    budget_limit = query.get("budget_limit")
    volume_kg = float(query.get("baseline_volume_kg", 10_000))
    baseline_loss_pct = float(query.get("baseline_loss_pct", 15.0))
    price_per_kg = float(query.get("price_per_kg", 0.45))

    all_items = list_interventions(limit=500)
    with connect() as c:
        ev_rows = c.execute(
            "SELECT id, title, source_org, evidence_class, country, commodity, stage, limitations FROM evidence_sources"
        ).fetchall()
    ev_map = {r["id"]: dict(r) for r in ev_rows}

    baseline_lost_kg = volume_kg * (baseline_loss_pct / 100.0)
    ranked = []

    for item in all_items:
        comms = [c.lower() for c in item.get("suitable_commodities", [])]
        stages = [s.lower() for s in item.get("suitable_stages", [])]

        commodity_match = any(commodity in c or c in commodity for c in comms) if comms else False
        if not commodity_match:
            continue

        stage_match = True
        if stage and stages:
            stage_match = any(stage in s or s in stage for s in stages)

        capex = float(item.get("estimated_cost", 0))
        opex = float(item.get("annual_opex", 0))
        within_budget = True if budget_limit is None else capex <= float(budget_limit)

        # Evidence linkage & strength
        ev_ids = item.get("evidence_ids", [])
        linked_sources = [ev_map[eid] for eid in ev_ids if eid in ev_map]
        non_synthetic = [s for s in linked_sources if s["evidence_class"] != "synthetic"]
        ev_score = EVIDENCE_STRENGTH_SCORE.get(item.get("evidence_strength", "unassessed"), 0.2)

        # Expected loss reduction range (percentage points or relative reduction of baseline loss)
        red_min = item.get("expected_loss_reduction_min_pct")
        red_max = item.get("expected_loss_reduction_max_pct")

        if red_min is not None and red_max is not None:
            mid = (red_min + red_max) / 2.0
            scenarios = {}
            for label, rel_red in [("pessimistic", red_min), ("base", mid), ("optimistic", red_max)]:
                kg_saved = round(baseline_lost_kg * (rel_red / 100.0), 2)
                rev_recovered = round(kg_saved * price_per_kg, 2)
                net_yr1 = round(rev_recovered - (capex + opex), 2)
                roi = None if (capex + opex) == 0 else round(net_yr1 / (capex + opex) * 100.0, 2)
                scenarios[label] = {
                    "relative_loss_reduction_pct": rel_red,
                    "kg_saved": kg_saved,
                    "revenue_recovered": rev_recovered,
                    "year1_net_benefit": net_yr1,
                    "year1_roi_pct": roi,
                }
        else:
            scenarios = {
                "note": "Insufficient empirical loss-reduction range data; run pilot baseline before committing capital."
            }

        suitability_score = round(
            (0.40 * ev_score)
            + (0.25 if stage_match else 0.05)
            + (0.20 if within_budget else 0.0)
            + (0.15 if non_synthetic else 0.02),
            3,
        )

        warnings = []
        if not non_synthetic:
            warnings.append("No non-synthetic empirical studies linked yet; treat as exploratory.")
        if not stage_match:
            warnings.append(f"Primary evidence covers stages {stages}, not specifically '{stage}'.")
        if not within_budget:
            warnings.append(f"Estimated CapEx ({capex}) exceeds specified budget limit ({budget_limit}).")
        if climate and item.get("climate_suitability", "broad").lower() not in ("broad", climate):
            warnings.append(f"Climate suitability is '{item.get('climate_suitability')}'; verify local conditions.")
        if item.get("counter_evidence"):
            warnings.append(f"Counter-evidence noted: {item['counter_evidence']}")

        ranked.append(
            {
                "intervention_id": item["id"],
                "name": item["name"],
                "category": item["category"],
                "mechanism": item["mechanism"],
                "evidence_strength": item["evidence_strength"],
                "suitability_score": suitability_score,
                "within_budget": within_budget,
                "stage_match": stage_match,
                "estimated_capex": capex,
                "annual_opex": opex,
                "currency": item.get("currency", "USD"),
                "prerequisites": item.get("prerequisites", ""),
                "adoption_barriers": item.get("adoption_barriers", ""),
                "risks": item.get("risks", ""),
                "counter_evidence": item.get("counter_evidence", ""),
                "environmental_notes": item.get("environmental_notes", ""),
                "economic_scenarios": scenarios,
                "supporting_sources": linked_sources,
                "warnings": warnings,
            }
        )

    ranked.sort(key=lambda r: r["suitability_score"], reverse=True)

    if not ranked:
        return {
            "status": "insufficient_evidence",
            "query": query,
            "recommendations": [],
            "explanation": (
                f"Insufficient documented intervention evidence for commodity '{query['commodity']}'"
                + (f" at stage '{query['stage']}'" if stage else "")
                + ". Add sourced research studies or run a baseline assessment before selecting an intervention."
            ),
        }

    return {
        "status": "evidence_matched",
        "query": query,
        "baseline_lost_kg": round(baseline_lost_kg, 2),
        "recommendations": ranked,
        "explanation": (
            f"Found {len(ranked)} documented intervention(s) matching '{query['commodity']}'. "
            "Review prerequisites, risks, counter-evidence, and scenario uncertainty before project selection."
        ),
    }
