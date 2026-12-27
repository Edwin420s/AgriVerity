"""Global Geography, Commodity & Value-Chain Taxonomy reference domain."""
from __future__ import annotations

import json
import sqlite3
from typing import Any
from fastapi import HTTPException

from ..db import connect, transaction
from .common import (
    EVIDENCE_CLASSES,
    SUPPLY_CHAIN_EVENT_TYPES,
    UNIT_CONVERSIONS,
    VALUE_CHAIN_STAGES,
    now_iso,
    parse_json_fields,
    write_audit_and_outbox,
)


def list_geographies(country: str = "") -> list[dict[str, Any]]:
    with connect() as c:
        if country:
            rows = c.execute(
                "SELECT * FROM geographies WHERE lower(country) LIKE ? ORDER BY country, region",
                (f"%{country.lower()}%",),
            ).fetchall()
        else:
            rows = c.execute("SELECT * FROM geographies ORDER BY country, region").fetchall()
    return [dict(r) for r in rows]


def create_geography(data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    ts = now_iso()
    with transaction() as c:
        cur = c.execute(
            """INSERT INTO geographies(
                country, iso_code, region, site_name, latitude, longitude,
                climate_zone, agro_ecological_zone, created_at
            ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                data["country"],
                data.get("iso_code", ""),
                data.get("region", ""),
                data.get("site_name", ""),
                data.get("latitude"),
                data.get("longitude"),
                data.get("climate_zone", ""),
                data.get("agro_ecological_zone", ""),
                ts,
            ),
        )
        gid = cur.lastrowid
        write_audit_and_outbox(
            c, actor["id"], "created", "geography", gid, {"country": data["country"], "region": data.get("region", "")}, ts=ts
        )
    with connect() as c:
        return dict(c.execute("SELECT * FROM geographies WHERE id=?", (gid,)).fetchone())


def list_commodities(category: str = "") -> list[dict[str, Any]]:
    with connect() as c:
        if category:
            rows = c.execute(
                "SELECT * FROM commodities WHERE lower(category)=? ORDER BY name",
                (category.lower(),),
            ).fetchall()
        else:
            rows = c.execute("SELECT * FROM commodities ORDER BY name").fetchall()
    return [parse_json_fields(dict(r)) for r in rows]


def create_commodity(data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    ts = now_iso()
    try:
        with transaction() as c:
            cur = c.execute(
                """INSERT INTO commodities(
                    name, category, varieties_json, product_form, standard_unit,
                    reference_price_usd_per_kg, perishability_class, quality_attributes_json, created_at
                ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    data["name"].strip(),
                    data.get("category", "grain"),
                    json.dumps(data.get("varieties", [])),
                    data.get("product_form", "raw"),
                    data.get("standard_unit", "kg"),
                    float(data.get("reference_price_usd_per_kg", 0)),
                    data.get("perishability_class", "medium"),
                    json.dumps(data.get("quality_attributes", [])),
                    ts,
                ),
            )
            cid = cur.lastrowid
            write_audit_and_outbox(
                c, actor["id"], "created", "commodity", cid, {"name": data["name"]}, ts=ts
            )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, f"Commodity '{data['name']}' already exists.") from exc
    with connect() as c:
        return parse_json_fields(dict(c.execute("SELECT * FROM commodities WHERE id=?", (cid,)).fetchone()))


def get_taxonomies() -> dict[str, Any]:
    return {
        "value_chain_stages": VALUE_CHAIN_STAGES,
        "evidence_classes": EVIDENCE_CLASSES,
        "supply_chain_event_types": list(SUPPLY_CHAIN_EVENT_TYPES.keys()),
        "supported_units": sorted(UNIT_CONVERSIONS.keys()),
    }
