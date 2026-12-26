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
CREATE TABLE IF NOT EXISTS agricultural_lots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id INTEGER REFERENCES organisations(id),
    project_id INTEGER REFERENCES projects(id),
    code TEXT NOT NULL UNIQUE,
    commodity TEXT NOT NULL,
    variety TEXT NOT NULL DEFAULT '',
    quantity REAL NOT NULL CHECK(quantity > 0),
    current_quantity REAL NOT NULL CHECK(current_quantity >= 0),
    unit TEXT NOT NULL DEFAULT 'kg',
    origin TEXT NOT NULL DEFAULT '',
    current_location TEXT NOT NULL DEFAULT '',
    owner TEXT NOT NULL DEFAULT '',
    quality_grade TEXT NOT NULL DEFAULT 'A',
    status TEXT NOT NULL DEFAULT 'active',
    qr_payload TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 12. Supply-Chain Events (GS1 EPCIS 2.0 Interoperable)
CREATE TABLE IF NOT EXISTS supply_chain_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lot_id INTEGER NOT NULL REFERENCES agricultural_lots(id) ON DELETE CASCADE,
    event_type TEXT NOT NULL,
    epcis_biz_step TEXT NOT NULL DEFAULT 'urn:epcglobal:cbv:bizstep:inspecting',
    epcis_disposition TEXT NOT NULL DEFAULT 'urn:epcglobal:cbv:disp:in_progress',
    occurred_at TEXT NOT NULL,
    location TEXT NOT NULL DEFAULT '',
    quantity REAL,
    unit TEXT NOT NULL DEFAULT '',
    actor TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    evidence_ids_json TEXT NOT NULL DEFAULT '[]',
    sensor_snapshot_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_lot ON supply_chain_events(lot_id);

-- 13. Multi-Dimensional Loss Assessments
CREATE TABLE IF NOT EXISTS loss_assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id INTEGER REFERENCES organisations(id),
    project_id INTEGER REFERENCES projects(id),
    lot_id INTEGER REFERENCES agricultural_lots(id),
    commodity TEXT NOT NULL,
    variety TEXT NOT NULL DEFAULT '',
    stage TEXT NOT NULL,
    country TEXT NOT NULL DEFAULT '',
    region TEXT NOT NULL DEFAULT '',
    initial_quantity REAL NOT NULL CHECK(initial_quantity > 0),
    remaining_quantity REAL NOT NULL CHECK(remaining_quantity >= 0),
    unit TEXT NOT NULL DEFAULT 'kg',
    physical_loss_qty REAL NOT NULL,
    physical_loss_pct REAL NOT NULL,
    quality_grade_before TEXT NOT NULL DEFAULT '',
    quality_grade_after TEXT NOT NULL DEFAULT '',
    quality_deterioration_notes TEXT NOT NULL DEFAULT '',
    estimated_value_loss REAL NOT NULL DEFAULT 0 CHECK(estimated_value_loss >= 0),
    currency TEXT NOT NULL DEFAULT 'USD',
    stage_duration_hours REAL,
    food_safety_flags TEXT NOT NULL DEFAULT '',
    environmental_notes TEXT NOT NULL DEFAULT '',
    method TEXT NOT NULL DEFAULT 'direct_measurement',
    provenance_class TEXT NOT NULL DEFAULT 'direct_measurement',
    cause TEXT NOT NULL DEFAULT '',
    destination_of_loss TEXT NOT NULL DEFAULT '',
    uncertainty_pct REAL,
    evidence_ids_json TEXT NOT NULL DEFAULT '[]',
    client_uuid TEXT UNIQUE,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_loss_commodity_stage ON loss_assessments(commodity, stage);

-- 14. Sensor Devices (OGC SensorThings API 2.0 Things/Datastreams)
CREATE TABLE IF NOT EXISTS sensor_devices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id INTEGER REFERENCES organisations(id),
    project_id INTEGER REFERENCES projects(id),
    lot_id INTEGER REFERENCES agricultural_lots(id),
    device_uid TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    device_type TEXT NOT NULL DEFAULT 'iot_sensor',
    observed_property TEXT NOT NULL,
    unit TEXT NOT NULL,
    location TEXT NOT NULL DEFAULT '',
    calibration_ref TEXT NOT NULL DEFAULT '',
    calibrated_at TEXT NOT NULL DEFAULT '',
    min_valid_value REAL,
    max_valid_value REAL,
    status TEXT NOT NULL DEFAULT 'active',
    created_at TEXT NOT NULL
);

