"""Evidence-Grounded AI Research & Decision Support Engine.

Strict scientific safeguards:
- Every answer cites explicit database evidence IDs, source organisations, and licences.
- Never fabricates measurements, studies, or causal claims.
- Explicitly detects conflicting findings, counter-evidence, suspicious anomalies,
  and evidence gaps.
- Operates 100% deterministically offline via lexical/TF-IDF relevance scoring;
  degrades gracefully with zero external LLM API dependency required.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

from ..db import connect
from .common import parse_json_fields


def _tokenize(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(w) > 2]


def query_research_assistant(
    question: str, commodity: str = "", stage: str = "", country: str = ""
) -> dict[str, Any]:
    with connect() as c:
        ev_rows = [dict(r) for r in c.execute("SELECT * FROM evidence_sources").fetchall()]
        iv_rows = [parse_json_fields(dict(r)) for r in c.execute("SELECT * FROM interventions").fetchall()]
        loss_rows = [parse_json_fields(dict(r)) for r in c.execute("SELECT * FROM loss_assessments").fetchall()]
        claim_rows = [parse_json_fields(dict(r)) for r in c.execute("SELECT * FROM evidence_claims").fetchall()]

    query_tokens = _tokenize(f"{question} {commodity} {stage} {country}")
    if not query_tokens:
        query_tokens = ["loss"]

    # Build IDF weights over evidence corpus
    docs_tokens = []
    for e in ev_rows:
        blob = " ".join(
            [
                e.get("title", ""),
                e.get("source_org", ""),
                e.get("commodity", ""),
                e.get("stage", ""),
                e.get("country", ""),
                e.get("findings_summary", ""),
                e.get("limitations", ""),
                e.get("counter_evidence", ""),
                e.get("notes", ""),
            ]
        )
        docs_tokens.append(_tokenize(blob))

    n_docs = max(1, len(docs_tokens))
    df: Counter[str] = Counter()
    for toks in docs_tokens:
        for t in set(toks):
            df[t] += 1

    comm_l = (commodity or "").strip().lower()
    scored_evidence = []
    for e, toks in zip(ev_rows, docs_tokens):
        if comm_l:
            ev_comm_blob = f"{e.get('commodity', '')} {e.get('title', '')} {e.get('findings_summary', '')} {e.get('notes', '')}".lower()
            if comm_l not in ev_comm_blob:
                continue
        tf = Counter(toks)
        score = 0.0
        for qt in query_tokens:
            if tf[qt] > 0:
                idf = math.log((n_docs + 1) / (df[qt] + 1)) + 1.0
                score += (1.0 + math.log(tf[qt])) * idf
        if comm_l and comm_l in (e.get("commodity") or "").lower():
            score += 3.0
        if stage and stage.lower() in (e.get("stage") or "").lower():
            score += 2.5
        if country and country.lower() in (e.get("country") or "").lower():
            score += 2.0
        if score > 0:
            scored_evidence.append((round(score, 3), e))
    scored_evidence.sort(key=lambda x: x[0], reverse=True)
    top_evidence = scored_evidence[:5]

    # Match relevant interventions
    matched_interventions = []
    for iv in iv_rows:
        blob = f"{iv['name']} {iv['category']} {iv['mechanism']} {' '.join(iv.get('suitable_commodities', []))} {' '.join(iv.get('suitable_stages', []))}".lower()
        if comm_l and comm_l not in blob:
            continue
        overlap = sum(1 for qt in set(query_tokens) if qt in blob)
        if comm_l and any(comm_l in c.lower() for c in iv.get("suitable_commodities", [])):
            overlap += 3
        if overlap > 0:
            matched_interventions.append((overlap, iv))
    matched_interventions.sort(key=lambda x: x[0], reverse=True)

    # Contradictions & counter-evidence check
    contradictions = []
    for _, e in top_evidence:
        if e.get("counter_evidence"):
            contradictions.append(
                {
                    "evidence_id": e["id"],
                    "title": e["title"],
                    "counter_evidence": e["counter_evidence"],
                    "limitations": e["limitations"],
                }
            )
    explicit_claim_conflicts = [c for c in claim_rows if c.get("contradicts_claim_id")]

    # Relevant measured loss records
    rel_losses = [
        l
        for l in loss_rows
        if (not commodity or commodity.lower() in l["commodity"].lower())
        and (not stage or stage.lower() in l["stage"].lower())
        and (not country or country.lower() in l["country"].lower())
    ]

    if not top_evidence and not matched_interventions:
        return {
            "status": "insufficient_evidence",
            "question": question,
            "summary": (
                "Insufficient evidence in the AgriVerity knowledge base to answer this query with citations. "
                "Import relevant FAO FLW, Ceres2030, IFPRI, or field study records first; AgriVerity will not invent claims."
            ),
            "citations": [],
            "relevant_interventions": [],
            "contradictions_and_caveats": [],
            "safeguard_notice": "Zero-hallucination policy active: only stored, cited records are returned.",
        }

    citations = [
        {
            "evidence_id": e["id"],
            "relevance_score": sc,
            "title": e["title"],
            "source_org": e["source_org"],
            "publication_date": e["publication_date"],
            "evidence_class": e["evidence_class"],
            "country": e["country"],
            "commodity": e["commodity"],
            "stage": e["stage"],
            "findings_summary": e["findings_summary"],
            "limitations": e["limitations"],
            "licence": e["licence"],
            "doi_or_url": e["doi_or_url"],
        }
        for sc, e in top_evidence
    ]

    non_synth = [c for c in citations if c["evidence_class"] != "synthetic"]
    summary_parts = [
        f"Retrieved {len(citations)} cited evidence source(s) ({len(non_synth)} non-synthetic) and {len(matched_interventions[:4])} matching intervention option(s)."
    ]
    if rel_losses:
        avg_l = round(sum(x["physical_loss_pct"] for x in rel_losses) / len(rel_losses), 2)
        summary_parts.append(
            f"Recorded loss assessments matching filter (n={len(rel_losses)}) average {avg_l}% physical loss."
        )
    if contradictions:
        summary_parts.append(
            f"Important caveats/counter-evidence identified across {len(contradictions)} source(s); review before adopting."
        )

    return {
        "status": "grounded_response",
        "question": question,
        "summary": " ".join(summary_parts),
        "citations": citations,
        "relevant_interventions": [
            {
                "id": iv["id"],
                "name": iv["name"],
                "category": iv["category"],
                "evidence_strength": iv["evidence_strength"],
                "estimated_cost": iv["estimated_cost"],
                "currency": iv["currency"],
                "prerequisites": iv["prerequisites"],
                "risks": iv["risks"],
                "counter_evidence": iv["counter_evidence"],
            }
            for _, iv in matched_interventions[:4]
        ],
        "contradictions_and_caveats": contradictions,
        "explicit_claim_conflicts": explicit_claim_conflicts,
        "safeguard_notice": "All findings are traced strictly to stored evidence IDs with explicit provenance and limitations.",
    }


def detect_data_anomalies() -> dict[str, Any]:
    """Scans loss assessments, observations, evaluations, and financial records for inconsistencies."""
    findings: list[dict[str, Any]] = []
    with connect() as c:
        flagged_obs = c.execute(
            "SELECT id, subject, property, value, unit, anomaly_reason FROM observations WHERE quality_status='flagged_anomaly'"
        ).fetchall()
        for o in flagged_obs:
            findings.append(
                {
                    "severity": "high",
                    "entity_type": "observation",
                    "entity_id": o["id"],
                    "issue": f"Sensor/measurement anomaly on {o['subject']} ({o['property']}={o['value']} {o['unit']}): {o['anomaly_reason']}",
                }
            )

        extreme_losses = c.execute(
            "SELECT id, commodity, stage, physical_loss_pct, uncertainty_pct, provenance_class FROM loss_assessments WHERE physical_loss_pct > 60 OR physical_loss_pct = 0"
        ).fetchall()
        for l in extreme_losses:
            findings.append(
                {
                    "severity": "medium",
                    "entity_type": "loss_assessment",
                    "entity_id": l["id"],
                    "issue": f"Extreme physical loss value ({l['physical_loss_pct']}%) for {l['commodity']} at {l['stage']}; verify weighing logs.",
                }
            )

        weak_evals = c.execute(
            "SELECT id, project_id, indicator, design, sample_size FROM evaluations WHERE design='before_after_descriptive' AND (sample_size IS NULL OR sample_size < 10)"
        ).fetchall()
        for ev in weak_evals:
            findings.append(
                {
                    "severity": "low",
                    "entity_type": "evaluation",
                    "entity_id": ev["id"],
                    "issue": f"Evaluation #{ev['id']} ({ev['indicator']}) uses descriptive before/after with small/unspecified sample size ({ev['sample_size']}); do not claim causal attribution.",
                }
            )

        unrecon_tx = c.execute(
            "SELECT id, project_id, transaction_type, amount, currency FROM funding_transactions WHERE reconciliation_status='pending_chain'"
        ).fetchall()
        for tx in unrecon_tx:
            findings.append(
                {
                    "severity": "medium",
                    "entity_type": "funding_transaction",
                    "entity_id": tx["id"],
                    "issue": f"Transaction #{tx['id']} ({tx['transaction_type']} {tx['amount']} {tx['currency']}) is pending on-chain reconciliation.",
                }
            )

        open_conflicts = c.execute(
            "SELECT id, client_uuid, entity_type, conflict_reason FROM sync_conflicts WHERE resolution_status='open'"
        ).fetchall()
        for cf in open_conflicts:
            findings.append(
                {
                    "severity": "high",
                    "entity_type": "sync_conflict",
                    "entity_id": cf["id"],
                    "issue": f"Open offline sync conflict ({cf['entity_type']} {cf['client_uuid']}): {cf['conflict_reason']}",
                }
            )

    return {
        "total_anomalies": len(findings),
        "findings": findings,
    }
