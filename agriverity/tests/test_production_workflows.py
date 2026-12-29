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


def test_insurer_org_team_management_milestone_dispute_resolution_and_ledger_csv(client):
    # 1. Insurer organisation registration succeeds
    org = client.post(
        "/api/organisations",
        json={"name": "East Africa Crop Insurer Test", "org_type": "insurer", "country": "Kenya"},
    )
    assert org.status_code == 200
    oid = org.json()["id"]

    # 2. Register user, verify org name in directory, and admin role/status update
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "team-member-test@agriverity.org",
            "full_name": "Team Member Test",
            "password": "StrongPassword2026!",
            "role": "field_officer",
            "org_id": oid,
        },
    )
    assert reg.status_code == 200
    uid = reg.json()["user"]["id"]

    users = client.get("/api/users").json()
    matched = next(u for u in users if u["id"] == uid)
    assert matched["organisation_name"] == "East Africa Crop Insurer Test"

    # Non-admin cannot update user role
    forbid_u = client.patch(
        f"/api/users/{uid}",
        headers={"X-Role": "analyst"},
        json={"role": "reviewer"},
    )
    assert forbid_u.status_code == 403

    upd = client.patch(
        f"/api/users/{uid}",
        headers={"X-Role": "admin"},
        json={"role": "reviewer", "active": False},
    )
    assert upd.status_code == 200
    assert upd.json()["role"] == "reviewer"
    assert upd.json()["active"] is False

    # 3. Milestone dispute freeze + admin resolve-dispute unfreezes cleanly
    proj = client.post(
        "/api/projects",
        json={"name": "Dispute Unfreeze Project", "objective": "Verify milestone freeze resolution", "budget": 4000},
    ).json()
    ms = client.post(
        f"/api/projects/{proj['id']}/milestones",
        json={"title": "Deliverable 1", "amount": 1000, "approval_threshold": 1},
    ).json()
    mid = ms["id"]
    client.post(f"/api/milestones/{mid}/approve", json={"approver": "funder-a"})
    disp = client.post(f"/api/milestones/{mid}/dispute", json={"reason": "Weighing receipt check"})
    assert disp.status_code == 200 and disp.json()["status"] == "disputed"

    forbid_res = client.post(
        f"/api/milestones/{mid}/resolve-dispute",
        headers={"X-Role": "project_manager"},
        json={"clear_dispute": True, "resolution_notes": "Trying without admin role"},
    )
    assert forbid_res.status_code == 403

    unfrozen = client.post(
        f"/api/milestones/{mid}/resolve-dispute",
        headers={"X-Role": "admin"},
        json={"clear_dispute": True, "resolution_notes": "Receipt verified and cleared"},
    )
    assert unfrozen.status_code == 200
    assert unfrozen.json()["status"] == "approved"

    # 4. Cancelled funding agreement blocks batch payout + double-entry ledger CSV exports cleanly
    agr = client.post(
        "/api/funding-agreements",
        json={"project_id": proj["id"], "title": "Cancel Guard Pool", "asset_code": "USDC", "total_budget": 3000},
    ).json()
    client.post(f"/api/funding-agreements/{agr['id']}/fund", json={"contributor_name": "Donor X", "amount": 3000})
    client.post(
        f"/api/funding-agreements/{agr['id']}/cancel",
        headers={"X-Role": "funder"},
        json={"reason": "Testing cancelled batch payout guard"},
    )
    blocked_bp = client.post(
        "/api/funding/batch-payout",
        json={"agreement_id": agr["id"], "items": [{"recipient_name": "Farmer Z", "amount": 500}]},
    )
    assert blocked_bp.status_code == 409

    csv_ledger = client.get(f"/api/exports/ledger.csv?project_id={proj['id']}")
    assert csv_ledger.status_code == 200
    assert "account_code" in csv_ledger.text
    assert "escrow_vault" in csv_ledger.text