-- 15. Observations (Manual, Lab & Sensor)
CREATE TABLE IF NOT EXISTS observations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id INTEGER REFERENCES organisations(id),
    device_id INTEGER REFERENCES sensor_devices(id),
    lot_id INTEGER REFERENCES agricultural_lots(id),
    project_id INTEGER REFERENCES projects(id),
    subject TEXT NOT NULL,
    property TEXT NOT NULL,
    value REAL NOT NULL,
    unit TEXT NOT NULL,
    normalized_value REAL,
    normalized_unit TEXT NOT NULL DEFAULT '',
    method TEXT NOT NULL DEFAULT 'manual',
    instrument TEXT NOT NULL DEFAULT '',
    observed_at TEXT NOT NULL,
    location TEXT NOT NULL DEFAULT '',
    observer TEXT NOT NULL DEFAULT '',
    uncertainty REAL,
    calibration_ref TEXT NOT NULL DEFAULT '',
    quality_status TEXT NOT NULL DEFAULT 'unreviewed',
    anomaly_reason TEXT NOT NULL DEFAULT '',
    client_uuid TEXT UNIQUE,
    sync_version INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_obs_project ON observations(project_id);

-- 16. Impact Evaluations & Economic/Environmental Models
CREATE TABLE IF NOT EXISTS evaluations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id INTEGER REFERENCES organisations(id),
    project_id INTEGER NOT NULL REFERENCES projects(id),
    indicator TEXT NOT NULL,
    unit TEXT NOT NULL DEFAULT '%',
    design TEXT NOT NULL DEFAULT 'before_after_descriptive',
    baseline_value REAL NOT NULL,
    followup_value REAL NOT NULL,
    control_baseline_value REAL,
    control_followup_value REAL,
    absolute_change REAL NOT NULL,
    relative_change_pct REAL,
    did_effect REAL,
    sample_size INTEGER,
    comparison_group TEXT,
    uncertainty_pct REAL,
    ci_low REAL,
    ci_high REAL,
    additional_saleable_qty_kg REAL NOT NULL DEFAULT 0,
    realized_price_per_kg REAL NOT NULL DEFAULT 0,
    revenue_recovered REAL NOT NULL DEFAULT 0,
    intervention_capex REAL NOT NULL DEFAULT 0,
    annual_opex REAL NOT NULL DEFAULT 0,
    net_economic_benefit REAL NOT NULL DEFAULT 0,
    roi_pct REAL,
    payback_months REAL,
    sensitivity_json TEXT NOT NULL DEFAULT '{}',
    environmental_co2e_saved_kg REAL NOT NULL DEFAULT 0,
    environmental_water_saved_l REAL NOT NULL DEFAULT 0,
    confounding_factors TEXT NOT NULL DEFAULT '',
    interpretation TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 17. Verification Cases & Decisions (Assurance, Disputes, Appeals)
CREATE TABLE IF NOT EXISTS verification_cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id INTEGER REFERENCES organisations(id),
    project_id INTEGER REFERENCES projects(id),
    subject_type TEXT NOT NULL,
    subject_id INTEGER NOT NULL,
    commitment_id INTEGER,
    requested_by TEXT NOT NULL DEFAULT '',
    requested_by_org TEXT NOT NULL DEFAULT '',
    reviewer TEXT NOT NULL DEFAULT '',
    reviewer_org TEXT NOT NULL DEFAULT '',
    standard TEXT NOT NULL DEFAULT 'AgriVerity-V1',
    evidence_ids_json TEXT NOT NULL DEFAULT '[]',
    checklist_json TEXT NOT NULL DEFAULT '[]',
    baseline_loss_bps INTEGER NOT NULL DEFAULT 0,
    achieved_loss_bps INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN (
        'pending','in_review','approved','rejected','needs_more_evidence','disputed','appealed'
    )),
    notes TEXT NOT NULL DEFAULT '',
    stellar_case_id INTEGER,
    stellar_tx_hash TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS verification_decisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id INTEGER NOT NULL REFERENCES verification_cases(id) ON DELETE CASCADE,
    action_type TEXT NOT NULL DEFAULT 'review_decision',
    decision TEXT NOT NULL,
    reviewer TEXT NOT NULL,
    reviewer_org TEXT NOT NULL DEFAULT '',
    rationale TEXT NOT NULL,
    rationale_hash TEXT NOT NULL,
    stellar_tx_hash TEXT NOT NULL DEFAULT '',
    decided_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_ver_dec_case ON verification_decisions(case_id);

