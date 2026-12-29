"""Financial accounting, Soroban escrow invariants, graduated RBF, cooperative pools & reversals tests."""
from __future__ import annotations


def test_escrow_coop_pool_graduated_rbf_dispute_and_reversals(client):
    # 1. Create project & evidence
    ev = client.post(
        "/api/evidence",
        json={"title": "RBF Audit Evidence", "evidence_class": "direct_measurement"},
    ).json()
    proj = client.post(
        "/api/projects",
        json={"name": "RBF Finance Project", "objective": "Test escrow invariants", "budget": 10000, "currency": "USDC"},
    ).json()
    pid = proj["id"]

    # 2. Create Cooperative Pool + RBF Escrow (min 400 bps, full 1000 bps, 2 approvals required)
    agr = client.post(
        "/api/funding-agreements",
        json={
            "project_id": pid,
            "title": "Coop Pool RBF Escrow",
            "asset_code": "USDC",
            "total_budget": 10000,
            "approval_threshold": 2,
            "rbf_enabled": True,
            "rbf_min_reduction_bps": 400,
            "rbf_full_reduction_bps": 1000,
            "is_cooperative_pool": True,
        },
    ).json()
    aid = agr["id"]

    # Two cooperative contributors fund the pool (75% / 25%)
    f1 = client.post(f"/api/funding-agreements/{aid}/fund", json={"contributor_name": "Donor A", "amount": 7500})
    f2 = client.post(f"/api/funding-agreements/{aid}/fund", json={"contributor_name": "Coop B", "amount": 2500})
    assert f1.status_code == 200 and f2.status_code == 200
    assert f2.json()["funded_amount"] == 10000.0
    assert len(f2.json()["contributions"]) == 2

    # 3. Create verification case (600 bps verified reduction: 1800 -> 1200 => 60% graduated RBF!)
    vc = client.post(
        "/api/verifications",
        json={
            "project_id": pid,
            "subject_type": "evaluation",
            "subject_id": 1,
            "requested_by": "coop-implementer",
            "evidence_ids": [ev["id"]],
            "baseline_loss_bps": 1800,
            "achieved_loss_bps": 1200,
        },
    ).json()

    # Create RBF milestone for 5000 USDC
    ms = client.post(
        f"/api/projects/{pid}/milestones",
        json={
            "title": "Verified Outcome RBF Payout",
            "amount": 5000,
            "currency": "USDC",
            "recipient_name": "Coop B",
            "approval_threshold": 2,
            "is_rbf": True,
            "verification_case_id": vc["id"],
        },
    ).json()
    mid = ms["id"]

    # Approve milestone by 2 signers, but verification is STILL pending -> release MUST fail!
    client.post(f"/api/milestones/{mid}/approve", json={"approver": "signer-1"})
    # Duplicate vote by same signer rejected
    dup = client.post(f"/api/milestones/{mid}/approve", json={"approver": "signer-1"})
    assert dup.status_code == 409
    client.post(f"/api/milestones/{mid}/approve", json={"approver": "signer-2"})

    blocked = client.post(f"/api/milestones/{mid}/release?agreement_id={aid}")
    assert blocked.status_code == 409

    # Independent verifier approves verification case
    dec = client.post(
        f"/api/verifications/{vc['id']}/decision",
        headers={"X-Role": "reviewer"},
        json={"decision": "approved", "reviewer": "auditor-independent", "rationale": "Verified 600 bps loss reduction."},
    )
    assert dec.status_code == 200

    # Open a dispute -> automatically freezes milestone & blocks release!
    client.post(f"/api/verifications/{vc['id']}/dispute", json={"challenger": "watcher", "reason": "Audit check"})
    frozen = client.post(f"/api/milestones/{mid}/release?agreement_id={aid}")
    assert frozen.status_code == 409

    # Resolve dispute in favour of approval -> graduated 60% payout = 3000 USDC released!
    client.post(
        f"/api/verifications/{vc['id']}/resolve",
        headers={"X-Role": "admin"},
        json={"final_decision": "approved", "resolver": "governance-admin", "resolution_notes": "Audit confirmed."},
    )
    rel = client.post(f"/api/milestones/{mid}/release?agreement_id={aid}")
    assert rel.status_code == 200
    assert rel.json()["payout_amount"] == 3000.0

    # Double release MUST fail!
    double = client.post(f"/api/milestones/{mid}/release?agreement_id={aid}")
    assert double.status_code == 409

    # Batch payout to multiple farmers within remaining 7000 balance
    bp = client.post(
        "/api/funding/batch-payout",
        json={
            "agreement_id": aid,
            "items": [
                {"recipient_name": "Farmer 1", "recipient_role": "farmer", "amount": 400},
                {"recipient_name": "Farmer 2", "recipient_role": "farmer", "amount": 600},
            ],
        },
    )
    assert bp.status_code == 200
    assert bp.json()["total_disbursed"] == 1000.0

    # Immutable reversal preserves original tx and posts reversing journal
    tx_id = rel.json()["transaction_id"]
    rev = client.post(
        f"/api/funding/{tx_id}/reverse",
        headers={"X-Role": "admin"},
        json={"reason": "Accounting adjustment test"},
    )
    assert rev.status_code == 200
    assert rev.json()["original_tx_id"] == tx_id

    # Double-entry trial balance MUST remain strictly balanced!
    tb = client.get(f"/api/ledger/trial-balance?project_id={pid}")
    assert tb.status_code == 200
    assert tb.json()["balanced"] is True


def test_warehouse_receipt_custody_gate_and_insurance_claims(client):
    lot = client.post(
        "/api/lots",
        json={"code": "LOT-WR-TEST-1", "commodity": "Maize", "quantity": 2000, "unit": "kg"},
    ).json()
    wr = client.post(
        "/api/warehouse-receipts",
        json={
            "lot_id": lot["id"],
            "receipt_number": "WR-2026-TEST-1",
            "custodian_name": "Unverified Shed",
            "stored_quantity": 2000,
            "legal_enforceability_verified": False,
        },
    )
    assert wr.status_code == 200
    assert wr.json()["tokenisation_enabled"] is False
    assert wr.json()["legal_enforceability_status"] == "custody_verification_required"

    cl = client.post(
        "/api/insurance-claims",
        json={
            "policy_reference": "POL-001",
            "insurer_name": "AgriInsure Demo",
            "event_description": "Flooding damaged storage shed floor",
            "claimed_loss_amount": 1500,
        },
    )
    assert cl.status_code == 200
    assert cl.json()["assessor_status"] == "pending_insurer_review"
