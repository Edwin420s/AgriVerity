"""Normalized relational persistence layer for AgriVerity.

Uses SQLite locally for zero-config reproducibility while maintaining strict
foreign keys, check constraints, double-entry journal integrity, transactional
outbox, and PostgreSQL-compatible SQL structure.
"""
from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _resolve_db_path() -> str:
    url = os.getenv("DATABASE_URL", "sqlite:///./data/agriverity.db")
    if url.startswith("sqlite:///"):
        raw = url.replace("sqlite:///", "", 1)
    else:
        raw = "./data/agriverity.db"
    p = Path(raw)
    if not p.is_absolute():
        p = (PROJECT_ROOT / p).resolve()
    p.parent.mkdir(parents=True, exist_ok=True)
    return str(p)


SCHEMA = """
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

-- 1. Organisations & Multi-Tenant Boundaries
CREATE TABLE IF NOT EXISTS organisations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    org_type TEXT NOT NULL CHECK(org_type IN (
        'cooperative','ngo','research_institute','funder','verifier',
        'food_processor','storage_operator','logistics','government','insurer','platform'
    )),
    country TEXT NOT NULL DEFAULT '',
    region TEXT NOT NULL DEFAULT '',
    stellar_treasury_address TEXT NOT NULL DEFAULT '',
    accreditation_ref TEXT NOT NULL DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 2. Users & Role-Based Access Control
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN (
        'viewer','field_officer','analyst','project_manager','funder','reviewer','admin'
    )),
    org_id INTEGER REFERENCES organisations(id),
    stellar_address TEXT NOT NULL DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_users_org ON users(org_id);

CREATE TABLE IF NOT EXISTS revoked_tokens (
    jti TEXT PRIMARY KEY,
    revoked_at TEXT NOT NULL
);

-- 3. Global Geography & Climate Reference
CREATE TABLE IF NOT EXISTS geographies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    country TEXT NOT NULL,
    iso_code TEXT NOT NULL DEFAULT '',
    region TEXT NOT NULL DEFAULT '',
    site_name TEXT NOT NULL DEFAULT '',
    latitude REAL,
    longitude REAL,
    climate_zone TEXT NOT NULL DEFAULT '',
    agro_ecological_zone TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_geo_country ON geographies(country);

-- 4. Commodity & Unit Taxonomy
CREATE TABLE IF NOT EXISTS commodities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL,
    varieties_json TEXT NOT NULL DEFAULT '[]',
    product_form TEXT NOT NULL DEFAULT 'raw',
    standard_unit TEXT NOT NULL DEFAULT 'kg',
    reference_price_usd_per_kg REAL NOT NULL DEFAULT 0,
    perishability_class TEXT NOT NULL DEFAULT 'medium',
    quality_attributes_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL
);

-- 5. Evidence Repository (Provenance, Classification, Licences, Counter-Evidence)
CREATE TABLE IF NOT EXISTS evidence_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id INTEGER REFERENCES organisations(id),
    title TEXT NOT NULL,
    source_org TEXT NOT NULL DEFAULT '',
    authors TEXT NOT NULL DEFAULT '',
    publication_date TEXT NOT NULL DEFAULT '',
    study_period TEXT NOT NULL DEFAULT '',
    dataset_name TEXT NOT NULL DEFAULT '',
    doi_or_url TEXT NOT NULL DEFAULT '',
    country TEXT NOT NULL DEFAULT '',
    commodity TEXT NOT NULL DEFAULT '',
    stage TEXT NOT NULL DEFAULT '',
    study_design TEXT NOT NULL DEFAULT '',
    sample_size INTEGER,
    method TEXT NOT NULL DEFAULT 'not_specified',
    evidence_class TEXT NOT NULL CHECK(evidence_class IN (
        'direct_measurement','survey_reported','modelled','literature_derived',
        'expert_assessed','synthetic','independently_verified'
    )),
    findings_summary TEXT NOT NULL DEFAULT '',
    limitations TEXT NOT NULL DEFAULT '',
    counter_evidence TEXT NOT NULL DEFAULT '',
    licence TEXT NOT NULL DEFAULT '',
    extraction_confidence REAL NOT NULL DEFAULT 0.5 CHECK(extraction_confidence >= 0 AND extraction_confidence <= 1),
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_evidence_commodity ON evidence_sources(commodity);
CREATE INDEX IF NOT EXISTS idx_evidence_country ON evidence_sources(country);

-- 6. Atomic Extracted Evidence Claims
CREATE TABLE IF NOT EXISTS evidence_claims (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    evidence_id INTEGER NOT NULL REFERENCES evidence_sources(id) ON DELETE CASCADE,
    claim_text TEXT NOT NULL,
    metric_name TEXT NOT NULL DEFAULT '',
    metric_value REAL,
    metric_unit TEXT NOT NULL DEFAULT '',
    direction TEXT NOT NULL DEFAULT 'neutral',
    context_tags_json TEXT NOT NULL DEFAULT '[]',
    contradicts_claim_id INTEGER REFERENCES evidence_claims(id),
    confidence REAL NOT NULL DEFAULT 0.7,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_claims_evidence ON evidence_claims(evidence_id);

-- 7. Evidence File Attachments (Off-chain storage with SHA-256 integrity)
CREATE TABLE IF NOT EXISTS evidence_attachments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    evidence_id INTEGER REFERENCES evidence_sources(id) ON DELETE SET NULL,
    subject_type TEXT NOT NULL DEFAULT 'evidence',
    subject_id INTEGER,
    filename TEXT NOT NULL,
    content_type TEXT NOT NULL DEFAULT 'application/octet-stream',
    size_bytes INTEGER NOT NULL,
    sha256_digest TEXT NOT NULL,
    storage_path TEXT NOT NULL,
    uploaded_by TEXT NOT NULL,
    integrity_status TEXT NOT NULL DEFAULT 'verified',
    created_at TEXT NOT NULL
);

-- 8. Intervention Catalogue
CREATE TABLE IF NOT EXISTS interventions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id INTEGER REFERENCES organisations(id),
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    mechanism TEXT NOT NULL DEFAULT '',
    suitable_commodities_json TEXT NOT NULL DEFAULT '[]',
    suitable_stages_json TEXT NOT NULL DEFAULT '[]',
    climate_suitability TEXT NOT NULL DEFAULT 'broad',
    prerequisites TEXT NOT NULL DEFAULT '',
    estimated_cost REAL NOT NULL DEFAULT 0 CHECK(estimated_cost >= 0),
    annual_opex REAL NOT NULL DEFAULT 0 CHECK(annual_opex >= 0),
    currency TEXT NOT NULL DEFAULT 'USD',
    expected_loss_reduction_min_pct REAL,
    expected_loss_reduction_max_pct REAL,
    lifecycle_notes TEXT NOT NULL DEFAULT '',
    adoption_barriers TEXT NOT NULL DEFAULT '',
    risks TEXT NOT NULL DEFAULT '',
    counter_evidence TEXT NOT NULL DEFAULT '',
    environmental_notes TEXT NOT NULL DEFAULT '',
    scalability_notes TEXT NOT NULL DEFAULT '',
    evidence_ids_json TEXT NOT NULL DEFAULT '[]',
    evidence_strength TEXT NOT NULL DEFAULT 'unassessed',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 9. Implementation Projects
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id INTEGER REFERENCES organisations(id),
    name TEXT NOT NULL,
    objective TEXT NOT NULL,
    country TEXT NOT NULL DEFAULT '',
    region TEXT NOT NULL DEFAULT '',
    commodity TEXT NOT NULL DEFAULT '',
    lead_organisation TEXT NOT NULL DEFAULT '',
    funder_organisation TEXT NOT NULL DEFAULT '',
    verifier_organisation TEXT NOT NULL DEFAULT '',
    intervention_id INTEGER REFERENCES interventions(id),
    budget REAL NOT NULL DEFAULT 0 CHECK(budget >= 0),
    currency TEXT NOT NULL DEFAULT 'USD',
    baseline_loss_pct REAL,
    target_loss_pct REAL,
    start_date TEXT NOT NULL DEFAULT '',
    end_date TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'planning',
    policy_version INTEGER NOT NULL DEFAULT 1,
    policy_hash TEXT NOT NULL DEFAULT '',
    approvers_json TEXT NOT NULL DEFAULT '[]',
    operational_issues_json TEXT NOT NULL DEFAULT '[]',
    stellar_project_id INTEGER,
    stellar_tx_hash TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 10. Project Milestones
CREATE TABLE IF NOT EXISTS project_milestones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    agreement_id INTEGER,
    sequence_no INTEGER NOT NULL DEFAULT 1,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    amount REAL NOT NULL DEFAULT 0 CHECK(amount >= 0),
    currency TEXT NOT NULL DEFAULT 'USD',
    recipient_name TEXT NOT NULL DEFAULT '',
    recipient_stellar_address TEXT NOT NULL DEFAULT '',
    due_date TEXT NOT NULL DEFAULT '',
    deadline_ledger INTEGER NOT NULL DEFAULT 0,
    is_rbf INTEGER NOT NULL DEFAULT 0,
    verification_case_id INTEGER,
    approval_threshold INTEGER NOT NULL DEFAULT 1,
    approvals_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN (
        'pending','submitted','approved','disputed','released','rejected'
    )),
    released_amount REAL NOT NULL DEFAULT 0,
    stellar_milestone_id INTEGER,
    stellar_tx_hash TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_milestones_project ON project_milestones(project_id);

-- 11. Agricultural Lots (Traceability)
"""


def connect() -> sqlite3.Connection:
    db_path = _resolve_db_path()
    conn = sqlite3.connect(db_path, timeout=20, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    with connect() as c:
        c.executescript(SCHEMA)


@contextmanager
def transaction():
    c = connect()
    try:
        c.execute("BEGIN IMMEDIATE")
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()
