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


def record_funding_transaction(data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    tx_type = data["transaction_type"]
    amount = float(data["amount"])
    fx_rate = float(data.get("fx_rate", 1.0))
    provider_fee = float(data.get("provider_fee", 0.0))
    network_fee = float(data.get("network_fee", 0.0))
    net_settlement = round(max(0.0, amount * fx_rate - provider_fee - network_fee), 4)
    debit_acct, credit_acct = ACCOUNT_MAPPING.get(
        tx_type, ("settled_disbursement", "escrow_vault")
    )
    ts = now_iso()
    with transaction() as c:
        if not c.execute("SELECT 1 FROM projects WHERE id=?", (data["project_id"],)).fetchone():
            raise HTTPException(404, f"Project {data['project_id']} not found.")
        journal_id = _post_journal(
            c,
            data["project_id"],
            debit_acct,
            credit_acct,
            amount,
            data.get("currency", "USD"),
            f"{tx_type}: {data.get('notes', '')}".strip(": "),
            reference=data.get("external_reference", ""),
            stellar_tx_hash=data.get("stellar_tx_hash", ""),
            ts=ts,
        )
        if provider_fee > 0:
            _post_journal(
                c,
                data["project_id"],
                "fx_fee_expense",
                "escrow_vault",
                provider_fee,
                data.get("currency", "USD"),
                f"Provider/anchor fee for {tx_type}",
                reference=data.get("fx_quote_ref", ""),
                ts=ts,
            )
        recon = "reconciled" if data.get("stellar_tx_hash") else "unreconciled"
        cur = c.execute(
            """INSERT INTO funding_transactions(
                org_id, project_id, agreement_id, milestone_id, transaction_type, amount,
                currency, settlement_asset, fx_rate, fx_quote_ref, provider_fee, network_fee,
                net_settlement_amount, payer, payee, payee_stellar_address, provider,
                anchor_domain, external_reference, stellar_tx_hash, journal_id,
                reconciliation_status, status, notes, created_at
            ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                actor.get("org_id"),
                data["project_id"],
                data.get("agreement_id"),
                data.get("milestone_id"),
                tx_type,
                amount,
                data.get("currency", "USD"),
                data.get("settlement_asset", "USDC"),
                fx_rate,
                data.get("fx_quote_ref", ""),
                provider_fee,
                network_fee,
                net_settlement,
                data.get("payer", ""),
                data.get("payee", ""),
                data.get("payee_stellar_address", ""),
                data.get("provider", "stellar_soroban"),
                data.get("anchor_domain", ""),
                data.get("external_reference", ""),
                data.get("stellar_tx_hash", ""),
                journal_id,
                recon,
                data.get("status", "recorded"),
                data.get("notes", ""),
                ts,
            ),
        )
        tid = cur.lastrowid
        write_audit_and_outbox(
            c,
            actor["id"],
            "recorded",
            "funding_transaction",
            tid,
            {"journal_id": journal_id, "amount": amount, "currency": data.get("currency", "USD"), "type": tx_type},
            actor_role=actor.get("role", ""),
            outbox_event="funding.recorded",
            ts=ts,
        )
    with connect() as c:
        return dict(c.execute("SELECT * FROM funding_transactions WHERE id=?", (tid,)).fetchone())


def execute_batch_payout(data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    agr = get_funding_agreement(data["agreement_id"])
    if not agr:
        raise HTTPException(404, "Funding agreement not found.")
    if agr["status"] == "cancelled":
        raise HTTPException(409, "Cannot disburse funds from a cancelled funding agreement.")
    total = round(sum(float(item["amount"]) for item in data["items"]), 4)
    if total > agr["available_balance"]:
        raise HTTPException(
            409,
            f"Batch payout total ({total}) exceeds available escrow balance ({agr['available_balance']}).",
        )
    ts = now_iso()
    created_txs = []
    with transaction() as c:
        for item in data["items"]:
            amt = float(item["amount"])
            tx_type = "farmer_payout" if item.get("recipient_role") == "farmer" else "supplier_payout"
            jid = _post_journal(
                c,
                agr["project_id"],
                "settled_disbursement",
                "escrow_vault",
                amt,
                data.get("currency", agr["asset_code"]),
                f"Batch payout to {item['recipient_name']} ({item.get('recipient_role', 'beneficiary')})",
                reference=f"batch:agr:{agr['id']}",
                ts=ts,
            )
            cur = c.execute(
                """INSERT INTO funding_transactions(
                    org_id, project_id, agreement_id, transaction_type, amount, currency,
                    settlement_asset, fx_rate, net_settlement_amount, payer, payee,
                    payee_stellar_address, provider, external_reference, journal_id,
                    reconciliation_status, status, notes, created_at
                ) VALUES(?, ?, ?, ?, ?, ?, ?, 1.0, ?, ?, ?, ?, 'stellar_soroban', ?, ?, 'pending_chain', 'disbursed', ?, ?)""",
                (
                    actor.get("org_id"),
                    agr["project_id"],
                    agr["id"],
                    tx_type,
                    amt,
                    data.get("currency", agr["asset_code"]),
                    data.get("settlement_asset", agr["asset_code"]),
                    amt,
                    f"Escrow #{agr['id']}",
                    item["recipient_name"],
                    item.get("stellar_address", ""),
                    f"batch:agr:{agr['id']}",
                    jid,
                    data.get("notes", ""),
                    ts,
                ),
            )
            created_txs.append({"id": cur.lastrowid, "payee": item["recipient_name"], "amount": amt, "journal_id": jid})
        new_released = round(float(agr["released_amount"]) + total, 4)
        c.execute(
            "UPDATE funding_agreements SET released_amount=?, updated_at=? WHERE id=?",
            (new_released, ts, agr["id"]),
        )
        write_audit_and_outbox(
            c,
            actor["id"],
            "batch_payout",
            "funding_agreement",
            agr["id"],
            {"recipient_count": len(created_txs), "total_amount": total},
            actor_role=actor.get("role", ""),
            outbox_event="funding.batch_payout",
            ts=ts,
        )
    return {"agreement_id": agr["id"], "recipient_count": len(created_txs), "total_disbursed": total, "transactions": created_txs}


def reverse_funding_transaction(tx_id: int, reason: str, actor: dict[str, Any]) -> dict[str, Any]:
    """Creates an explicit reversing double-entry journal without altering original history."""
    with connect() as c:
        orig = c.execute("SELECT * FROM funding_transactions WHERE id=?", (tx_id,)).fetchone()
        if not orig:
            raise HTTPException(404, "Funding transaction not found.")
        orig_d = dict(orig)
        if orig_d["reconciliation_status"] == "reversed":
            raise HTTPException(409, "Transaction has already been reversed.")
        orig_entries = c.execute(
            "SELECT * FROM ledger_entries WHERE journal_id=?", (orig_d["journal_id"],)
        ).fetchall()

    ts = now_iso()
    rev_journal = str(uuid.uuid4())
    with transaction() as c:
        for e in orig_entries:
            flipped = "credit" if e["direction"] == "debit" else "debit"
            c.execute(
                """INSERT INTO ledger_entries(
                    journal_id, project_id, account_code, direction, amount, currency,
                    description, reference, reversal_of_journal_id, created_at
                ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    rev_journal,
                    e["project_id"],
                    e["account_code"],
                    flipped,
                    e["amount"],
                    e["currency"],
                    f"REVERSAL of journal {orig_d['journal_id']}: {reason}",
                    f"reversal:{tx_id}",
                    orig_d["journal_id"],
                    ts,
                ),
            )
        c.execute(
            "UPDATE funding_transactions SET reconciliation_status='reversed' WHERE id=?", (tx_id,)
        )
        cur = c.execute(
            """INSERT INTO funding_transactions(
                org_id, project_id, agreement_id, transaction_type, amount, currency,
                settlement_asset, fx_rate, net_settlement_amount, payer, payee,
                provider, external_reference, journal_id, reversal_of_id,
                reconciliation_status, status, notes, created_at
            ) VALUES(?, ?, ?, 'adjustment', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'reconciled', 'reversal', ?, ?)""",
            (
                actor.get("org_id"),
                orig_d["project_id"],
                orig_d["agreement_id"],
                orig_d["amount"],
                orig_d["currency"],
                orig_d["settlement_asset"],
                orig_d["fx_rate"],
                orig_d["net_settlement_amount"],
                orig_d["payee"],
                orig_d["payer"],
                orig_d["provider"],
                f"reversal:{tx_id}",
                rev_journal,
                tx_id,
                reason,
                ts,
            ),
        )
        rev_tx_id = cur.lastrowid
        write_audit_and_outbox(
            c,
            actor["id"],
            "reversed",
            "funding_transaction",
            tx_id,
            {"reversal_tx_id": rev_tx_id, "reversal_journal_id": rev_journal, "reason": reason},
            actor_role=actor.get("role", ""),
            ts=ts,
        )
    return {"original_tx_id": tx_id, "reversal_tx_id": rev_tx_id, "reversal_journal_id": rev_journal, "reason": reason}


def cancel_funding_agreement(agreement_id: int, reason: str, actor: dict[str, Any]) -> dict[str, Any]:
    if actor["role"] not in ("funder", "admin"):
        raise HTTPException(403, "Funder or admin role required to cancel an escrow agreement.")
    agr = get_funding_agreement(agreement_id)
    if not agr:
        raise HTTPException(404, "Funding agreement not found.")
    if agr["status"] == "cancelled":
        raise HTTPException(409, "Agreement is already cancelled.")
    ts = now_iso()
    with transaction() as c:
        c.execute(
            "UPDATE funding_agreements SET status='cancelled', updated_at=? WHERE id=?",
            (ts, agreement_id),
        )
        write_audit_and_outbox(
            c,
            actor["id"],
            "cancelled",
            "funding_agreement",
            agreement_id,
            {"reason": reason, "unspent_pool": agr["available_balance"]},
            actor_role=actor.get("role", ""),
            outbox_event="funding_agreement.cancelled",
            ts=ts,
        )
    return get_funding_agreement(agreement_id)


def refund_pool_contributor(
    agreement_id: int, contribution_id: int, actor: dict[str, Any]
) -> dict[str, Any]:
    """Refunds a contributor's proportional share of remaining unspent escrow funds after cancellation."""
    agr = get_funding_agreement(agreement_id)
    if not agr:
        raise HTTPException(404, "Funding agreement not found.")
    if agr["status"] != "cancelled":
        raise HTTPException(409, "Agreement must be cancelled before claiming proportional refunds.")

    with connect() as c:
        crow = c.execute(
            "SELECT * FROM pool_contributions WHERE id=? AND agreement_id=?",
            (contribution_id, agreement_id),
        ).fetchone()
    if not crow:
        raise HTTPException(404, "Contribution record not found.")
    contrib = dict(crow)
    if float(contrib["refunded_amount"]) > 0:
        raise HTTPException(409, "Invariant violation: contributor has already been refunded.")

    unspent_pool = round(float(agr["funded_amount"]) - float(agr["released_amount"]), 4)
    if unspent_pool <= 0 or float(agr["funded_amount"]) <= 0:
        raise HTTPException(409, "No unspent balance remains to refund.")

    refund_amount = round(unspent_pool * (float(contrib["amount"]) / float(agr["funded_amount"])), 4)
    if refund_amount <= 0 or refund_amount > agr["available_balance"] + 0.001:
        raise HTTPException(409, "Calculated refund exceeds available escrow balance.")

    ts = now_iso()
    with transaction() as c:
        c.execute(
            "UPDATE pool_contributions SET refunded_amount=?, status='refunded' WHERE id=?",
            (refund_amount, contribution_id),
        )
        new_refunded = round(float(agr["refunded_amount"]) + refund_amount, 4)
        c.execute(
            "UPDATE funding_agreements SET refunded_amount=?, updated_at=? WHERE id=?",
            (new_refunded, ts, agreement_id),
        )
        journal_id = _post_journal(
            c,
            agr["project_id"],
            "refund_liability",
            "escrow_vault",
            refund_amount,
            agr["asset_code"],
            f"Proportional pool refund to {contrib['contributor_name']}",
            reference=f"refund:agr:{agreement_id}:contrib:{contribution_id}",
            ts=ts,
        )
        c.execute(
            """INSERT INTO funding_transactions(
                org_id, project_id, agreement_id, transaction_type, amount, currency,
                settlement_asset, fx_rate, net_settlement_amount, payer, payee,
                payee_stellar_address, provider, external_reference, journal_id,
                reconciliation_status, status, notes, created_at
            ) VALUES(?, ?, ?, 'refund', ?, ?, ?, 1.0, ?, ?, ?, ?, 'stellar_soroban', ?, ?, 'pending_chain', 'refunded', ?, ?)""",
            (
                actor.get("org_id"),
                agr["project_id"],
                agreement_id,
                refund_amount,
                agr["asset_code"],
                agr["asset_code"],
                refund_amount,
                f"Escrow #{agreement_id}",
                contrib["contributor_name"],
                contrib["contributor_stellar_address"],
                f"refund:{contribution_id}",
                journal_id,
                f"Proportional cooperative pool refund ({round(float(contrib['amount'])/float(agr['funded_amount'])*100,2)}% share of {unspent_pool})",
                ts,
            ),
        )
        write_audit_and_outbox(
            c,
            actor["id"],
            "contributor_refunded",
            "funding_agreement",
            agreement_id,
            {"contribution_id": contribution_id, "contributor": contrib["contributor_name"], "refund_amount": refund_amount},
            outbox_event="funding_agreement.refunded",
            ts=ts,
        )
    return {
        "agreement_id": agreement_id,
        "contribution_id": contribution_id,
        "contributor_name": contrib["contributor_name"],
        "refund_amount": refund_amount,
        "asset_code": agr["asset_code"],
        "journal_id": journal_id,
    }


def list_funding_transactions(project_id: Optional[int] = None, limit: int = 200) -> list[dict[str, Any]]:
    with connect() as c:
        if project_id is not None:
            rows = c.execute(
                "SELECT * FROM funding_transactions WHERE project_id=? ORDER BY id DESC LIMIT ?",
                (project_id, max(1, min(limit, 500))),
            ).fetchall()
        else:
            rows = c.execute(
                "SELECT * FROM funding_transactions ORDER BY id DESC LIMIT ?",
                (max(1, min(limit, 500)),),
            ).fetchall()
    return [dict(r) for r in rows]


def ledger_trial_balance(project_id: Optional[int] = None) -> dict[str, Any]:
    with connect() as c:
        if project_id is not None:
            rows = c.execute(
                "SELECT account_code, currency, direction, SUM(amount) total FROM ledger_entries "
                "WHERE project_id=? GROUP BY account_code, currency, direction ORDER BY currency, account_code",
                (project_id,),
            ).fetchall()
            totals = c.execute(
                "SELECT currency, direction, SUM(amount) total FROM ledger_entries WHERE project_id=? GROUP BY currency, direction",
                (project_id,),
            ).fetchall()
        else:
            rows = c.execute(
                "SELECT account_code, currency, direction, SUM(amount) total FROM ledger_entries "
                "GROUP BY account_code, currency, direction ORDER BY currency, account_code"
            ).fetchall()
            totals = c.execute(
                "SELECT currency, direction, SUM(amount) total FROM ledger_entries GROUP BY currency, direction"
            ).fetchall()

    balance_check: dict[str, dict[str, float]] = {}
    for t in totals:
        balance_check.setdefault(t["currency"], {"debit": 0.0, "credit": 0.0})[t["direction"]] = round(
            float(t["total"]), 4
        )
    balanced = all(
        abs(v["debit"] - v["credit"]) < 1e-3 for v in balance_check.values()
    )
    return {
        "balanced": balanced,
        "currency_totals": balance_check,
        "accounts": [dict(r) for r in rows],
    }


def export_ledger_csv(project_id: Optional[int] = None) -> str:
    """Exports the complete double-entry ledger as a standard accounting CSV."""
    with connect() as c:
        if project_id is not None:
            rows = c.execute(
                "SELECT id, journal_id, project_id, account_code, direction, amount, currency, "
                "description, reference, stellar_tx_hash, reversal_of_journal_id, created_at "
                "FROM ledger_entries WHERE project_id=? ORDER BY id ASC",
                (project_id,),
            ).fetchall()
        else:
            rows = c.execute(
                "SELECT id, journal_id, project_id, account_code, direction, amount, currency, "
                "description, reference, stellar_tx_hash, reversal_of_journal_id, created_at "
                "FROM ledger_entries ORDER BY id ASC"
            ).fetchall()
    out = io.StringIO()
    fields = [
        "id",
        "journal_id",
        "project_id",
        "account_code",
        "direction",
        "amount",
        "currency",
        "description",
        "reference",
        "stellar_tx_hash",
        "reversal_of_journal_id",
        "created_at",
    ]
    w = csv.DictWriter(out, fieldnames=fields)
    w.writeheader()
    for r in rows:
        w.writerow(dict(r))
    return out.getvalue()


# ── Conditional Agricultural Finance: Warehouse Receipts & Insurance Claims ──

def list_warehouse_receipts() -> list[dict[str, Any]]:
    with connect() as c:
        rows = c.execute("SELECT * FROM warehouse_receipts ORDER BY id DESC").fetchall()
    return [{**dict(r), "insured": bool(r["insured"]), "tokenisation_enabled": bool(r["tokenisation_enabled"])} for r in rows]


def create_warehouse_receipt(data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    with connect() as c:
        lot = c.execute("SELECT * FROM agricultural_lots WHERE id=?", (data["lot_id"],)).fetchone()
    if not lot:
        raise HTTPException(404, "Agricultural lot not found.")

    legal_ok = bool(data.get("legal_enforceability_verified") and data.get("custodian_licence"))
    legal_status = "custody_and_title_verified" if legal_ok else "custody_verification_required"
    digest = deterministic_manifest(data)["digest"]
    ts = now_iso()
    with transaction() as c:
        cur = c.execute(
            """INSERT INTO warehouse_receipts(
                org_id, lot_id, receipt_number, custodian_name, custodian_licence,
                stored_quantity, unit, quality_grade, lien_holder, insured,
                legal_enforceability_status, tokenisation_enabled, commitment_digest, created_at
            ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                actor.get("org_id"),
                data["lot_id"],
                data["receipt_number"],
                data["custodian_name"],
                data.get("custodian_licence", ""),
                float(data["stored_quantity"]),
                data.get("unit", "kg"),
                data.get("quality_grade", "A"),
                data.get("lien_holder", ""),
                1 if data.get("insured") else 0,
                legal_status,
                1 if legal_ok else 0,
                digest,
                ts,
            ),
        )
        rid = cur.lastrowid
        write_audit_and_outbox(
            c, actor["id"], "created", "warehouse_receipt", rid, {"receipt_number": data["receipt_number"], "legal_status": legal_status}, ts=ts
        )
    with connect() as c:
        row = dict(c.execute("SELECT * FROM warehouse_receipts WHERE id=?", (rid,)).fetchone())
    row["insured"] = bool(row["insured"])
    row["tokenisation_enabled"] = bool(row["tokenisation_enabled"])
    return row


def list_insurance_claims() -> list[dict[str, Any]]:
    with connect() as c:
        rows = c.execute("SELECT * FROM insurance_claims ORDER BY id DESC").fetchall()
    return [parse_json_fields(dict(r)) for r in rows]


def create_insurance_claim(data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    ts = now_iso()
    with transaction() as c:
        cur = c.execute(
            """INSERT INTO insurance_claims(
                org_id, project_id, policy_reference, insurer_name, event_description,
                claimed_loss_amount, currency, evidence_ids_json, assessor_status,
                approved_payout_amount, created_at, updated_at
            ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, 'pending_insurer_review', 0, ?, ?)""",
            (
                actor.get("org_id"),
                data.get("project_id"),
                data["policy_reference"],
                data["insurer_name"],
                data["event_description"],
                float(data["claimed_loss_amount"]),
                data.get("currency", "USD"),
                json.dumps(data.get("evidence_ids", [])),
                ts,
                ts,
            ),
        )
        cid = cur.lastrowid
        write_audit_and_outbox(
            c, actor["id"], "created", "insurance_claim", cid, {"policy_reference": data["policy_reference"], "insurer": data["insurer_name"]}, ts=ts
        )
    with connect() as c:
        return parse_json_fields(dict(c.execute("SELECT * FROM insurance_claims WHERE id=?", (cid,)).fetchone()))


def decide_insurance_claim(claim_id: int, data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    if actor["role"] not in ("reviewer", "admin", "funder"):
        raise HTTPException(403, "Insurer assessor or admin role required.")
    ts = now_iso()
    with transaction() as c:
        row = c.execute("SELECT * FROM insurance_claims WHERE id=?", (claim_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Insurance claim not found.")
        c.execute(
            "UPDATE insurance_claims SET assessor_status=?, approved_payout_amount=?, updated_at=? WHERE id=?",
            (data["assessor_status"], float(data.get("approved_payout_amount", 0)), ts, claim_id),
        )
        write_audit_and_outbox(
            c, actor["id"], "assessed", "insurance_claim", claim_id, data, ts=ts
        )
    with connect() as c:
        return parse_json_fields(dict(c.execute("SELECT * FROM insurance_claims WHERE id=?", (claim_id,)).fetchone()))
