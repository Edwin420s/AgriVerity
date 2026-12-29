"""Security, JWT Auth, RBAC, Verifier Independence, Idempotency & OWASP Header tests."""
from __future__ import annotations

import os


def test_jwt_register_login_me_and_logout_revocation(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "security-tester@agriverity.org",
            "full_name": "Security Tester",
            "password": "StrongPassword2026!",
            "role": "reviewer",
        },
    )
    assert reg.status_code == 200
    token = reg.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["authenticated"] is True
    assert me.json()["role"] == "reviewer"
    assert "organisation_name" in me.json()
    assert isinstance(me.json()["permissions"], list) and len(me.json()["permissions"]) > 0

    # Logout revokes JTI
    lo = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert lo.status_code == 200
    after = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert after.status_code == 401

    # Re-login succeeds
    li = client.post(
        "/api/auth/login",
        json={"email": "security-tester@agriverity.org", "password": "StrongPassword2026!"},
    )
    assert li.status_code == 200
    assert "access_token" in li.json()


def test_auth_enabled_blocks_unauthenticated_requests(client):
    os.environ["AUTH_ENABLED"] = "true"
    try:
        assert client.get("/api/projects").status_code == 401
        assert client.get("/api/dashboard").status_code == 401
        assert client.get("/api/funding-agreements").status_code == 401
        assert client.get("/api/exports/loss-assessments.csv").status_code == 401

        # Public transparency portal endpoints remain open with strictly zero PII
        pub = client.get("/api/public/overview")
        assert pub.status_code == 200
        body = pub.json()
        assert "counts" in body and "stellar" in body and "public_evidence" in body
        assert "users" not in body and "recent_activity" not in body

        orgs = client.get("/api/public/organisations")
        assert orgs.status_code == 200
        assert isinstance(orgs.json(), list)
    finally:
        os.environ["AUTH_ENABLED"] = "false"


def test_verifier_independence_and_missing_evidence_guards(client):
    # Create verification case WITHOUT supporting evidence
    v_empty = client.post(
        "/api/verifications",
        json={
            "subject_type": "evaluation",
            "subject_id": 1,
            "requested_by": "alice-implementer",
            "requested_by_org": "Coop Alpha",
            "evidence_ids": [],
        },
    ).json()

    # Non-reviewer role cannot decide
    forbid = client.post(
        f"/api/verifications/{v_empty['id']}/decision",
        headers={"X-Role": "analyst"},
        json={"decision": "approved", "reviewer": "bob-verifier", "rationale": "Trying as analyst"},
    )
    assert forbid.status_code == 403

    # Self-verification blocked
    self_ver = client.post(
        f"/api/verifications/{v_empty['id']}/decision",
        headers={"X-Role": "reviewer"},
        json={"decision": "approved", "reviewer": "alice-implementer", "rationale": "Self approving"},
    )
    assert self_ver.status_code == 403

    # Same-organisation reviewer blocked
    same_org = client.post(
        f"/api/verifications/{v_empty['id']}/decision",
        headers={"X-Role": "reviewer"},
        json={"decision": "approved", "reviewer": "charlie", "reviewer_org": "Coop Alpha", "rationale": "Same org"},
    )
    assert same_org.status_code == 403

    # Missing evidence blocks approval
    no_ev = client.post(
        f"/api/verifications/{v_empty['id']}/decision",
        headers={"X-Role": "reviewer"},
        json={"decision": "approved", "reviewer": "independent-bob", "reviewer_org": "External Audit", "rationale": "No evidence"},
    )
    assert no_ev.status_code == 422


def test_idempotency_key_prevents_duplicate_writes(client):
    key = "idem-test-loss-001"
    body = {"commodity": "Beans", "stage": "storage", "initial_quantity": 100, "remaining_quantity": 90}
    r1 = client.post("/api/loss-assessments", headers={"Idempotency-Key": key}, json=body)
    r2 = client.post("/api/loss-assessments", headers={"Idempotency-Key": key}, json=body)
    assert r1.status_code == 200 and r2.status_code == 200
    assert r1.json()["id"] == r2.json()["id"]


def test_owasp_security_headers_present(client):
    r = client.get("/health")
    assert r.headers.get("X-Content-Type-Options") == "nosniff"
    assert r.headers.get("X-Frame-Options") == "DENY"
    assert "Content-Security-Policy" in r.headers