-- 18. Stellar Funding Agreements, Escrow, RBF & Cooperative Pools
CREATE TABLE IF NOT EXISTS funding_agreements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id INTEGER REFERENCES organisations(id),
    project_id INTEGER NOT NULL REFERENCES projects(id),
    title TEXT NOT NULL,
    funder_name TEXT NOT NULL DEFAULT '',
    funder_stellar_address TEXT NOT NULL DEFAULT '',
    implementer_name TEXT NOT NULL DEFAULT '',
    implementer_stellar_address TEXT NOT NULL DEFAULT '',
    asset_code TEXT NOT NULL DEFAULT 'USDC',
    asset_issuer_or_sac TEXT NOT NULL DEFAULT '',
    total_budget REAL NOT NULL CHECK(total_budget > 0),
    funded_amount REAL NOT NULL DEFAULT 0,
    released_amount REAL NOT NULL DEFAULT 0,
    refunded_amount REAL NOT NULL DEFAULT 0,
    approval_threshold INTEGER NOT NULL DEFAULT 1,
    deadline_ledger INTEGER NOT NULL DEFAULT 0,
    rbf_enabled INTEGER NOT NULL DEFAULT 0,
    rbf_min_reduction_bps INTEGER NOT NULL DEFAULT 0,
    rbf_full_reduction_bps INTEGER NOT NULL DEFAULT 0,
    is_cooperative_pool INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'draft',
    stellar_agreement_id INTEGER,
    stellar_contract_id TEXT NOT NULL DEFAULT '',
    stellar_tx_hash TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pool_contributions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agreement_id INTEGER NOT NULL REFERENCES funding_agreements(id) ON DELETE CASCADE,
    contributor_name TEXT NOT NULL,
    contributor_stellar_address TEXT NOT NULL DEFAULT '',
    amount REAL NOT NULL CHECK(amount > 0),
    asset_code TEXT NOT NULL DEFAULT 'USDC',
    refunded_amount REAL NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'confirmed',
    stellar_tx_hash TEXT NOT NULL DEFAULT '',
    contributed_at TEXT NOT NULL
);

-- 19. Funding Transactions & Double-Entry Accounting Ledger
CREATE TABLE IF NOT EXISTS funding_transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id INTEGER REFERENCES organisations(id),
    project_id INTEGER NOT NULL REFERENCES projects(id),
    agreement_id INTEGER REFERENCES funding_agreements(id),
    milestone_id INTEGER REFERENCES project_milestones(id),
    transaction_type TEXT NOT NULL,
    amount REAL NOT NULL CHECK(amount > 0),
    currency TEXT NOT NULL DEFAULT 'USD',
    settlement_asset TEXT NOT NULL DEFAULT 'USDC',
    fx_rate REAL NOT NULL DEFAULT 1.0,
    fx_quote_ref TEXT NOT NULL DEFAULT '',
    provider_fee REAL NOT NULL DEFAULT 0,
    network_fee REAL NOT NULL DEFAULT 0,
    net_settlement_amount REAL NOT NULL DEFAULT 0,
    payer TEXT NOT NULL DEFAULT '',
    payee TEXT NOT NULL DEFAULT '',
    payee_stellar_address TEXT NOT NULL DEFAULT '',
    provider TEXT NOT NULL DEFAULT 'stellar_soroban',
    anchor_domain TEXT NOT NULL DEFAULT '',
    external_reference TEXT NOT NULL DEFAULT '',
    stellar_tx_hash TEXT NOT NULL DEFAULT '',
    journal_id TEXT NOT NULL,
    reversal_of_id INTEGER REFERENCES funding_transactions(id),
    reconciliation_status TEXT NOT NULL DEFAULT 'unreconciled',
    status TEXT NOT NULL DEFAULT 'recorded',
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ledger_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    journal_id TEXT NOT NULL,
    project_id INTEGER,
    account_code TEXT NOT NULL,
    direction TEXT NOT NULL CHECK(direction IN ('debit','credit')),
    amount REAL NOT NULL CHECK(amount >= 0),
    currency TEXT NOT NULL,
    description TEXT NOT NULL,
    reference TEXT,
    stellar_tx_hash TEXT NOT NULL DEFAULT '',
    reversal_of_journal_id TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_ledger_journal ON ledger_entries(journal_id);