def test_observation_review_and_offline_loss_conflict_accepted_incoming(client):
    # 1. Sensor anomaly review clears anomaly flag
    obs = client.post(
        "/api/observations",
        json={"subject": "Silo C", "property": "moisture_content", "value": 150.0, "unit": "%"},
    )
    assert obs.status_code == 200
    assert obs.json()["quality_status"] == "flagged_anomaly"
    oid = obs.json()["id"]

    rev = client.patch(
        f"/api/observations/{oid}/review",
        headers={"X-Role": "reviewer"},
        json={"quality_status": "valid", "notes": "Recalibrated and verified"},
    )
    assert rev.status_code == 200
    assert rev.json()["quality_status"] == "valid"

    # 2. Offline loss_assessment conflict -> accepted_incoming updates loss_pct properly
    cuuid = "loss-conflict-test-901"
    op1 = {
        "client_uuid": cuuid,
        "entity_type": "loss_assessment",
        "payload": {"commodity": "Maize", "stage": "storage", "initial_quantity": 1000, "remaining_quantity": 900, "unit": "kg"},
    }
    op2 = {
        "client_uuid": cuuid,
        "entity_type": "loss_assessment",
        "payload": {"commodity": "Maize", "stage": "storage", "initial_quantity": 1000, "remaining_quantity": 800, "unit": "kg"},
    }
    r1 = client.post("/api/sync/batch", json={"device_id": "d1", "operations": [op1]})
    rec_id = r1.json()["applied"][0]["record_id"]
    r2 = client.post("/api/sync/batch", json={"device_id": "d2", "operations": [op2]})
    assert r2.json()["conflict_count"] == 1
    cf_id = r2.json()["conflicts"][0]["conflict_id"]

    res = client.post(
        f"/api/sync/conflicts/{cf_id}/resolve",
        json={"resolution": "accepted_incoming", "notes": "Calibrated scale confirmed 800 kg remaining"},
    )
    assert res.status_code == 200
    losses = client.get("/api/loss-assessments").json()
    updated = next(x for x in losses if x["id"] == rec_id)
    assert updated["remaining_quantity"] == 800.0
    assert updated["physical_loss_pct"] == 20.0

    # 3. Public portal overview includes public_projects with zero PII & clean homepage HTML
    pub = client.get("/api/public/overview")
    assert pub.status_code == 200
    assert "public_projects" in pub.json()
    home = client.get("/")
    assert home.status_code == 200
    assert "/static/media/icon.svg" in home.text


def test_public_overview_is_100_percent_live_db_driven_on_empty_and_populated_db(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from app.db import init_db
    from app.main import app

    fresh_db = tmp_path / "fresh_empty.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{fresh_db}")
    monkeypatch.setenv("AUTH_ENABLED", "false")
    init_db()
    fresh_client = TestClient(app)

    # 1. On a completely fresh empty DB, public overview succeeds with zero static mock rows
    empty_pub = fresh_client.get("/api/public/overview")
    assert empty_pub.status_code == 200
    ep = empty_pub.json()
    assert ep["estimator_models"] == []
    assert ep["featured_outcome"] is None
    assert ep["public_projects"] == []
    assert ep["ledger_balanced"] is True

    # 2. Adding a live commodity + matching intervention + evidence dynamically populates estimator_models
    ev = fresh_client.post(
        "/api/evidence",
        json={
            "title": "Cassava Solar Chip Drying Study",
            "source_org": "IITA",
            "commodity": "Cassava",
            "stage": "drying",
            "evidence_class": "direct_measurement",
            "licence": "CC BY 4.0",
        },
    )
    assert ev.status_code == 200
    ev_id = ev.json()["id"]

    cm = fresh_client.post(
        "/api/commodities",
        json={
            "name": "Cassava",
            "category": "tuber",
            "perishability_class": "very_high",
            "reference_price_usd_per_kg": 0.55,
        },
    )
    assert cm.status_code == 200

    iv = fresh_client.post(
        "/api/interventions",
        json={
            "name": "Solar Cassava Chip Dryer",
            "category": "drying",
            "suitable_commodities": ["Cassava"],
            "suitable_stages": ["drying"],
            "estimated_cost": 1800,
            "expected_loss_reduction_min_pct": 40.0,
            "expected_loss_reduction_max_pct": 60.0,
            "evidence_ids": [ev_id],
            "evidence_strength": "moderate",
        },
    )
    assert iv.status_code == 200

    pop_pub = fresh_client.get("/api/public/overview")
    assert pop_pub.status_code == 200
    models = pop_pub.json()["estimator_models"]
    assert len(models) == 1
    assert models[0]["commodity"] == "Cassava"
    assert models[0]["price_per_kg"] == 0.55
    assert "IITA" in models[0]["source_note"]

    # 3. Dynamically verify EVERY parameterless GET route on the FastAPI app returns HTTP 200
    checked = 0
    for route in app.routes:
        methods = getattr(route, "methods", None) or set()
        path = getattr(route, "path", "")
        if "GET" not in methods or "{" in path:
            continue
        if path in {"/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc", "/api/stellar/live-overview"}:
            continue
        r = fresh_client.get(path)
        assert r.status_code == 200, f"Endpoint {path} failed: {r.status_code} {r.text}"
        checked += 1
    assert checked >= 38
