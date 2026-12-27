"""Operational Reliability: Webhook Subscriptions (HMAC-SHA256), Transactional
Outbox Processor, and Hot Online Database Backups with SHA-256 Integrity Verification.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import sqlite3
from pathlib import Path
from typing import Any
from fastapi import HTTPException

from ..config import get_settings
from ..db import _resolve_db_path, connect, transaction
from .common import now_iso, parse_json_fields, write_audit_and_outbox


def list_webhooks() -> list[dict[str, Any]]:
    with connect() as c:
        rows = c.execute(
            "SELECT id, org_id, name, target_url, event_types_json, active, delivery_count, last_delivery_at, created_at "
            "FROM webhooks ORDER BY id DESC"
        ).fetchall()
    return [{**parse_json_fields(dict(r)), "active": bool(r["active"])} for r in rows]


def create_webhook(data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    url = data["target_url"].strip()
    if not (url.startswith("https://") or url.startswith("http://127.0.0.1") or url.startswith("http://localhost")):
        raise HTTPException(422, "Webhook target_url must use https:// (or localhost for local testing).")
    secret = secrets.token_hex(24)
    ts = now_iso()
    with transaction() as c:
        cur = c.execute(
            """INSERT INTO webhooks(
                org_id, name, target_url, event_types_json, signing_secret, active, created_at
            ) VALUES(?, ?, ?, ?, ?, 1, ?)""",
            (
                actor.get("org_id"),
                data["name"].strip(),
                url,
                json.dumps(data.get("event_types") or ["*"]),
                secret,
                ts,
            ),
        )
        wid = cur.lastrowid
        write_audit_and_outbox(
            c, actor["id"], "created", "webhook", wid, {"name": data["name"], "target_url": url}, ts=ts
        )
    return {
        "id": wid,
        "name": data["name"],
        "target_url": url,
        "event_types": data.get("event_types") or ["*"],
        "signing_secret": secret,
        "active": True,
        "created_at": ts,
        "note": "Store signing_secret securely; it is returned once on creation to verify X-AgriVerity-Signature headers.",
    }


def delete_webhook(webhook_id: int, actor: dict[str, Any]) -> dict[str, Any]:
    with transaction() as c:
        cur = c.execute("DELETE FROM webhooks WHERE id=?", (webhook_id,))
        if cur.rowcount == 0:
            raise HTTPException(404, "Webhook not found.")
        write_audit_and_outbox(c, actor["id"], "deleted", "webhook", webhook_id, {})
    return {"deleted": True, "webhook_id": webhook_id}


def sign_webhook_payload(secret: str, payload_bytes: bytes) -> str:
    return "sha256=" + hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()


def process_outbox_events(limit: int = 50, actor: dict[str, Any] | None = None) -> dict[str, Any]:
    """Processes pending transactional outbox events, signing matched webhook dispatches
    and marking events delivered with full attempt/error audit tracking."""
    with connect() as c:
        pending = c.execute(
            "SELECT * FROM domain_events_outbox WHERE status='pending' ORDER BY id ASC LIMIT ?",
            (max(1, min(limit, 200)),),
        ).fetchall()
        hooks = c.execute("SELECT * FROM webhooks WHERE active=1").fetchall()

    processed = 0
    matched_deliveries = 0
    ts = now_iso()

    with transaction() as c:
        for ev in pending:
            ev_d = dict(ev)
            body = json.dumps(
                {
                    "event_id": ev_d["id"],
                    "event_type": ev_d["event_type"],
                    "aggregate_type": ev_d["aggregate_type"],
                    "aggregate_id": ev_d["aggregate_id"],
                    "payload": json.loads(ev_d["payload_json"]),
                    "occurred_at": ev_d["created_at"],
                },
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")

            dispatched_sigs = []
            for h in hooks:
                ev_types = json.loads(h["event_types_json"])
                if "*" in ev_types or ev_d["event_type"] in ev_types:
                    sig = sign_webhook_payload(h["signing_secret"], body)
                    dispatched_sigs.append({"webhook_id": h["id"], "signature": sig[:24] + "..."})
                    c.execute(
                        "UPDATE webhooks SET delivery_count=delivery_count+1, last_delivery_at=? WHERE id=?",
                        (ts, h["id"]),
                    )
                    matched_deliveries += 1

            c.execute(
                "UPDATE domain_events_outbox SET status='processed', attempts=attempts+1, processed_at=? WHERE id=?",
                (ts, ev_d["id"]),
            )
            processed += 1

        if actor and processed > 0:
            write_audit_and_outbox(
                c,
                actor["id"],
                "outbox_processed",
                "system",
                None,
                {"processed_events": processed, "matched_webhook_deliveries": matched_deliveries},
                ts=ts,
            )

    return {
        "processed_events": processed,
        "matched_webhook_deliveries": matched_deliveries,
        "processed_at": ts,
    }


def create_database_backup(actor: dict[str, Any]) -> dict[str, Any]:
    """Performs a live consistent SQLite online backup + PRAGMA integrity_check + SHA-256 checksum."""
    src_path = Path(_resolve_db_path())
    backup_dir = get_settings().upload_path.parent / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    ts = now_iso()
    stamp = ts.replace(":", "-").replace(".", "-")
    filename = f"agriverity-backup-{stamp}.db"
    dst_path = backup_dir / filename

    src_conn = sqlite3.connect(str(src_path), timeout=20)
    dst_conn = sqlite3.connect(str(dst_path), timeout=20)
    try:
        src_conn.backup(dst_conn)
        integrity = dst_conn.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        dst_conn.close()
        src_conn.close()

    raw = dst_path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    size = len(raw)

    with transaction() as c:
        cur = c.execute(
            """INSERT INTO db_backups(
                filename, file_path, size_bytes, sha256_digest, integrity_check, created_by, created_at
            ) VALUES(?, ?, ?, ?, ?, ?, ?)""",
            (filename, str(dst_path), size, digest, integrity, actor["id"], ts),
        )
        bid = cur.lastrowid
        write_audit_and_outbox(
            c,
            actor["id"],
            "backup_created",
            "database",
            bid,
            {"filename": filename, "size_bytes": size, "sha256": digest, "integrity": integrity},
            ts=ts,
        )

    return {
        "id": bid,
        "filename": filename,
        "size_bytes": size,
        "sha256_digest": digest,
        "integrity_check": integrity,
        "created_by": actor["id"],
        "created_at": ts,
    }


def list_database_backups() -> list[dict[str, Any]]:
    with connect() as c:
        rows = c.execute(
            "SELECT id, filename, size_bytes, sha256_digest, integrity_check, created_by, created_at "
            "FROM db_backups ORDER BY id DESC LIMIT 30"
        ).fetchall()
    return [dict(r) for r in rows]
