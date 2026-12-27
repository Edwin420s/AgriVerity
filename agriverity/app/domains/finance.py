"""Financial Accounting, Soroban Escrow, Graduated RBF, Cooperative Pools,
Batch Payouts, Immutable Reversals & Conditional Agricultural Finance domain.
"""
from __future__ import annotations

import csv
import io
import json
import uuid
from typing import Any, Optional
from fastapi import HTTPException

from ..db import connect, transaction
from .common import deterministic_manifest, now_iso, parse_json_fields, write_audit_and_outbox

# Double-entry account routing per financial event type
ACCOUNT_MAPPING: dict[str, tuple[str, str]] = {
    "commitment": ("committed_funds", "funding_source"),
    "receipt": ("funds_received", "funding_source"),
    "deposit": ("escrow_vault", "funding_source"),
    "escrow_lock": ("escrow_vault", "funds_received"),
    "disbursement": ("settled_disbursement", "escrow_vault"),
    "rbf_payout": ("settled_disbursement", "escrow_vault"),
    "supplier_payout": ("settled_disbursement", "escrow_vault"),
    "farmer_payout": ("settled_disbursement", "escrow_vault"),
    "verifier_fee": ("settled_disbursement", "escrow_vault"),
    "refund": ("refund_liability", "escrow_vault"),
    "fee": ("fx_fee_expense", "escrow_vault"),
    "adjustment": ("available_for_release", "funding_source"),
}


def _post_journal(
    conn,
    project_id: int,
    debit_account: str,
    credit_account: str,
    amount: float,
    currency: str,
    description: str,
    reference: str = "",
    stellar_tx_hash: str = "",
    reversal_of_journal_id: Optional[str] = None,
    ts: Optional[str] = None,
) -> str:
    journal_id = str(uuid.uuid4())
    timestamp = ts or now_iso()
    conn.execute(
        """INSERT INTO ledger_entries(
            journal_id, project_id, account_code, direction, amount, currency,
            description, reference, stellar_tx_hash, reversal_of_journal_id, created_at
        ) VALUES(?, ?, ?, 'debit', ?, ?, ?, ?, ?, ?, ?)""",
        (
            journal_id,
            project_id,
            debit_account,
            amount,
            currency,
            description,
            reference,
            stellar_tx_hash,
            reversal_of_journal_id,
            timestamp,
        ),
    )
    conn.execute(
        """INSERT INTO ledger_entries(
            journal_id, project_id, account_code, direction, amount, currency,
            description, reference, stellar_tx_hash, reversal_of_journal_id, created_at
        ) VALUES(?, ?, ?, 'credit', ?, ?, ?, ?, ?, ?, ?)""",
        (
            journal_id,
            project_id,
            credit_account,
            amount,
            currency,
            description,
            reference,
            stellar_tx_hash,
            reversal_of_journal_id,
            timestamp,
        ),
    )
    return journal_id


def list_funding_agreements(project_id: Optional[int] = None) -> list[dict[str, Any]]:
    with connect() as c:
        if project_id is not None:
            rows = c.execute(
                "SELECT * FROM funding_agreements WHERE project_id=? ORDER BY id DESC",
                (project_id,),
            ).fetchall()
        else:
            rows = c.execute("SELECT * FROM funding_agreements ORDER BY id DESC").fetchall()
        contribs = c.execute("SELECT * FROM pool_contributions ORDER BY id ASC").fetchall()
    cmap: dict[int, list[dict[str, Any]]] = {}
    for x in contribs:
        xd = dict(x)
        cmap.setdefault(xd["agreement_id"], []).append(xd)

    out = []
    for r in rows:
        d = dict(r)
        d["rbf_enabled"] = bool(d["rbf_enabled"])
        d["is_cooperative_pool"] = bool(d["is_cooperative_pool"])
        d["available_balance"] = round(
            float(d["funded_amount"]) - float(d["released_amount"]) - float(d["refunded_amount"]), 4
        )
        c_list = cmap.get(d["id"], [])
        total_f = float(d["funded_amount"])
        for item in c_list:
            item["share_pct"] = round(item["amount"] / total_f * 100.0, 2) if total_f > 0 else 0.0
        d["contributions"] = c_list
        out.append(d)
    return out


def get_funding_agreement(agreement_id: int) -> Optional[dict[str, Any]]:
    matches = [a for a in list_funding_agreements() if a["id"] == agreement_id]
    return matches[0] if matches else None


