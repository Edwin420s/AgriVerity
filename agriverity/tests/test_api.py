"""End-to-end API tests across Evidence, Losses, Interventions, Projects, Lots, Observations & Reports."""
from __future__ import annotations


def test_health_and_dashboard(client):
    h = client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"
    d = client.get("/api/dashboard")
    assert d.status_code == 200
    assert d.json()["ledger_balanced"] is True


def test_evidence_claims_attachments_and_commitment(client):
    r = client.post(
        "/api/evidence",
        json={
            "title": "Hermetic grain trial Kenya",
            "source_org": "Test Agri Lab",
            "commodity": "Maize",
            "stage": "storage",
            "country": "Kenya",
            "evidence_class": "direct_measurement",
            "licence": "CC BY 4.0",
            "findings_summary": "Reduced weevil weight loss sharply.",
            "counter_evidence": "Fails if grain exceeds 14% moisture.",
        },
    )
    assert r.status_code == 200
    eid = r.json()["id"]

    cl = client.post(
        f"/api/evidence/{eid}/claims",
        json={"claim_text": "Storage loss dropped by 62%", "metric_name": "loss_red", "metric_value": 62, "metric_unit": "%", "direction": "reduction"},
    )
    assert cl.status_code == 200

    att = client.post(
        f"/api/evidence/{eid}/attachments",
        files={"file": ("lab_report.txt", b"Moisture=12.1%, Grade=A", "text/plain")},
    )
    assert att.status_code == 200
    aid = att.json()["id"]
    ver = client.get(f"/api/attachments/{aid}/verify")
    assert ver.status_code == 200
    assert ver.json()["valid"] is True

    cm = client.post(f"/api/evidence/{eid}/commitment")
    assert cm.status_code == 200
    digest = cm.json()["digest"]
    assert len(digest) == 64

    pub = client.get(f"/api/public/verify/{digest}")
    assert pub.status_code == 200
    assert pub.json()["found"] is True
    assert pub.json()["manifest_integrity_valid"] is True


def test_loss_diagnosis_hotspots_and_csv_roundtrip(client):
    r = client.post(
        "/api/loss-assessments",
        json={
            "commodity": "Maize",
            "stage": "storage",
            "country": "Kenya",
            "initial_quantity": 200,
            "remaining_quantity": 170,
            "unit": "kg",
            "quality_grade_before": "A",
            "quality_grade_after": "B",
            "estimated_value_loss": 25.0,
            "cause": "Weevils",
        },
    )
    assert r.status_code == 200
    assert r.json()["physical_loss_pct"] == 15.0

    hs = client.get("/api/loss-assessments/hotspots")
    assert hs.status_code == 200
    assert hs.json()["total_assessments"] >= 1

    csv_resp = client.get("/api/exports/loss-assessments.csv")
    assert csv_resp.status_code == 200
    assert "physical_loss_pct" in csv_resp.text

    imp = client.post(
        "/api/imports/loss-assessments.csv",
        files={"file": ("losses.csv", b"commodity,stage,country,initial_quantity,remaining_quantity,unit\nSorghum,drying,Kenya,500,450,kg\n", "text/csv")},
    )
    assert imp.status_code == 200
    assert imp.json()["imported_count"] == 1


def test_intervention_recommender_and_insufficient_evidence(client):
    iv = client.post(
        "/api/interventions",
        json={
            "name": "Hermetic Bags Test",
            "category": "Storage",
            "suitable_commodities": ["Maize"],
            "suitable_stages": ["storage"],
            "estimated_cost": 1000,
            "annual_opex": 200,
            "expected_loss_reduction_min_pct": 40,
            "expected_loss_reduction_max_pct": 70,
            "evidence_strength": "strong",
        },
    )
    assert iv.status_code == 200

    rec = client.post(
        "/api/interventions/recommend",
        json={"commodity": "Maize", "stage": "storage", "baseline_volume_kg": 10000, "baseline_loss_pct": 20, "price_per_kg": 0.5},
    )
    assert rec.status_code == 200
    assert rec.json()["status"] == "evidence_matched"
    assert len(rec.json()["recommendations"]) >= 1

    missing = client.post(
        "/api/interventions/recommend",
        json={"commodity": "UnchartedExoticFruitXYZ", "stage": "storage"},
    )
    assert missing.status_code == 200
    assert missing.json()["status"] == "insufficient_evidence"


def test_project_evaluation_and_impact_report(client):
    p = client.post(
        "/api/projects",
        json={
            "name": "Test Storage Project",
            "objective": "Reduce maize loss",
            "country": "Kenya",
            "commodity": "Maize",
            "budget": 10000,
            "baseline_loss_pct": 18,
            "target_loss_pct": 8,
        },
    )
    assert p.status_code == 200
    pid = p.json()["id"]
    assert len(p.json()["policy_hash"]) == 64

    ev = client.post(
        "/api/evaluations",
        json={
            "project_id": pid,
            "indicator": "Storage loss rate",
            "baseline_value": 18.0,
            "followup_value": 7.5,
            "unit": "%",
            "design": "before_after_descriptive",
            "additional_saleable_qty_kg": 5000,
            "realized_price_per_kg": 0.45,
            "intervention_capex": 1000,
            "annual_opex": 200,
        },
    )
    assert ev.status_code == 200
    assert ev.json()["net_economic_benefit"] == 1050.0

    rep = client.get(f"/api/projects/{pid}/impact-report")
    assert rep.status_code == 200
    assert rep.json()["project"]["id"] == pid
    assert rep.json()["trial_balance"]["balanced"] is True