CREATE INDEX IF NOT EXISTS idx_ledger_project ON ledger_entries(project_id);

-- 20. Cryptographic Evidence & Approval Chain Commitments
CREATE TABLE IF NOT EXISTS chain_commitments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id INTEGER REFERENCES organisations(id),
    project_id INTEGER,
    subject_type TEXT NOT NULL,
    subject_id INTEGER NOT NULL,
    schema_version INTEGER NOT NULL DEFAULT 1,
    algorithm TEXT NOT NULL DEFAULT 'sha256',
    digest TEXT NOT NULL,
    manifest_json TEXT NOT NULL,
    chain_network TEXT NOT NULL DEFAULT 'testnet',
    contract_id TEXT NOT NULL DEFAULT '',
    on_chain_id INTEGER,
    tx_hash TEXT NOT NULL DEFAULT '',
    ledger_sequence INTEGER,
    chain_status TEXT NOT NULL DEFAULT 'local_only',
    error_detail TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_commitments_digest ON chain_commitments(digest);

-- 21. Stellar Wallets, Asset Registry, Anchor Capabilities & Event Indexer
CREATE TABLE IF NOT EXISTS stellar_wallets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id INTEGER REFERENCES organisations(id),
    user_id INTEGER REFERENCES users(id),
    label TEXT NOT NULL,
    account_type TEXT NOT NULL,
    public_key TEXT NOT NULL UNIQUE,
    network TEXT NOT NULL DEFAULT 'testnet',
    multisig_threshold INTEGER NOT NULL DEFAULT 1,
    signers_json TEXT NOT NULL DEFAULT '[]',
    sponsored INTEGER NOT NULL DEFAULT 0,
    verified_on_chain INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS stellar_assets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    network TEXT NOT NULL DEFAULT 'testnet',
    asset_code TEXT NOT NULL,
    asset_type TEXT NOT NULL,
    issuer_or_sac TEXT NOT NULL,
    decimals INTEGER NOT NULL DEFAULT 7,
    trustline_required INTEGER NOT NULL DEFAULT 1,
    compliance_status TEXT NOT NULL DEFAULT 'eligible_testnet',
    risk_warning TEXT NOT NULL DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1,
    UNIQUE(network, asset_code, issuer_or_sac)
);

CREATE TABLE IF NOT EXISTS anchor_capabilities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    provider_name TEXT NOT NULL,
    domain TEXT NOT NULL UNIQUE,
    country TEXT NOT NULL,
    supported_assets_json TEXT NOT NULL DEFAULT '[]',
    supported_seps_json TEXT NOT NULL DEFAULT '[]',
    directions_json TEXT NOT NULL DEFAULT '[]',
    payment_rails_json TEXT NOT NULL DEFAULT '[]',
    kyc_requirement TEXT NOT NULL DEFAULT 'SEP-12 required',
    fee_schedule TEXT NOT NULL DEFAULT '',
    operational_status TEXT NOT NULL DEFAULT 'sandbox_reference_only',
    notes TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS indexed_chain_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    network TEXT NOT NULL DEFAULT 'testnet',
    contract_id TEXT NOT NULL,
    event_topic TEXT NOT NULL,
    tx_hash TEXT NOT NULL,
    ledger_sequence INTEGER NOT NULL,
    payload_json TEXT NOT NULL,
    reconciled INTEGER NOT NULL DEFAULT 0,
    indexed_at TEXT NOT NULL,
    UNIQUE(tx_hash, event_topic, ledger_sequence)
);

