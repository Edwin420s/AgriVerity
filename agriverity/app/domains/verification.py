"""Independent Verification, Assurance Checklists, Disputes & Appeals domain."""
from __future__ import annotations

import json
from typing import Any, Optional
from fastapi import HTTPException

from ..db import connect, transaction
from .common import now_iso, parse_json_fields, sha256_hex, write_audit_and_outbox


def list_verifications(project_id: Optional[int] = None, limit: int = 200) -> list[dict[str, Any]]:
    with connect() as c:
        if project_id is not None:
            rows = c.execute(
                "SELECT * FROM verification_cases WHERE project_id=? ORDER BY id DESC LIMIT ?",
                (project_id, max(1, min(limit, 500))),
            ).fetchall()
        else:
            rows = c.execute(
                "SELECT * FROM verification_cases ORDER BY id DESC LIMIT ?",
                (max(1, min(limit, 500)),),
            ).fetchall()
        decs = c.execute(
            "SELECT * FROM verification_decisions ORDER BY id ASC"
        ).fetchall()
    dec_map: dict[int, list[dict[str, Any]]] = {}
    for d in decs:
        dd = dict(d)
        dec_map.setdefault(dd["case_id"], []).append(dd)

    out = []
    for r in rows:
        item = parse_json_fields(dict(r))
        item["decisions"] = dec_map.get(item["id"], [])
        out.append(item)
    return out


def get_verification(case_id: int) -> Optional[dict[str, Any]]:
    with connect() as c:
        row = c.execute("SELECT * FROM verification_cases WHERE id=?", (case_id,)).fetchone()
        if not row:
            return None
        decs = c.execute(
            "SELECT * FROM verification_decisions WHERE case_id=? ORDER BY id ASC", (case_id,)
        ).fetchall()
    item = parse_json_fields(dict(row))
    item["decisions"] = [dict(d) for d in decs]
    return item


