"""Identity, Organisations, Authentication & RBAC domain."""
from __future__ import annotations

import sqlite3
from typing import Any, Optional
from fastapi import HTTPException

from ..db import connect, transaction
from ..security import create_access_token, hash_password, revoke_token, verify_password, ROLES
from .common import now_iso, write_audit_and_outbox


def list_organisations() -> list[dict[str, Any]]:
    with connect() as c:
        rows = c.execute("SELECT * FROM organisations ORDER BY id ASC").fetchall()
    return [dict(r) for r in rows]


def create_organisation(data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    ts = now_iso()
    try:
        with transaction() as c:
            cur = c.execute(
                """INSERT INTO organisations(
                    name, org_type, country, region, stellar_treasury_address, accreditation_ref,
                    active, created_at, updated_at
                ) VALUES(?, ?, ?, ?, ?, ?, 1, ?, ?)""",
                (
                    data["name"].strip(),
                    data["org_type"],
                    data.get("country", ""),
                    data.get("region", ""),
                    data.get("stellar_treasury_address", ""),
                    data.get("accreditation_ref", ""),
                    ts,
                    ts,
                ),
            )
            oid = cur.lastrowid
            write_audit_and_outbox(
                c,
                actor["id"],
                "created",
                "organisation",
                oid,
                {"name": data["name"], "org_type": data["org_type"]},
                actor_role=actor.get("role", ""),
                org_id=oid,
                outbox_event="organisation.created",
                ts=ts,
            )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, f"Organisation '{data['name']}' already exists.") from exc
    return get_organisation(oid)


def get_organisation(org_id: int) -> Optional[dict[str, Any]]:
    with connect() as c:
        row = c.execute("SELECT * FROM organisations WHERE id=?", (org_id,)).fetchone()
    return dict(row) if row else None


def register_user(data: dict[str, Any], actor: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    ts = now_iso()
    email = data["email"].strip().lower()
    pw_hash = hash_password(data["password"])
    try:
        with transaction() as c:
            cur = c.execute(
                """INSERT INTO users(
                    email, full_name, password_hash, role, org_id, stellar_address,
                    active, created_at, updated_at
                ) VALUES(?, ?, ?, ?, ?, ?, 1, ?, ?)""",
                (
                    email,
                    data["full_name"].strip(),
                    pw_hash,
                    data["role"],
                    data.get("org_id"),
                    data.get("stellar_address", ""),
                    ts,
                    ts,
                ),
            )
            uid = cur.lastrowid
            write_audit_and_outbox(
                c,
                actor["id"] if actor else email,
                "registered",
                "user",
                uid,
                {"email": email, "role": data["role"], "org_id": data.get("org_id")},
                actor_role=actor.get("role", "") if actor else data["role"],
                org_id=data.get("org_id"),
                ts=ts,
            )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, f"User with email '{email}' already exists.") from exc

    user = get_user_public(uid)
    token_bundle = create_access_token(user)
    return {"user": user, **token_bundle}


def authenticate_user(email: str, password: str) -> dict[str, Any]:
    with connect() as c:
        row = c.execute(
            "SELECT * FROM users WHERE email=? AND active=1", (email.strip().lower(),)
        ).fetchone()
    if not row or not verify_password(password, row["password_hash"]):
        raise HTTPException(401, "Invalid email or password.")
    user = {k: row[k] for k in row.keys() if k != "password_hash"}
    token_bundle = create_access_token(user)
    with transaction() as c:
        write_audit_and_outbox(
            c,
            user["email"],
            "login",
            "user",
            user["id"],
            {"role": user["role"], "org_id": user["org_id"]},
            actor_role=user["role"],
            org_id=user["org_id"],
        )
    return {"user": user, **token_bundle}


def logout_user(actor: dict[str, Any]) -> dict[str, Any]:
    jti = actor.get("jti")
    if jti:
        revoke_token(jti)
    return {"status": "logged_out", "revoked_jti": bool(jti)}


def get_user_public(user_id: int) -> Optional[dict[str, Any]]:
    with connect() as c:
        row = c.execute(
            "SELECT id, email, full_name, role, org_id, stellar_address, active, created_at, updated_at "
            "FROM users WHERE id=?",
            (user_id,),
        ).fetchone()
    return dict(row) if row else None


def list_users(org_id: Optional[int] = None) -> list[dict[str, Any]]:
    with connect() as c:
        if org_id is not None:
            rows = c.execute(
                """SELECT u.id, u.email, u.full_name, u.role, u.org_id, u.stellar_address,
                          u.active, u.created_at, COALESCE(o.name, 'Independent') AS organisation_name
                   FROM users u LEFT JOIN organisations o ON u.org_id = o.id
                   WHERE u.org_id=? ORDER BY u.id ASC""",
                (org_id,),
            ).fetchall()
        else:
            rows = c.execute(
                """SELECT u.id, u.email, u.full_name, u.role, u.org_id, u.stellar_address,
                          u.active, u.created_at, COALESCE(o.name, 'Independent') AS organisation_name
                   FROM users u LEFT JOIN organisations o ON u.org_id = o.id
                   ORDER BY u.id ASC"""
            ).fetchall()
    return [{**dict(r), "active": bool(r["active"])} for r in rows]


def update_user(user_id: int, data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    if actor["role"] != "admin":
        raise HTTPException(403, "Platform administrator role required to update user accounts.")
    existing = get_user_public(user_id)
    if not existing:
        raise HTTPException(404, "User not found.")
    full_name = data["full_name"].strip() if data.get("full_name") is not None else existing["full_name"]
    role = data["role"] if data.get("role") is not None else existing["role"]
    org_id = data["org_id"] if "org_id" in data and data["org_id"] is not None else existing["org_id"]
    active = int(bool(data["active"])) if data.get("active") is not None else int(existing["active"])
    stellar_address = (
        data["stellar_address"].strip()
        if data.get("stellar_address") is not None
        else existing["stellar_address"]
    )
    ts = now_iso()
    with transaction() as c:
        c.execute(
            "UPDATE users SET full_name=?, role=?, org_id=?, active=?, stellar_address=?, updated_at=? WHERE id=?",
            (full_name, role, org_id, active, stellar_address, ts, user_id),
        )
        write_audit_and_outbox(
            c,
            actor["id"],
            "updated",
            "user",
            user_id,
            {"role": role, "org_id": org_id, "active": bool(active)},
            actor_role=actor.get("role", ""),
            org_id=org_id,
            ts=ts,
        )
    updated = get_user_public(user_id)
    updated["active"] = bool(updated["active"])
    return updated


def role_permission_matrix() -> dict[str, Any]:
    return {
        "roles": list(ROLES),
        "matrix": {
            "viewer": ["read_public", "read_org_records", "verify_public_commitments"],
            "field_officer": ["create_loss_assessment", "create_lot_events", "create_observations", "offline_sync"],
            "analyst": ["manage_evidence", "loss_diagnosis", "run_recommendations", "create_evaluations", "ai_assistant"],
            "project_manager": ["manage_projects", "manage_milestones", "manage_lots", "submit_verification"],
            "funder": ["create_funding_agreements", "fund_escrow", "approve_milestones", "batch_payouts", "cancel_agreement"],
            "reviewer": ["review_verification", "record_attestation", "open_dispute"],
            "admin": ["all_permissions", "resolve_disputes", "manage_organisations", "manage_users", "emergency_pause"],
        },
    }