def create_funding_agreement(data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    if data.get("rbf_enabled"):
        if data.get("rbf_full_reduction_bps", 0) <= 0 or data.get("rbf_min_reduction_bps", 0) > data.get(
            "rbf_full_reduction_bps", 0
        ):
            raise HTTPException(422, "Invalid RBF basis-point thresholds.")
    with connect() as c:
        if not c.execute("SELECT 1 FROM projects WHERE id=?", (data["project_id"],)).fetchone():
            raise HTTPException(404, f"Project {data['project_id']} not found.")
    ts = now_iso()
    with transaction() as c:
        cur = c.execute(
            """INSERT INTO funding_agreements(
                org_id, project_id, title, funder_name, funder_stellar_address,
                implementer_name, implementer_stellar_address, asset_code, asset_issuer_or_sac,
                total_budget, funded_amount, released_amount, refunded_amount,
                approval_threshold, deadline_ledger, rbf_enabled, rbf_min_reduction_bps,
                rbf_full_reduction_bps, is_cooperative_pool, status, created_at, updated_at
            ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, 0, ?, ?, ?, ?, ?, ?, 'active', ?, ?)""",
            (
                actor.get("org_id"),
                data["project_id"],
                data["title"],
                data.get("funder_name", actor["id"]),
                data.get("funder_stellar_address", ""),
                data.get("implementer_name", ""),
                data.get("implementer_stellar_address", ""),
                data.get("asset_code", "USDC"),
                data.get("asset_issuer_or_sac", ""),
                float(data["total_budget"]),
                int(data.get("approval_threshold", 1)),
                int(data.get("deadline_ledger", 0)),
                1 if data.get("rbf_enabled") else 0,
                int(data.get("rbf_min_reduction_bps", 0)),
                int(data.get("rbf_full_reduction_bps", 0)),
                1 if data.get("is_cooperative_pool") else 0,
                ts,
                ts,
            ),
        )
        aid = cur.lastrowid
        # Post commitment journal entry
        _post_journal(
            c,
            data["project_id"],
            "committed_funds",
            "funding_source",
            float(data["total_budget"]),
            data.get("asset_code", "USDC"),
            f"Funding agreement committed: {data['title']}",
            reference=f"agreement:{aid}",
            ts=ts,
        )
        write_audit_and_outbox(
            c,
            actor["id"],
            "created",
            "funding_agreement",
            aid,
            {"title": data["title"], "total_budget": float(data["total_budget"]), "rbf_enabled": bool(data.get("rbf_enabled"))},
            actor_role=actor.get("role", ""),
            outbox_event="funding_agreement.created",
            ts=ts,
        )
    return get_funding_agreement(aid)


def fund_agreement(agreement_id: int, data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    agr = get_funding_agreement(agreement_id)
    if not agr:
        raise HTTPException(404, "Funding agreement not found.")
    if agr["status"] == "cancelled":
        raise HTTPException(409, "Cannot fund a cancelled agreement.")

    amount = float(data["amount"])
    ts = now_iso()
    with transaction() as c:
        c.execute(
            """INSERT INTO pool_contributions(
                agreement_id, contributor_name, contributor_stellar_address, amount,
                asset_code, status, stellar_tx_hash, contributed_at
            ) VALUES(?, ?, ?, ?, ?, 'confirmed', ?, ?)""",
            (
                agreement_id,
                data["contributor_name"],
                data.get("contributor_stellar_address", ""),
                amount,
                agr["asset_code"],
                data.get("stellar_tx_hash", ""),
                ts,
            ),
        )
        new_funded = round(float(agr["funded_amount"]) + amount, 4)
        new_status = "funded" if new_funded >= float(agr["total_budget"]) else "active"
        c.execute(
            "UPDATE funding_agreements SET funded_amount=?, status=?, updated_at=? WHERE id=?",
            (new_funded, new_status, ts, agreement_id),
        )
        credit_acct = "cooperative_pool_equity" if agr["is_cooperative_pool"] else "funding_source"
        journal_id = _post_journal(
            c,
            agr["project_id"],
            "escrow_vault",
            credit_acct,
            amount,
            agr["asset_code"],
            f"Escrow deposit by {data['contributor_name']}",
            reference=data.get("external_reference") or f"agreement:{agreement_id}",
            stellar_tx_hash=data.get("stellar_tx_hash", ""),
            ts=ts,
        )
        recon = "reconciled" if data.get("stellar_tx_hash") else "unreconciled"
        c.execute(
            """INSERT INTO funding_transactions(
                org_id, project_id, agreement_id, transaction_type, amount, currency,
                settlement_asset, fx_rate, net_settlement_amount, payer, payee,
                provider, external_reference, stellar_tx_hash, journal_id,
                reconciliation_status, status, notes, created_at
            ) VALUES(?, ?, ?, 'deposit', ?, ?, ?, 1.0, ?, ?, ?, 'stellar_soroban', ?, ?, ?, ?, 'confirmed', ?, ?)""",
            (
                actor.get("org_id"),
                agr["project_id"],
                agreement_id,
                amount,
                agr["asset_code"],
                agr["asset_code"],
                amount,
                data["contributor_name"],
                f"Escrow #{agreement_id}",
                data.get("external_reference", ""),
                data.get("stellar_tx_hash", ""),
                journal_id,
                recon,
                f"Pool/Escrow funding deposit into agreement #{agreement_id}",
                ts,
            ),
        )
        write_audit_and_outbox(
            c,
            actor["id"],
            "funded",
            "funding_agreement",
            agreement_id,
            {"contributor": data["contributor_name"], "amount": amount, "journal_id": journal_id},
            actor_role=actor.get("role", ""),
            outbox_event="funding_agreement.funded",
            ts=ts,
        )
    return get_funding_agreement(agreement_id)


def compute_graduated_rbf_payout(
    milestone_amount: float,
    baseline_loss_bps: int,
    achieved_loss_bps: int,
    min_reduction_bps: int,
    full_reduction_bps: int,
) -> dict[str, Any]:
    """Computes graduated Results-Based Financing (RBF) disbursement matching Soroban contract math."""
    reduction_bps = max(0, baseline_loss_bps - achieved_loss_bps)
    if reduction_bps < min_reduction_bps:
        return {
            "eligible": False,
            "reduction_bps": reduction_bps,
            "payout_ratio": 0.0,
            "payout_amount": 0.0,
            "reason": f"Verified loss reduction ({reduction_bps} bps) is below minimum RBF threshold ({min_reduction_bps} bps).",
        }
    if full_reduction_bps <= 0 or reduction_bps >= full_reduction_bps:
        return {
            "eligible": True,
            "reduction_bps": reduction_bps,
            "payout_ratio": 1.0,
            "payout_amount": round(milestone_amount, 4),
            "reason": "Full RBF target achieved (100% disbursement).",
        }
    ratio = round(reduction_bps / float(full_reduction_bps), 6)
    payout = round(milestone_amount * ratio, 4)
    return {
        "eligible": True,
        "reduction_bps": reduction_bps,
        "payout_ratio": ratio,
        "payout_amount": payout,
        "reason": f"Graduated RBF disbursement ({round(ratio * 100, 2)}% of milestone amount for {reduction_bps}/{full_reduction_bps} bps reduction).",
    }


def release_milestone_funds(
    milestone_id: int,
    agreement_id: int,
    actor: dict[str, Any],
    stellar_tx_hash: str = "",
) -> dict[str, Any]:
    """Enforces ALL financial & verification invariants before disbursing milestone funds:
    1. Milestone not already released (prevents double-spend).
    2. Milestone not disputed.
    3. Approval count >= threshold.
    4. If linked to verification case -> case must be APPROVED and NOT disputed.
    5. If RBF milestone -> computes graduated payout via verified baseline vs achieved bps.
    6. Available escrow balance >= payout amount.
    7. Posts balanced double-entry journal & updates escrow/milestone atomically.
    """
    with connect() as c:
        ms_row = c.execute("SELECT * FROM project_milestones WHERE id=?", (milestone_id,)).fetchone()
    if not ms_row:
        raise HTTPException(404, "Milestone not found.")
    ms = parse_json_fields(dict(ms_row))

    if ms["status"] == "released":
        raise HTTPException(409, "Invariant violation: milestone funds were already released.")
    if ms["status"] == "disputed":
        raise HTTPException(409, "Invariant violation: disputed milestone cannot be released.")

    agr = get_funding_agreement(agreement_id)
    if not agr:
        raise HTTPException(404, "Funding agreement not found.")
    if agr["status"] == "cancelled":
        raise HTTPException(409, "Funding agreement is cancelled.")

    approvals = ms.get("approvals", [])
    required_approvals = max(int(ms["approval_threshold"]), int(agr["approval_threshold"]))
    if len(approvals) < required_approvals:
        raise HTTPException(
            409,
            f"Insufficient approvals: {len(approvals)} of {required_approvals} required.",
        )

    payout_amount = float(ms["amount"])
    rbf_detail = None
    tx_type = "disbursement"

    if ms.get("verification_case_id"):
        with connect() as c:
            vrow = c.execute(
                "SELECT * FROM verification_cases WHERE id=?", (ms["verification_case_id"],)
            ).fetchone()
        if not vrow:
            raise HTTPException(404, "Linked verification case not found.")
        if vrow["status"] != "approved":
            raise HTTPException(
                409,
                f"Invariant violation: verification case #{vrow['id']} has status '{vrow['status']}', not 'approved'.",
            )
        if ms["is_rbf"]:
            tx_type = "rbf_payout"
            rbf_detail = compute_graduated_rbf_payout(
                payout_amount,
                int(vrow["baseline_loss_bps"]),
                int(vrow["achieved_loss_bps"]),
                int(agr["rbf_min_reduction_bps"]),
                int(agr["rbf_full_reduction_bps"]),
            )
            if not rbf_detail["eligible"]:
                raise HTTPException(409, rbf_detail["reason"])
            payout_amount = rbf_detail["payout_amount"]
    elif ms["is_rbf"]:
        raise HTTPException(422, "RBF milestone requires a linked approved verification_case_id.")

    if payout_amount > agr["available_balance"]:
        raise HTTPException(
            409,
            f"Invariant violation: payout ({payout_amount}) exceeds available escrow balance ({agr['available_balance']}).",
        )

    ts = now_iso()
    with transaction() as c:
        journal_id = _post_journal(
            c,
            agr["project_id"],
            "settled_disbursement",
            "escrow_vault",
            payout_amount,
            agr["asset_code"],
            f"Milestone #{milestone_id} release: {ms['title']}",
            reference=f"milestone:{milestone_id}",
            stellar_tx_hash=stellar_tx_hash,
            ts=ts,
        )
        c.execute(
            "UPDATE project_milestones SET status='released', released_amount=?, agreement_id=?, stellar_tx_hash=?, updated_at=? WHERE id=?",
            (payout_amount, agreement_id, stellar_tx_hash, ts, milestone_id),
        )
        new_released = round(float(agr["released_amount"]) + payout_amount, 4)
        c.execute(
            "UPDATE funding_agreements SET released_amount=?, updated_at=? WHERE id=?",
            (new_released, ts, agreement_id),
        )
        recon = "reconciled" if stellar_tx_hash else "pending_chain"
        cur = c.execute(
            """INSERT INTO funding_transactions(
                org_id, project_id, agreement_id, milestone_id, transaction_type, amount,
                currency, settlement_asset, fx_rate, net_settlement_amount, payer, payee,
                payee_stellar_address, provider, external_reference, stellar_tx_hash,
                journal_id, reconciliation_status, status, notes, created_at
            ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, 1.0, ?, ?, ?, ?, 'stellar_soroban', ?, ?, ?, ?, 'released', ?, ?)""",
            (
                actor.get("org_id"),
                agr["project_id"],
                agreement_id,
                milestone_id,
                tx_type,
                payout_amount,
                agr["asset_code"],
                agr["asset_code"],
                payout_amount,
                f"Escrow #{agreement_id}",
                ms["recipient_name"],
                ms["recipient_stellar_address"],
                f"milestone:{milestone_id}",
                stellar_tx_hash,
                journal_id,
                recon,
                rbf_detail["reason"] if rbf_detail else f"Approved milestone disbursement ({len(approvals)} approvals)",
                ts,
            ),
        )
        tx_id = cur.lastrowid
        write_audit_and_outbox(
            c,
            actor["id"],
            "milestone_released",
            "project_milestone",
            milestone_id,
            {
                "agreement_id": agreement_id,
                "payout_amount": payout_amount,
                "journal_id": journal_id,
                "rbf": rbf_detail,
            },
            actor_role=actor.get("role", ""),
            outbox_event="milestone.released",
            ts=ts,
        )
    return {
        "transaction_id": tx_id,
        "milestone_id": milestone_id,
        "agreement_id": agreement_id,
        "payout_amount": payout_amount,
        "asset_code": agr["asset_code"],
        "journal_id": journal_id,
        "rbf_calculation": rbf_detail,
        "reconciliation_status": recon,
        "released_at": ts,
    }