def create_verification(data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    ts = now_iso()
    default_checklist = data.get("checklist") or [
        {"item": "Baseline measurement provenance checked", "passed": False},
        {"item": "Follow-up sampling & methodology verified", "passed": False},
        {"item": "Uploaded field files & weighing sheets verified intact", "passed": False},
        {"item": "Reviewer independence confirmed (no conflict of interest)", "passed": False},
    ]
    with transaction() as c:
        cur = c.execute(
            """INSERT INTO verification_cases(
                org_id, project_id, subject_type, subject_id, commitment_id,
                requested_by, requested_by_org, reviewer, reviewer_org, standard,
                evidence_ids_json, checklist_json, baseline_loss_bps, achieved_loss_bps,
                status, notes, created_at, updated_at
            ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?)""",
            (
                actor.get("org_id"),
                data.get("project_id"),
                data["subject_type"],
                int(data["subject_id"]),
                data.get("commitment_id"),
                data.get("requested_by") or actor["id"],
                data.get("requested_by_org", ""),
                data.get("reviewer", ""),
                data.get("reviewer_org", ""),
                data.get("standard", "AgriVerity-Assurance-V1"),
                json.dumps(data.get("evidence_ids", [])),
                json.dumps(default_checklist),
                int(data.get("baseline_loss_bps", 0)),
                int(data.get("achieved_loss_bps", 0)),
                data.get("notes", ""),
                ts,
                ts,
            ),
        )
        cid = cur.lastrowid
        write_audit_and_outbox(
            c,
            actor["id"],
            "created",
            "verification_case",
            cid,
            {"subject_type": data["subject_type"], "subject_id": data["subject_id"]},
            actor_role=actor.get("role", ""),
            org_id=actor.get("org_id"),
            outbox_event="verification.created",
            ts=ts,
        )
    return get_verification(cid)


def record_decision(case_id: int, data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    if actor["role"] not in ("reviewer", "admin"):
        raise HTTPException(403, "Reviewer or admin role required to record verification decisions.")
    case = get_verification(case_id)
    if not case:
        raise HTTPException(404, "Verification case not found.")
    if case["status"] == "disputed":
        raise HTTPException(
            409,
            "Disputed verification cases cannot silently be overwritten; use dispute resolution.",
        )

    # Enforce verifier independence: requester cannot approve their own claim
    reviewer = data["reviewer"].strip()
    reviewer_org = data.get("reviewer_org", "").strip()
    if (
        data["decision"] == "approved"
        and case["requested_by"]
        and reviewer.lower() == case["requested_by"].strip().lower()
    ):
        raise HTTPException(
            403,
            "Verifier independence violation: the requester cannot approve their own verification case.",
        )
    if (
        data["decision"] == "approved"
        and case["requested_by_org"]
        and reviewer_org
        and reviewer_org.lower() == case["requested_by_org"].strip().lower()
    ):
        raise HTTPException(
            403,
            "Verifier independence violation: reviewer organisation matches requester organisation.",
        )

    # Require supporting evidence before approval (domain invariant!)
    if data["decision"] == "approved" and not case.get("evidence_ids") and not case.get("commitment_id"):
        raise HTTPException(
            422,
            "Cannot approve verification case with missing supporting evidence or commitment reference.",
        )

    ts = now_iso()
    rationale_hash = sha256_hex(f"{case_id}:{data['decision']}:{reviewer}:{data['rationale']}:{ts}")
    with transaction() as c:
        c.execute(
            """INSERT INTO verification_decisions(
                case_id, action_type, decision, reviewer, reviewer_org, rationale, rationale_hash, decided_at
            ) VALUES(?, 'review_decision', ?, ?, ?, ?, ?, ?)""",
            (
                case_id,
                data["decision"],
                reviewer,
                reviewer_org,
                data["rationale"],
                rationale_hash,
                ts,
            ),
        )
        c.execute(
            "UPDATE verification_cases SET status=?, reviewer=?, reviewer_org=?, updated_at=? WHERE id=?",
            (data["decision"], reviewer, reviewer_org or case["reviewer_org"], ts, case_id),
        )
        write_audit_and_outbox(
            c,
            actor["id"],
            f"decision_{data['decision']}",
            "verification_case",
            case_id,
            {"reviewer": reviewer, "decision": data["decision"], "rationale_hash": rationale_hash},
            actor_role=actor.get("role", ""),
            outbox_event=f"verification.{data['decision']}",
            ts=ts,
        )
    return get_verification(case_id)


def open_dispute(case_id: int, data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    case = get_verification(case_id)
    if not case:
        raise HTTPException(404, "Verification case not found.")
    if case["status"] == "disputed":
        raise HTTPException(409, "Verification case is already disputed.")

    ts = now_iso()
    rhash = sha256_hex(f"dispute:{case_id}:{data['challenger']}:{data['reason']}:{ts}")
    with transaction() as c:
        c.execute(
            """INSERT INTO verification_decisions(
                case_id, action_type, decision, reviewer, reviewer_org, rationale, rationale_hash, decided_at
            ) VALUES(?, 'dispute_opened', 'disputed', ?, '', ?, ?, ?)""",
            (case_id, data["challenger"], data["reason"], rhash, ts),
        )
        c.execute(
            "UPDATE verification_cases SET status='disputed', updated_at=? WHERE id=?",
            (ts, case_id),
        )
        # Automatically freeze any linked un-released project milestones!
        c.execute(
            "UPDATE project_milestones SET status='disputed', updated_at=? "
            "WHERE verification_case_id=? AND status != 'released'",
            (ts, case_id),
        )
        write_audit_and_outbox(
            c,
            actor["id"],
            "dispute_opened",
            "verification_case",
            case_id,
            {"challenger": data["challenger"], "reason": data["reason"], "rationale_hash": rhash},
            actor_role=actor.get("role", ""),
            outbox_event="verification.disputed",
            ts=ts,
        )
    return get_verification(case_id)


def resolve_dispute(case_id: int, data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    if actor["role"] != "admin":
        raise HTTPException(403, "Governance admin role required to resolve disputes.")
    case = get_verification(case_id)
    if not case:
        raise HTTPException(404, "Verification case not found.")
    if case["status"] != "disputed":
        raise HTTPException(409, "Verification case is not currently disputed.")

    ts = now_iso()
    rhash = sha256_hex(
        f"resolve:{case_id}:{data['final_decision']}:{data['resolver']}:{data['resolution_notes']}:{ts}"
    )
    with transaction() as c:
        c.execute(
            """INSERT INTO verification_decisions(
                case_id, action_type, decision, reviewer, reviewer_org, rationale, rationale_hash, decided_at
            ) VALUES(?, 'dispute_resolved', ?, ?, 'Governance', ?, ?, ?)""",
            (case_id, data["final_decision"], data["resolver"], data["resolution_notes"], rhash, ts),
        )
        c.execute(
            "UPDATE verification_cases SET status=?, updated_at=? WHERE id=?",
            (data["final_decision"], ts, case_id),
        )
        if data["final_decision"] == "approved":
            c.execute(
                "UPDATE project_milestones SET status='approved', updated_at=? "
                "WHERE verification_case_id=? AND status='disputed'",
                (ts, case_id),
            )
        write_audit_and_outbox(
            c,
            actor["id"],
            "dispute_resolved",
            "verification_case",
            case_id,
            {"final_decision": data["final_decision"], "resolver": data["resolver"], "resolution_hash": rhash},
            actor_role=actor.get("role", ""),
            outbox_event="verification.dispute_resolved",
            ts=ts,
        )
    return get_verification(case_id)


def update_checklist(
    case_id: int, checklist: list[dict[str, Any]], actor: dict[str, Any]
) -> dict[str, Any]:
    if actor["role"] not in ("reviewer", "admin"):
        raise HTTPException(403, "Reviewer or admin role required to update assurance checklist.")
    case = get_verification(case_id)
    if not case:
        raise HTTPException(404, "Verification case not found.")
    ts = now_iso()
    with transaction() as c:
        c.execute(
            "UPDATE verification_cases SET checklist_json=?, updated_at=? WHERE id=?",
            (json.dumps(checklist), ts, case_id),
        )
        write_audit_and_outbox(
            c,
            actor["id"],
            "checklist_updated",
            "verification_case",
            case_id,
            {"passed_count": sum(1 for item in checklist if item.get("passed")), "total": len(checklist)},
            actor_role=actor.get("role", ""),
            ts=ts,
        )
    return get_verification(case_id)
