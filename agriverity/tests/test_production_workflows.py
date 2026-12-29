"""End-to-end tests for production operational features: bulk evidence import,
attachment download, project policy versioning, issue resolution, assurance
checklists, cooperative pool cancellation/refunds, Markdown reports, webhooks,
outbox processing, and hot online SQLite backups.
"""
from __future__ import annotations


def test_bulk_evidence_import_licence_enforcement_and_attachment_download(client):
    res = client.post(
        "/api/evidence/import-json",
        json={
            "require_licence": True,
            "records": [
                {
                    "title": "WRI FLW Standard Import Test",
                    "source_org": "WRI",
                    "commodity": "Maize",
                    "stage": "processing",
                    "licence": "CC BY 4.0",
                },
                {
                    "title": "Unlicensed Study Should Fail",
                    "source_org": "Unknown",
                    "licence": "",
                },
            ],
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["imported_count"] == 1
    assert body["error_count"] == 1
    eid = body["imported_ids"][0]

    # Re-importing exact same title skips as duplicate
    dup = client.post(
        "/api/evidence/import-json",
        json={"records": [{"title": "WRI FLW Standard Import Test", "licence": "CC BY 4.0"}]},
    )
    assert dup.json()["skipped_count"] == 1

    # Upload & download binary attachment
    up = client.post(
        f"/api/evidence/{eid}/attachments",
        files={"file": ("field_data.csv", b"bag,moisture\n1,12.2\n", "text/csv")},
    )
    aid = up.json()["id"]
    dl = client.get(f"/api/attachments/{aid}/download")
    assert dl.status_code == 200
    assert b"bag,moisture" in dl.content


def test_project_policy_version_bump_issue_resolution_and_markdown_report(client):
    p = client.post(
        "/api/projects",
        json={"name": "Policy Lifecycle Project", "objective": "Test versioning", "budget": 5000, "baseline_loss_pct": 18, "target_loss_pct": 10},
    ).json()
    pid = p["id"]
    orig_hash = p["policy_hash"]

    bumped = client.patch(
        f"/api/projects/{pid}/policy",
        json={"budget": 6500, "target_loss_pct": 8.5, "notes": "Expanded scope to 50 additional farmers"},
    )
    assert bumped.status_code == 200
    assert bumped.json()["policy_version"] == 2
    assert bumped.json()["policy_hash"] != orig_hash

    logged = client.post(
        f"/api/projects/{pid}/issues",
        json={"severity": "high", "summary": "Delayed crate delivery from supplier"},
    )
    assert logged.status_code == 200
    iss_id = logged.json()["operational_issues"][0]["id"]

    resolved = client.post(
        f"/api/projects/{pid}/issues/{iss_id}/resolve",
        json={"resolution": "Backup supplier delivered 100 ventilated crates on schedule."},
    )
    assert resolved.status_code == 200
    assert resolved.json()["operational_issues"][0]["status"] == "resolved"

    md = client.get(f"/api/projects/{pid}/impact-report?format=markdown")
    assert md.status_code == 200
    assert "# AgriVerity Executive Impact & Verification Report" in md.text


def test_verification_checklist_update_and_pool_proportional_refunds(client):
    p = client.post(
        "/api/projects",
        json={"name": "Pool Refund Test Project", "objective": "Test proportional refunds", "budget": 10000},
    ).json()
    pid = p["id"]

    # Interactive assurance checklist
    vc = client.post(
        "/api/verifications",
        json={"project_id": pid, "subject_type": "project", "subject_id": pid, "requested_by": "coop"},
    ).json()
    chk = client.put(
        f"/api/verifications/{vc['id']}/checklist",
        headers={"X-Role": "reviewer"},
        json={"checklist": [{"item": "Weighing scale calibration checked", "passed": True}]},
    )
    assert chk.status_code == 200
    assert chk.json()["checklist"][0]["passed"] is True

    # Cooperative pool funding (80% / 20%), partial disbursement (2000), cancel -> proportional refunds of remaining 8000!
    agr = client.post(
        "/api/funding-agreements",
        json={"project_id": pid, "title": "Coop Refund Pool", "asset_code": "USDC", "total_budget": 10000, "is_cooperative_pool": True},
    ).json()
    aid = agr["id"]
    client.post(f"/api/funding-agreements/{aid}/fund", json={"contributor_name": "Donor 80%", "amount": 8000})
    f2 = client.post(f"/api/funding-agreements/{aid}/fund", json={"contributor_name": "Coop 20%", "amount": 2000}).json()
    c1_id = f2["contributions"][0]["id"]
    c2_id = f2["contributions"][1]["id"]

    client.post(
        "/api/funding/batch-payout",
        json={"agreement_id": aid, "items": [{"recipient_name": "Supplier", "amount": 2000}]},
    )

    # Cancel agreement
    canc = client.post(
        f"/api/funding-agreements/{aid}/cancel",
        headers={"X-Role": "funder"},
        json={"reason": "Early completion with savings"},
    )
    assert canc.status_code == 200
    assert canc.json()["status"] == "cancelled"

    # Proportional refunds: 80% of 8000 = 6400, 20% of 8000 = 1600
    r1 = client.post(f"/api/funding-agreements/{aid}/contributions/{c1_id}/refund")
    r2 = client.post(f"/api/funding-agreements/{aid}/contributions/{c2_id}/refund")
    assert r1.status_code == 200 and r1.json()["refund_amount"] == 6400.0
    assert r2.status_code == 200 and r2.json()["refund_amount"] == 1600.0

    # Double refund blocked!
    dup_ref = client.post(f"/api/funding-agreements/{aid}/contributions/{c1_id}/refund")
    assert dup_ref.status_code == 409

    # Trial balance still balanced!
    tb = client.get(f"/api/ledger/trial-balance?project_id={pid}")
    assert tb.json()["balanced"] is True


def test_webhooks_outbox_processing_and_hot_database_backup(client):
    wh = client.post(
        "/api/webhooks",
        json={"name": "Coop ERP Hook", "target_url": "https://example.org/hook", "event_types": ["*"]},
    )
    assert wh.status_code == 200
    wid = wh.json()["id"]
    assert len(wh.json()["signing_secret"]) == 48

    proc = client.post("/api/outbox/process")
    assert proc.status_code == 200
    assert proc.json()["processed_events"] >= 1
    assert proc.json()["matched_webhook_deliveries"] >= 1

    bkp = client.post("/api/admin/backups", headers={"X-Role": "admin"})
    assert bkp.status_code == 200
    assert bkp.json()["integrity_check"] == "ok"
    assert len(bkp.json()["sha256_digest"]) == 64

    dl = client.delete(f"/api/webhooks/{wid}")
    assert dl.status_code == 200


