"""Global Research & Evidence Intelligence domain.

Preserves original sources, methodology, licences, evidence classification,
extracted atomic claims, counter-evidence, and checksummed file attachments.
"""
from __future__ import annotations

import hashlib
import json
import uuid
from pathlib import Path
from typing import Any, Optional
from fastapi import HTTPException

from ..config import get_settings
from ..db import connect, transaction
from .common import now_iso, parse_json_fields, write_audit_and_outbox


def list_evidence(
    commodity: str = "",
    country: str = "",
    stage: str = "",
    evidence_class: str = "",
    q: str = "",
    limit: int = 200,
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    if commodity:
        clauses.append("lower(commodity) LIKE ?")
        params.append(f"%{commodity.lower()}%")
    if country:
        clauses.append("lower(country) LIKE ?")
        params.append(f"%{country.lower()}%")
    if stage:
        clauses.append("lower(stage) LIKE ?")
        params.append(f"%{stage.lower()}%")
    if evidence_class:
        clauses.append("evidence_class = ?")
        params.append(evidence_class)
    if q:
        clauses.append(
            "(lower(title) LIKE ? OR lower(findings_summary) LIKE ? OR lower(source_org) LIKE ? OR lower(notes) LIKE ?)"
        )
        like = f"%{q.lower()}%"
        params.extend([like, like, like, like])
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(max(1, min(limit, 500)))
    with connect() as c:
        rows = c.execute(
            f"SELECT * FROM evidence_sources {where} ORDER BY id DESC LIMIT ?", params
        ).fetchall()
    return [dict(r) for r in rows]


def get_evidence(evidence_id: int) -> Optional[dict[str, Any]]:
    with connect() as c:
        row = c.execute("SELECT * FROM evidence_sources WHERE id=?", (evidence_id,)).fetchone()
        if not row:
            return None
        claims = c.execute(
            "SELECT * FROM evidence_claims WHERE evidence_id=? ORDER BY id ASC", (evidence_id,)
        ).fetchall()
        attachments = c.execute(
            "SELECT id, evidence_id, filename, content_type, size_bytes, sha256_digest, uploaded_by, integrity_status, created_at "
            "FROM evidence_attachments WHERE evidence_id=? ORDER BY id DESC",
            (evidence_id,),
        ).fetchall()
        commitments = c.execute(
            "SELECT id, digest, chain_network, contract_id, on_chain_id, tx_hash, chain_status, created_at "
            "FROM chain_commitments WHERE subject_type='evidence' AND subject_id=? ORDER BY id DESC",
            (evidence_id,),
        ).fetchall()
    rec = dict(row)
    rec["claims"] = [parse_json_fields(dict(x)) for x in claims]
    rec["attachments"] = [dict(a) for a in attachments]
    rec["commitments"] = [dict(cm) for cm in commitments]
    return rec


def create_evidence(data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    ts = now_iso()
    with transaction() as c:
        cur = c.execute(
            """INSERT INTO evidence_sources(
                org_id, title, source_org, authors, publication_date, study_period,
                dataset_name, doi_or_url, country, commodity, stage, study_design,
                sample_size, method, evidence_class, findings_summary, limitations,
                counter_evidence, licence, extraction_confidence, notes, created_at, updated_at
            ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                actor.get("org_id"),
                data["title"],
                data.get("source_org", ""),
                data.get("authors", ""),
                data.get("publication_date", ""),
                data.get("study_period", ""),
                data.get("dataset_name", ""),
                data.get("doi_or_url", ""),
                data.get("country", ""),
                data.get("commodity", ""),
                data.get("stage", ""),
                data.get("study_design", ""),
                data.get("sample_size"),
                data.get("method", "not_specified"),
                data["evidence_class"],
                data.get("findings_summary", ""),
                data.get("limitations", ""),
                data.get("counter_evidence", ""),
                data.get("licence", ""),
                float(data.get("extraction_confidence", 0.7)),
                data.get("notes", ""),
                ts,
                ts,
            ),
        )
        eid = cur.lastrowid
        write_audit_and_outbox(
            c,
            actor["id"],
            "created",
            "evidence",
            eid,
            {"title": data["title"], "evidence_class": data["evidence_class"]},
            actor_role=actor.get("role", ""),
            org_id=actor.get("org_id"),
            outbox_event="evidence.created",
            ts=ts,
        )
    return get_evidence(eid)


def add_evidence_claim(
    evidence_id: int, data: dict[str, Any], actor: dict[str, Any]
) -> dict[str, Any]:
    if not get_evidence(evidence_id):
        raise HTTPException(404, "Evidence source not found")
    ts = now_iso()
    with transaction() as c:
        cur = c.execute(
            """INSERT INTO evidence_claims(
                evidence_id, claim_text, metric_name, metric_value, metric_unit,
                direction, context_tags_json, contradicts_claim_id, confidence, created_at
            ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                evidence_id,
                data["claim_text"],
                data.get("metric_name", ""),
                data.get("metric_value"),
                data.get("metric_unit", ""),
                data.get("direction", "neutral"),
                json.dumps(data.get("context_tags", [])),
                data.get("contradicts_claim_id"),
                float(data.get("confidence", 0.7)),
                ts,
            ),
        )
        cid = cur.lastrowid
        write_audit_and_outbox(
            c,
            actor["id"],
            "claim_added",
            "evidence",
            evidence_id,
            {"claim_id": cid, "metric_name": data.get("metric_name", "")},
            actor_role=actor.get("role", ""),
            ts=ts,
        )
    with connect() as c:
        row = c.execute("SELECT * FROM evidence_claims WHERE id=?", (cid,)).fetchone()
    return parse_json_fields(dict(row))


def save_evidence_attachment(
    evidence_id: int,
    filename: str,
    content_type: str,
    raw_bytes: bytes,
    actor: dict[str, Any],
) -> dict[str, Any]:
    if not get_evidence(evidence_id):
        raise HTTPException(404, "Evidence source not found")
    if len(raw_bytes) > 15 * 1024 * 1024:
        raise HTTPException(413, "File exceeds 15 MB upload limit.")
    safe_name = Path(filename or "attachment.bin").name
    digest = hashlib.sha256(raw_bytes).hexdigest()
    upload_dir = get_settings().upload_path
    stored_name = f"{uuid.uuid4().hex}_{safe_name}"
    stored_path = upload_dir / stored_name
    stored_path.write_bytes(raw_bytes)

    ts = now_iso()
    with transaction() as c:
        cur = c.execute(
            """INSERT INTO evidence_attachments(
                evidence_id, subject_type, subject_id, filename, content_type,
                size_bytes, sha256_digest, storage_path, uploaded_by, integrity_status, created_at
            ) VALUES(?, 'evidence', ?, ?, ?, ?, ?, ?, ?, 'verified', ?)""",
            (
                evidence_id,
                evidence_id,
                safe_name,
                content_type or "application/octet-stream",
                len(raw_bytes),
                digest,
                str(stored_path),
                actor["id"],
                ts,
            ),
        )
        aid = cur.lastrowid
        write_audit_and_outbox(
            c,
            actor["id"],
            "attachment_uploaded",
            "evidence",
            evidence_id,
            {"attachment_id": aid, "filename": safe_name, "sha256": digest},
            actor_role=actor.get("role", ""),
            ts=ts,
        )
    return {
        "id": aid,
        "evidence_id": evidence_id,
        "filename": safe_name,
        "content_type": content_type,
        "size_bytes": len(raw_bytes),
        "sha256_digest": digest,
        "integrity_status": "verified",
        "created_at": ts,
    }


def verify_attachment_integrity(attachment_id: int) -> dict[str, Any]:
    with connect() as c:
        row = c.execute(
            "SELECT * FROM evidence_attachments WHERE id=?", (attachment_id,)
        ).fetchone()
    if not row:
        raise HTTPException(404, "Attachment not found")
    p = Path(row["storage_path"])
    if not p.exists():
        status = "missing_file"
        actual_digest = ""
    else:
        actual_digest = hashlib.sha256(p.read_bytes()).hexdigest()
        status = "verified" if actual_digest == row["sha256_digest"] else "corrupted_checksum_mismatch"
    with transaction() as c:
        c.execute(
            "UPDATE evidence_attachments SET integrity_status=? WHERE id=?",
            (status, attachment_id),
        )
    return {
        "attachment_id": attachment_id,
        "filename": row["filename"],
        "expected_sha256": row["sha256_digest"],
        "actual_sha256": actual_digest,
        "integrity_status": status,
        "valid": status == "verified",
    }


def get_attachment_file(attachment_id: int) -> dict[str, Any]:
    with connect() as c:
        row = c.execute(
            "SELECT * FROM evidence_attachments WHERE id=?", (attachment_id,)
        ).fetchone()
    if not row:
        raise HTTPException(404, "Attachment not found.")
    p = Path(row["storage_path"])
    if not p.exists():
        raise HTTPException(404, "Attachment binary is missing from storage.")
    return {
        "filename": row["filename"],
        "content_type": row["content_type"],
        "path": str(p),
        "sha256_digest": row["sha256_digest"],
    }


def bulk_import_evidence(
    records: list[dict[str, Any]], actor: dict[str, Any], require_licence: bool = True
) -> dict[str, Any]:
    """Structured bulk importer for FAO FLW, Ceres2030, AGRIS, or institutional JSON records."""
    imported = []
    skipped = []
    errors = []
    with connect() as c:
        existing_titles = {
            r["title"].strip().lower()
            for r in c.execute("SELECT title FROM evidence_sources").fetchall()
        }
    for idx, rec in enumerate(records, start=1):
        try:
            title = (rec.get("title") or "").strip()
            if not title:
                raise ValueError("Missing required 'title' field.")
            if require_licence and not (rec.get("licence") or "").strip():
                raise ValueError("Data governance requires an explicit 'licence' field for imported sources.")
            if title.lower() in existing_titles:
                skipped.append({"index": idx, "title": title, "reason": "duplicate_title"})
                continue
            payload = {
                "title": title,
                "source_org": rec.get("source_org", ""),
                "authors": rec.get("authors", ""),
                "publication_date": rec.get("publication_date", ""),
                "study_period": rec.get("study_period", ""),
                "dataset_name": rec.get("dataset_name", ""),
                "doi_or_url": rec.get("doi_or_url", ""),
                "country": rec.get("country", ""),
                "commodity": rec.get("commodity", ""),
                "stage": rec.get("stage", ""),
                "study_design": rec.get("study_design", ""),
                "sample_size": rec.get("sample_size"),
                "method": rec.get("method", "not_specified"),
                "evidence_class": rec.get("evidence_class", "literature_derived"),
                "findings_summary": rec.get("findings_summary", ""),
                "limitations": rec.get("limitations", ""),
                "counter_evidence": rec.get("counter_evidence", ""),
                "licence": rec.get("licence", ""),
                "extraction_confidence": float(rec.get("extraction_confidence", 0.8)),
                "notes": rec.get("notes", ""),
            }
            created = create_evidence(payload, actor)
            existing_titles.add(title.lower())
            imported.append(created["id"])
        except Exception as exc:
            errors.append({"index": idx, "error": str(exc)})
    return {
        "imported_count": len(imported),
        "skipped_count": len(skipped),
        "error_count": len(errors),
        "imported_ids": imported,
        "skipped": skipped,
        "errors": errors,
    }