-- 22. Conditional Agricultural Finance: Warehouse Receipts & Insurance Claims
CREATE TABLE IF NOT EXISTS warehouse_receipts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id INTEGER REFERENCES organisations(id),
    lot_id INTEGER NOT NULL REFERENCES agricultural_lots(id),
    receipt_number TEXT NOT NULL UNIQUE,
    custodian_name TEXT NOT NULL,
    custodian_licence TEXT NOT NULL DEFAULT '',
    stored_quantity REAL NOT NULL CHECK(stored_quantity > 0),
    unit TEXT NOT NULL DEFAULT 'kg',
    quality_grade TEXT NOT NULL DEFAULT 'A',
    lien_holder TEXT NOT NULL DEFAULT '',
    insured INTEGER NOT NULL DEFAULT 0,
    legal_enforceability_status TEXT NOT NULL DEFAULT 'custody_verification_required',
    tokenisation_enabled INTEGER NOT NULL DEFAULT 0,
    commitment_digest TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS insurance_claims (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id INTEGER REFERENCES organisations(id),
    project_id INTEGER REFERENCES projects(id),
    policy_reference TEXT NOT NULL,
    insurer_name TEXT NOT NULL,
    event_description TEXT NOT NULL,
    claimed_loss_amount REAL NOT NULL CHECK(claimed_loss_amount > 0),
    currency TEXT NOT NULL DEFAULT 'USD',
    evidence_ids_json TEXT NOT NULL DEFAULT '[]',
    assessor_status TEXT NOT NULL DEFAULT 'pending_insurer_review',
    approved_payout_amount REAL NOT NULL DEFAULT 0,
    stellar_tx_hash TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 23. Offline Sync Conflicts, Reliable Outbox, Audit Log & Idempotency
CREATE TABLE IF NOT EXISTS sync_conflicts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_uuid TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    existing_record_id INTEGER,
    existing_payload_json TEXT NOT NULL,
    incoming_payload_json TEXT NOT NULL,
    conflict_reason TEXT NOT NULL,
    resolution_status TEXT NOT NULL DEFAULT 'open' CHECK(resolution_status IN (
        'open','kept_existing','accepted_incoming','merged_both'
    )),
    resolved_by TEXT NOT NULL DEFAULT '',
    resolution_notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    resolved_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS domain_events_outbox (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,
    aggregate_type TEXT NOT NULL,
    aggregate_id INTEGER,
    payload_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    attempts INTEGER NOT NULL DEFAULT 0,
    last_error TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    processed_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor TEXT NOT NULL,
    actor_role TEXT NOT NULL DEFAULT '',
    org_id INTEGER,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id INTEGER,
    detail TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audit_entity ON audit_log(entity_type, entity_id);

CREATE TABLE IF NOT EXISTS idempotency (
    key TEXT PRIMARY KEY,
    method TEXT NOT NULL DEFAULT 'POST',
    path TEXT NOT NULL DEFAULT '',
    status_code INTEGER NOT NULL DEFAULT 200,
    response TEXT NOT NULL,
    created_at TEXT NOT NULL
);

-- 24. Webhook Subscriptions & Operational Backups
CREATE TABLE IF NOT EXISTS webhooks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id INTEGER REFERENCES organisations(id),
    name TEXT NOT NULL,
    target_url TEXT NOT NULL,
    event_types_json TEXT NOT NULL DEFAULT '["*"]',
    signing_secret TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1,
    delivery_count INTEGER NOT NULL DEFAULT 0,
    last_delivery_at TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS db_backups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    file_path TEXT NOT NULL,
    size_bytes INTEGER NOT NULL,
    sha256_digest TEXT NOT NULL,
    integrity_check TEXT NOT NULL DEFAULT 'ok',
    created_by TEXT NOT NULL,
    created_at TEXT NOT NULL
);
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
