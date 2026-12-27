"""Cross-Project Analytics, Learning Intelligence, Gap Maps & Impact Report Generator."""
from __future__ import annotations

from collections import defaultdict
from typing import Any
from fastapi import HTTPException

from ..db import connect
from .common import VALUE_CHAIN_STAGES, now_iso, parse_json_fields
from .finance import ledger_trial_balance
from .loss_diagnosis import diagnose_hotspots
from .projects import get_project


def dashboard_overview() -> dict[str, Any]:
    tables = {
        "organisations": "organisations",
        "evidence": "evidence_sources",
        "loss_assessment": "loss_assessments",
        "intervention": "interventions",
        "project": "projects",
        "milestone": "project_milestones",
        "lot": "agricultural_lots",
        "observation": "observations",
        "evaluation": "evaluations",
        "verification": "verification_cases",
        "funding_agreement": "funding_agreements",
        "funding": "funding_transactions",
        "chain_commitment": "chain_commitments",
    }
    counts: dict[str, int] = {}
    with connect() as c:
        for label, tbl in tables.items():
            counts[label] = c.execute(f"SELECT COUNT(*) n FROM {tbl}").fetchone()["n"]
        recent = c.execute(
            "SELECT id, actor, actor_role, action, entity_type, entity_id, created_at FROM audit_log ORDER BY id DESC LIMIT 12"
        ).fetchall()
        escrow_stats = c.execute(
            "SELECT COALESCE(SUM(total_budget),0) committed, COALESCE(SUM(funded_amount),0) funded, "
            "COALESCE(SUM(released_amount),0) released, COALESCE(SUM(refunded_amount),0) refunded FROM funding_agreements"
        ).fetchone()
        ver_stats = c.execute(
            "SELECT status, COUNT(*) n FROM verification_cases GROUP BY status"
        ).fetchall()
        chain_confirmed = c.execute(
            "SELECT COUNT(*) n FROM chain_commitments WHERE chain_status='confirmed'"
        ).fetchone()["n"]
        open_conflicts = c.execute(
            "SELECT COUNT(*) n FROM sync_conflicts WHERE resolution_status='open'"
        ).fetchone()["n"]

    trial = ledger_trial_balance()
    return {
        "counts": counts,
        "escrow_summary": dict(escrow_stats),
        "verification_breakdown": {r["status"]: r["n"] for r in ver_stats},
        "confirmed_chain_commitments": chain_confirmed,
        "open_sync_conflicts": open_conflicts,
        "ledger_balanced": trial["balanced"],
        "ledger_totals": trial["currency_totals"],
        "recent_activity": [dict(r) for r in recent],
    }


def ecosystem_learning_intelligence() -> dict[str, Any]:
    """Cross-project intervention effectiveness, evidence coverage gaps, and verified impact."""
    with connect() as c:
        ev_rows = [dict(r) for r in c.execute("SELECT * FROM evidence_sources").fetchall()]
        proj_rows = [parse_json_fields(dict(r)) for r in c.execute("SELECT * FROM projects").fetchall()]
        iv_rows = [parse_json_fields(dict(r)) for r in c.execute("SELECT * FROM interventions").fetchall()]
        eval_rows = [parse_json_fields(dict(r)) for r in c.execute("SELECT * FROM evaluations").fetchall()]
        ver_rows = [parse_json_fields(dict(r)) for r in c.execute("SELECT * FROM verification_cases").fetchall()]

    # Evidence coverage map by value-chain stage (highlights under-researched stages like transport/traders!)
    stage_coverage: dict[str, int] = {s: 0 for s in VALUE_CHAIN_STAGES}
    class_coverage: dict[str, int] = defaultdict(int)
    for e in ev_rows:
        st = (e.get("stage") or "").lower().replace(" ", "_")
        if st in stage_coverage:
            stage_coverage[st] += 1
        class_coverage[e["evidence_class"]] += 1

    under_researched_stages = [s for s, cnt in stage_coverage.items() if cnt == 0]

    # Cross-project intervention performance
    iv_map = {iv["id"]: iv for iv in iv_rows}
    proj_map = {p["id"]: p for p in proj_rows}
    approved_proj_ids = {
        v["project_id"] for v in ver_rows if v["status"] == "approved" and v.get("project_id")
    }

    performance = []
    for ev in eval_rows:
        proj = proj_map.get(ev["project_id"], {})
        iv = iv_map.get(proj.get("intervention_id"), {})
        performance.append(
            {
                "project_id": ev["project_id"],
                "project_name": proj.get("name", f"Project #{ev['project_id']}"),
                "commodity": proj.get("commodity", ""),
                "country": proj.get("country", ""),
                "intervention_name": iv.get("name", "Unspecified"),
                "indicator": ev["indicator"],
                "design": ev["design"],
                "baseline_value": ev["baseline_value"],
                "followup_value": ev["followup_value"],
                "absolute_change": ev["absolute_change"],
                "did_effect": ev["did_effect"],
                "net_economic_benefit": ev["net_economic_benefit"],
                "roi_pct": ev["roi_pct"],
                "independently_verified": ev["project_id"] in approved_proj_ids,
            }
        )

    return {
        "hotspots": diagnose_hotspots(),
        "evidence_coverage_by_stage": stage_coverage,
        "evidence_coverage_by_class": dict(class_coverage),
        "under_researched_stages": under_researched_stages,
        "intervention_performance": performance,
        "governance_note": (
            "Public ecosystem insights suppress personally identifying farmer records and preserve "
            "distinctions between empirical studies, synthetic demo pilots, and independently verified outcomes."
        ),
    }


