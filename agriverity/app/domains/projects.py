"""Project & Implementation Management domain (Projects, Policies, Milestones, Issues)."""
from __future__ import annotations

import json
from typing import Any, Optional
from fastapi import HTTPException

from ..db import connect, transaction
from .common import deterministic_manifest, now_iso, parse_json_fields, write_audit_and_outbox


def list_projects(country: str = "", commodity: str = "", limit: int = 200) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    if country:
        clauses.append("lower(country) LIKE ?")
        params.append(f"%{country.lower()}%")
    if commodity:
        clauses.append("lower(commodity) LIKE ?")
        params.append(f"%{commodity.lower()}%")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(max(1, min(limit, 500)))
    with connect() as c:
        rows = c.execute(f"SELECT * FROM projects {where} ORDER BY id DESC LIMIT ?", params).fetchall()
        ms_rows = c.execute("SELECT * FROM project_milestones ORDER BY sequence_no ASC, id ASC").fetchall()
    ms_by_proj: dict[int, list[dict[str, Any]]] = {}
    for m in ms_rows:
        md = parse_json_fields(dict(m))
        md["is_rbf"] = bool(md["is_rbf"])
        ms_by_proj.setdefault(md["project_id"], []).append(md)

    out = []
    for r in rows:
        p = parse_json_fields(dict(r))
        p["milestones"] = ms_by_proj.get(p["id"], [])
        out.append(p)
    return out


def get_project(project_id: int) -> Optional[dict[str, Any]]:
    with connect() as c:
        row = c.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
        if not row:
            return None
        ms_rows = c.execute(
            "SELECT * FROM project_milestones WHERE project_id=? ORDER BY sequence_no ASC, id ASC",
            (project_id,),
        ).fetchall()
        agreements = c.execute(
            "SELECT * FROM funding_agreements WHERE project_id=? ORDER BY id DESC", (project_id,)
        ).fetchall()
        evals = c.execute(
            "SELECT * FROM evaluations WHERE project_id=? ORDER BY id DESC", (project_id,)
        ).fetchall()
        verifications = c.execute(
            "SELECT * FROM verification_cases WHERE project_id=? ORDER BY id DESC", (project_id,)
        ).fetchall()
    p = parse_json_fields(dict(row))
    p["milestones"] = [{**parse_json_fields(dict(m)), "is_rbf": bool(m["is_rbf"])} for m in ms_rows]
    p["funding_agreements"] = [dict(a) for a in agreements]
    p["evaluations"] = [parse_json_fields(dict(e)) for e in evals]
    p["verifications"] = [parse_json_fields(dict(v)) for v in verifications]
    return p