def generate_project_impact_report(project_id: int) -> dict[str, Any]:
    """Generates a complete, auditable end-to-end project impact & Stellar verification report."""
    proj = get_project(project_id)
    if not proj:
        raise HTTPException(404, "Project not found.")

    with connect() as c:
        losses = [
            parse_json_fields(dict(r))
            for r in c.execute("SELECT * FROM loss_assessments WHERE project_id=?", (project_id,)).fetchall()
        ]
        lots = [
            dict(r)
            for r in c.execute("SELECT * FROM agricultural_lots WHERE project_id=?", (project_id,)).fetchall()
        ]
        obs_count = c.execute(
            "SELECT COUNT(*) n FROM observations WHERE project_id=?", (project_id,)
        ).fetchone()["n"]
        commitments = [
            dict(r)
            for r in c.execute(
                "SELECT id, subject_type, subject_id, digest, chain_network, contract_id, on_chain_id, tx_hash, chain_status, created_at "
                "FROM chain_commitments WHERE project_id=? ORDER BY id DESC",
                (project_id,),
            ).fetchall()
        ]
        txs = [
            dict(r)
            for r in c.execute(
                "SELECT id, transaction_type, amount, currency, settlement_asset, payee, reconciliation_status, stellar_tx_hash, journal_id, created_at "
                "FROM funding_transactions WHERE project_id=? ORDER BY id DESC",
                (project_id,),
            ).fetchall()
        ]

    trial = ledger_trial_balance(project_id=project_id)
    verified_cases = [v for v in proj["verifications"] if v["status"] == "approved"]
    return {
        "report_generated_at": now_iso(),
        "project": proj,
        "loss_assessments": losses,
        "lots_tracked": lots,
        "observation_count": obs_count,
        "evaluations": proj["evaluations"],
        "verifications": proj["verifications"],
        "independently_verified": len(verified_cases) > 0,
        "funding_agreements": proj["funding_agreements"],
        "funding_transactions": txs,
        "trial_balance": trial,
        "stellar_commitments": commitments,
        "limitations_disclosure": (
            "Illustrative pilot project records are explicitly labelled and must never be "
            "represented as empirical field impact. Cryptographic audit seals confirm record integrity and "
            "escrow rule enforcement, while physical harvest outcomes always require independent human verification."
        ),
    }


def render_impact_report_markdown(project_id: int) -> str:
    rep = generate_project_impact_report(project_id)
    p = rep["project"]
    lines = [
        f"# AgriVerity Executive Impact & Verification Report — {p['name']}",
        "",
        f"- **Generated At (UTC):** {rep['report_generated_at']}",
        f"- **Commodity & Geography:** {p['commodity']} · {p['country']} ({p['region']})",
        f"- **Lead Organisation:** {p['lead_organisation']}",
        f"- **Status:** `{p['status']}` | **Policy Version:** `v{p['policy_version']}` (`{p['policy_hash']}`)",
        f"- **Budget:** {p['budget']:,.2f} {p['currency']} | **Baseline → Target Loss:** {p['baseline_loss_pct']}% → {p['target_loss_pct']}%",
        f"- **Independent Verification Status:** {'APPROVED / VERIFIED' if rep['independently_verified'] else 'PENDING'}",
        f"- **Double-Entry Trial Balance:** {'BALANCED (Debits = Credits)' if rep['trial_balance']['balanced'] else 'IMBALANCED'}",
        "",
        "## Objective",
        p["objective"],
        "",
        "## Impact Evaluations & Economics",
    ]
    if rep["evaluations"]:
        for e in rep["evaluations"]:
            lines.append(
                f"- **{e['indicator']}** (`{e['design']}`): {e['baseline_value']}{e['unit']} → **{e['followup_value']}{e['unit']}** "
                f"(Change: {e['absolute_change']}{e['unit']}, Net Adjusted Impact: {e['did_effect']}) | "
                f"Net Financial Gain: **${e['net_economic_benefit']:,.2f}** (ROI: {e['roi_pct']}%) | "
                f"CO₂e Avoided: {e['environmental_co2e_saved_kg']:,.0f} kg"
            )
            lines.append(f"  - *Summary:* {e['interpretation']}")
    else:
        lines.append("- No evaluations recorded yet.")

    lines.extend(["", "## Independent Verification Cases"])
    for v in rep["verifications"]:
        lines.append(
            f"- Case #{v['id']} (`{v['status']}`): Standard `{v['standard']}`, Reviewer `{v['reviewer']}` ({v['reviewer_org']}), "
            f"Baseline {v['baseline_loss_bps']/100:.2f}% → Achieved {v['achieved_loss_bps']/100:.2f}%"
        )

    lines.extend(["", "## Tamper-Evident Audit Seals & Settlement Receipts"])
    for c in rep["stellar_commitments"]:
        lines.append(
            f"- Audit Seal #{c['id']} (`{c['subject_type']} #{c['subject_id']}`): Fingerprint `{c['digest']}` | "
            f"Status: `{c['chain_status']}` | Registry: `{c['contract_id']}` | Receipt: `{c['tx_hash']}`"
        )

    lines.extend(["", "## Methodological & Provenance Disclosure", rep["limitations_disclosure"], ""])
    return "\n".join(lines)