def create_project(data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    ts = now_iso()
    policy_manifest = deterministic_manifest(
        {
            "name": data["name"],
            "commodity": data.get("commodity", ""),
            "country": data.get("country", ""),
            "budget": float(data.get("budget", 0)),
            "baseline_loss_pct": data.get("baseline_loss_pct"),
            "target_loss_pct": data.get("target_loss_pct"),
            "intervention_id": data.get("intervention_id"),
        }
    )
    approvers = data.get("approvers") or [actor["id"]]
    with transaction() as c:
        cur = c.execute(
            """INSERT INTO projects(
                org_id, name, objective, country, region, commodity, lead_organisation,
                funder_organisation, verifier_organisation, intervention_id, budget, currency,
                baseline_loss_pct, target_loss_pct, start_date, end_date, status,
                policy_version, policy_hash, approvers_json, operational_issues_json,
                created_at, updated_at
            ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, '[]', ?, ?)""",
            (
                actor.get("org_id"),
                data["name"],
                data["objective"],
                data.get("country", ""),
                data.get("region", ""),
                data.get("commodity", ""),
                data.get("lead_organisation", ""),
                data.get("funder_organisation", ""),
                data.get("verifier_organisation", ""),
                data.get("intervention_id"),
                float(data.get("budget", 0)),
                data.get("currency", "USD"),
                data.get("baseline_loss_pct"),
                data.get("target_loss_pct"),
                data.get("start_date", ""),
                data.get("end_date", ""),
                data.get("status", "planning"),
                policy_manifest["digest"],
                json.dumps(approvers),
                ts,
                ts,
            ),
        )
        pid = cur.lastrowid

        for idx, m in enumerate(data.get("milestones", []), start=1):
            c.execute(
                """INSERT INTO project_milestones(
                    project_id, sequence_no, title, description, amount, currency,
                    recipient_name, recipient_stellar_address, due_date, deadline_ledger,
                    is_rbf, verification_case_id, approval_threshold, approvals_json,
                    status, created_at, updated_at
                ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '[]', 'pending', ?, ?)""",
                (
                    pid,
                    int(m.get("sequence_no", idx)),
                    m.get("title", f"Milestone {idx}"),
                    m.get("description", ""),
                    float(m.get("amount", 0)),
                    m.get("currency", data.get("currency", "USD")),
                    m.get("recipient_name", data.get("lead_organisation", "")),
                    m.get("recipient_stellar_address", ""),
                    m.get("due_date", ""),
                    int(m.get("deadline_ledger", 0)),
                    1 if m.get("is_rbf") else 0,
                    m.get("verification_case_id"),
                    int(m.get("approval_threshold", 1)),
                    ts,
                    ts,
                ),
            )

        write_audit_and_outbox(
            c,
            actor["id"],
            "created",
            "project",
            pid,
            {"name": data["name"], "policy_hash": policy_manifest["digest"]},
            actor_role=actor.get("role", ""),
            org_id=actor.get("org_id"),
            outbox_event="project.created",
            ts=ts,
        )
    return get_project(pid)


def update_project_status(
    project_id: int, status: str, notes: str, actor: dict[str, Any]
) -> dict[str, Any]:
    proj = get_project(project_id)
    if not proj:
        raise HTTPException(404, "Project not found")
    if proj["status"] in ("completed", "cancelled"):
        raise HTTPException(409, f"Project in terminal status '{proj['status']}' cannot be transitioned.")
    ts = now_iso()
    with transaction() as c:
        c.execute(
            "UPDATE projects SET status=?, updated_at=? WHERE id=?", (status, ts, project_id)
        )
        write_audit_and_outbox(
            c,
            actor["id"],
            "status_updated",
            "project",
            project_id,
            {"from": proj["status"], "to": status, "notes": notes},
            actor_role=actor.get("role", ""),
            outbox_event="project.status_updated",
            ts=ts,
        )
    return get_project(project_id)


def add_operational_issue(
    project_id: int, data: dict[str, Any], actor: dict[str, Any]
) -> dict[str, Any]:
    proj = get_project(project_id)
    if not proj:
        raise HTTPException(404, "Project not found")
    issues = proj.get("operational_issues", [])
    issue = {
        "id": len(issues) + 1,
        "severity": data["severity"],
        "summary": data["summary"],
        "mitigation": data.get("mitigation", ""),
        "reported_by": actor["id"],
        "reported_at": now_iso(),
        "status": "open",
    }
    issues.append(issue)
    ts = now_iso()
    with transaction() as c:
        c.execute(
            "UPDATE projects SET operational_issues_json=?, updated_at=? WHERE id=?",
            (json.dumps(issues), ts, project_id),
        )
        write_audit_and_outbox(
            c, actor["id"], "issue_logged", "project", project_id, issue, actor_role=actor.get("role", ""), ts=ts
        )
    return get_project(project_id)


def resolve_operational_issue(
    project_id: int, issue_id: int, resolution: str, actor: dict[str, Any]
) -> dict[str, Any]:
    proj = get_project(project_id)
    if not proj:
        raise HTTPException(404, "Project not found")
    issues = proj.get("operational_issues", [])
    found = False
    ts = now_iso()
    for iss in issues:
        if int(iss.get("id", 0)) == issue_id:
            iss["status"] = "resolved"
            iss["resolution"] = resolution
            iss["resolved_by"] = actor["id"]
            iss["resolved_at"] = ts
            found = True
            break
    if not found:
        raise HTTPException(404, f"Issue #{issue_id} not found on project #{project_id}.")
    with transaction() as c:
        c.execute(
            "UPDATE projects SET operational_issues_json=?, updated_at=? WHERE id=?",
            (json.dumps(issues), ts, project_id),
        )
        write_audit_and_outbox(
            c, actor["id"], "issue_resolved", "project", project_id, {"issue_id": issue_id, "resolution": resolution}, ts=ts
        )
    return get_project(project_id)


def update_project_policy(
    project_id: int,
    budget: Optional[float],
    target_loss_pct: Optional[float],
    notes: str,
    actor: dict[str, Any],
) -> dict[str, Any]:
    proj = get_project(project_id)
    if not proj:
        raise HTTPException(404, "Project not found")
    new_budget = float(budget) if budget is not None else float(proj["budget"])
    new_target = float(target_loss_pct) if target_loss_pct is not None else proj["target_loss_pct"]
    next_version = int(proj["policy_version"]) + 1
    manifest = deterministic_manifest(
        {
            "name": proj["name"],
            "commodity": proj["commodity"],
            "country": proj["country"],
            "budget": new_budget,
            "baseline_loss_pct": proj["baseline_loss_pct"],
            "target_loss_pct": new_target,
            "policy_version": next_version,
            "notes": notes,
        }
    )
    ts = now_iso()
    with transaction() as c:
        c.execute(
            "UPDATE projects SET budget=?, target_loss_pct=?, policy_version=?, policy_hash=?, updated_at=? WHERE id=?",
            (new_budget, new_target, next_version, manifest["digest"], ts, project_id),
        )
        write_audit_and_outbox(
            c,
            actor["id"],
            "policy_updated",
            "project",
            project_id,
            {"policy_version": next_version, "policy_hash": manifest["digest"], "notes": notes},
            outbox_event="project.policy_updated",
            ts=ts,
        )
    return get_project(project_id)


def add_milestone(project_id: int, data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    if not get_project(project_id):
        raise HTTPException(404, "Project not found")
    ts = now_iso()
    with transaction() as c:
        cur = c.execute(
            """INSERT INTO project_milestones(
                project_id, agreement_id, sequence_no, title, description, amount, currency,
                recipient_name, recipient_stellar_address, due_date, deadline_ledger,
                is_rbf, verification_case_id, approval_threshold, approvals_json,
                status, created_at, updated_at
            ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '[]', 'pending', ?, ?)""",
            (
                project_id,
                data.get("agreement_id"),
                int(data.get("sequence_no", 1)),
                data["title"],
                data.get("description", ""),
                float(data.get("amount", 0)),
                data.get("currency", "USD"),
                data.get("recipient_name", ""),
                data.get("recipient_stellar_address", ""),
                data.get("due_date", ""),
                int(data.get("deadline_ledger", 0)),
                1 if data.get("is_rbf") else 0,
                data.get("verification_case_id"),
                int(data.get("approval_threshold", 1)),
                ts,
                ts,
            ),
        )
        mid = cur.lastrowid
        write_audit_and_outbox(
            c,
            actor["id"],
            "milestone_added",
            "project_milestone",
            mid,
            {"project_id": project_id, "title": data["title"], "amount": float(data.get("amount", 0))},
            actor_role=actor.get("role", ""),
            outbox_event="milestone.created",
            ts=ts,
        )
    return get_milestone(mid)


def get_milestone(milestone_id: int) -> Optional[dict[str, Any]]:
    with connect() as c:
        row = c.execute("SELECT * FROM project_milestones WHERE id=?", (milestone_id,)).fetchone()
    if not row:
        return None
    d = parse_json_fields(dict(row))
    d["is_rbf"] = bool(d["is_rbf"])
    return d


def approve_milestone(
    milestone_id: int, approver_name: str, rationale: str, actor: dict[str, Any]
) -> dict[str, Any]:
    ms = get_milestone(milestone_id)
    if not ms:
        raise HTTPException(404, "Milestone not found")
    if ms["status"] == "released":
        raise HTTPException(409, "Milestone has already been released.")
    if ms["status"] == "disputed":
        raise HTTPException(409, "Milestone is currently disputed and frozen.")

    signer = approver_name.strip() or actor["id"]
    approvals = ms.get("approvals", [])
    if any(a.get("approver") == signer for a in approvals):
        raise HTTPException(409, f"Approver '{signer}' has already approved this milestone.")

    ts = now_iso()
    approvals.append({"approver": signer, "role": actor.get("role", ""), "rationale": rationale, "approved_at": ts})
    next_status = "approved" if len(approvals) >= int(ms["approval_threshold"]) else "submitted"
    with transaction() as c:
        c.execute(
            "UPDATE project_milestones SET approvals_json=?, status=?, updated_at=? WHERE id=?",
            (json.dumps(approvals), next_status, ts, milestone_id),
        )
        write_audit_and_outbox(
            c,
            actor["id"],
            "milestone_approved",
            "project_milestone",
            milestone_id,
            {"approver": signer, "approval_count": len(approvals), "threshold": ms["approval_threshold"], "status": next_status},
            actor_role=actor.get("role", ""),
            outbox_event="milestone.approved",
            ts=ts,
        )
    return get_milestone(milestone_id)


def dispute_milestone(milestone_id: int, reason: str, actor: dict[str, Any]) -> dict[str, Any]:
    ms = get_milestone(milestone_id)
    if not ms:
        raise HTTPException(404, "Milestone not found")
    if ms["status"] == "released":
        raise HTTPException(409, "Released milestone cannot be frozen; open a financial reversal or audit case.")
    ts = now_iso()
    with transaction() as c:
        c.execute(
            "UPDATE project_milestones SET status='disputed', updated_at=? WHERE id=?",
            (ts, milestone_id),
        )
        write_audit_and_outbox(
            c,
            actor["id"],
            "milestone_disputed",
            "project_milestone",
            milestone_id,
            {"reason": reason},
            actor_role=actor.get("role", ""),
            outbox_event="milestone.disputed",
            ts=ts,
        )
    return get_milestone(milestone_id)


def resolve_milestone_dispute(
    milestone_id: int,
    clear_dispute: bool,
    resolution_notes: str,
    actor: dict[str, Any],
) -> dict[str, Any]:
    if actor["role"] != "admin":
        raise HTTPException(403, "Platform administrator role required to resolve milestone disputes.")
    ms = get_milestone(milestone_id)
    if not ms:
        raise HTTPException(404, "Milestone not found.")
    if ms["status"] != "disputed":
        raise HTTPException(409, "Milestone is not currently disputed.")
    approvals = ms.get("approvals", [])
    if clear_dispute:
        next_status = "approved" if len(approvals) >= int(ms["approval_threshold"]) else ("submitted" if approvals else "pending")
    else:
        next_status = "rejected"
    ts = now_iso()
    with transaction() as c:
        c.execute(
            "UPDATE project_milestones SET status=?, updated_at=? WHERE id=?",
            (next_status, ts, milestone_id),
        )
        write_audit_and_outbox(
            c,
            actor["id"],
            "milestone_dispute_resolved",
            "project_milestone",
            milestone_id,
            {"clear_dispute": clear_dispute, "new_status": next_status, "resolution_notes": resolution_notes},
            actor_role=actor.get("role", ""),
            outbox_event="milestone.dispute_resolved",
            ts=ts,
        )
    return get_milestone(milestone_id)
