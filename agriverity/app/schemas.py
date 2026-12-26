"""Strict Pydantic v2 schemas for every AgriVerity domain."""
from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, model_validator


# ── Identity & Organisations ──────────────────────────────────────────────────

OrgType = Literal[
    "cooperative",
    "ngo",
    "research_institute",
    "funder",
    "verifier",
    "food_processor",
    "storage_operator",
    "logistics",
    "government",
    "insurer",
    "platform",
]

UserRole = Literal[
    "viewer",
    "field_officer",
    "analyst",
    "project_manager",
    "funder",
    "reviewer",
    "admin",
]


class OrganisationIn(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    org_type: OrgType = "cooperative"
    country: str = ""
    region: str = ""
    stellar_treasury_address: str = ""
    accreditation_ref: str = ""


class UserRegisterIn(BaseModel):
    email: str = Field(min_length=5, max_length=160)
    full_name: str = Field(min_length=2, max_length=160)
    password: str = Field(min_length=8, max_length=128)
    role: UserRole = "analyst"
    org_id: Optional[int] = None
    stellar_address: str = ""


class UserLoginIn(BaseModel):
    email: str
    password: str


class UserUpdateIn(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=160)
    role: Optional[UserRole] = None
    org_id: Optional[int] = None
    active: Optional[bool] = None
    stellar_address: Optional[str] = None


# ── Geography & Commodities ───────────────────────────────────────────────────

class GeographyIn(BaseModel):
    country: str = Field(min_length=2)
    iso_code: str = ""
    region: str = ""
    site_name: str = ""
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    climate_zone: str = ""
    agro_ecological_zone: str = ""


class CommodityIn(BaseModel):
    name: str = Field(min_length=2)
    category: str = "grain"
    varieties: list[str] = []
    product_form: str = "raw"
    standard_unit: str = "kg"
    reference_price_usd_per_kg: float = Field(default=0.0, ge=0)
    perishability_class: Literal["low", "medium", "high", "very_high"] = "medium"
    quality_attributes: list[str] = []


# ── Evidence & Claims ─────────────────────────────────────────────────────────

EvidenceClass = Literal[
    "direct_measurement",
    "survey_reported",
    "modelled",
    "literature_derived",
    "expert_assessed",
    "synthetic",
    "independently_verified",
]


class EvidenceIn(BaseModel):
    title: str = Field(min_length=2)
    source_org: str = ""
    authors: str = ""
    publication_date: str = ""
    study_period: str = ""
    dataset_name: str = ""
    doi_or_url: str = ""
    country: str = ""
    commodity: str = ""
    stage: str = ""
    study_design: str = ""
    sample_size: Optional[int] = Field(default=None, ge=0)
    method: str = "not_specified"
    evidence_class: EvidenceClass = "literature_derived"
    findings_summary: str = ""
    limitations: str = ""
    counter_evidence: str = ""
    licence: str = ""
    extraction_confidence: float = Field(default=0.7, ge=0, le=1)
    notes: str = ""


class EvidenceClaimIn(BaseModel):
    claim_text: str = Field(min_length=4)
    metric_name: str = ""
    metric_value: Optional[float] = None
    metric_unit: str = ""
    direction: Literal["reduction", "increase", "neutral", "mixed"] = "neutral"
    context_tags: list[str] = []
    contradicts_claim_id: Optional[int] = None
    confidence: float = Field(default=0.7, ge=0, le=1)


# ── Loss Diagnosis ────────────────────────────────────────────────────────────

class LossAssessmentIn(BaseModel):
    project_id: Optional[int] = None
    lot_id: Optional[int] = None
    commodity: str = Field(min_length=1)
    variety: str = ""
    stage: str = Field(min_length=1)
    country: str = ""
    region: str = ""
    initial_quantity: float = Field(gt=0)
    remaining_quantity: float = Field(ge=0)
    unit: str = "kg"
    quality_grade_before: str = ""
    quality_grade_after: str = ""
    quality_deterioration_notes: str = ""
    estimated_value_loss: float = Field(default=0, ge=0)
    currency: str = "USD"
    stage_duration_hours: Optional[float] = Field(default=None, ge=0)
    food_safety_flags: str = ""
    environmental_notes: str = ""
    method: str = "direct_measurement"
    provenance_class: EvidenceClass = "direct_measurement"
    cause: str = ""
    destination_of_loss: str = ""
    uncertainty_pct: Optional[float] = Field(default=None, ge=0, le=100)
    evidence_ids: list[int] = []
    client_uuid: Optional[str] = None

    @model_validator(mode="after")
    def validate_remaining_not_gt_initial(self):
        if self.remaining_quantity > self.initial_quantity:
            raise ValueError("remaining_quantity cannot exceed initial_quantity")
        return self


# ── Interventions & Decision Intelligence ─────────────────────────────────────

class InterventionIn(BaseModel):
    name: str = Field(min_length=2)
    category: str = Field(min_length=2)
    mechanism: str = ""
    suitable_commodities: list[str] = []
    suitable_stages: list[str] = []
    climate_suitability: str = "broad"
    prerequisites: str = ""
    estimated_cost: float = Field(default=0, ge=0)
    annual_opex: float = Field(default=0, ge=0)
    currency: str = "USD"
    expected_loss_reduction_min_pct: Optional[float] = Field(default=None, ge=0, le=100)
    expected_loss_reduction_max_pct: Optional[float] = Field(default=None, ge=0, le=100)
    lifecycle_notes: str = ""
    adoption_barriers: str = ""
    risks: str = ""
    counter_evidence: str = ""
    environmental_notes: str = ""
    scalability_notes: str = ""
    evidence_ids: list[int] = []
    evidence_strength: Literal[
        "strong", "moderate", "limited", "conflicting", "requires_contextual_review", "unassessed"
    ] = "unassessed"


class RecommendationQueryIn(BaseModel):
    commodity: str
    stage: str = ""
    country: str = ""
    climate: str = ""
    budget_limit: Optional[float] = Field(default=None, ge=0)
    baseline_volume_kg: float = Field(default=10_000, gt=0)
    baseline_loss_pct: float = Field(default=15.0, ge=0, le=100)
    price_per_kg: float = Field(default=0.45, ge=0)


# ── Projects & Milestones ─────────────────────────────────────────────────────

class MilestoneIn(BaseModel):
    sequence_no: int = Field(default=1, ge=1)
    title: str = Field(min_length=2)
    description: str = ""
    amount: float = Field(default=0, ge=0)
    currency: str = "USD"
    recipient_name: str = ""
    recipient_stellar_address: str = ""
    due_date: str = ""
    deadline_ledger: int = 0
    is_rbf: bool = False
    verification_case_id: Optional[int] = None
    approval_threshold: int = Field(default=1, ge=1)
    agreement_id: Optional[int] = None


class ProjectIn(BaseModel):
    name: str = Field(min_length=2)
    objective: str = Field(min_length=2)
    country: str = ""
    region: str = ""
    commodity: str = ""
    lead_organisation: str = ""
    funder_organisation: str = ""
    verifier_organisation: str = ""
    intervention_id: Optional[int] = None
    budget: float = Field(default=0, ge=0)
    currency: str = "USD"
    baseline_loss_pct: Optional[float] = Field(default=None, ge=0, le=100)
    target_loss_pct: Optional[float] = Field(default=None, ge=0, le=100)
    start_date: str = ""
    end_date: str = ""
    status: str = "planning"
    approvers: list[str] = []
    milestones: list[dict[str, Any]] = []


class ProjectStatusUpdateIn(BaseModel):
    status: Literal["planning", "active", "paused", "completed", "cancelled", "illustrative_demo"]
    notes: str = ""


class OperationalIssueIn(BaseModel):
    severity: Literal["low", "medium", "high", "critical"] = "medium"
    summary: str = Field(min_length=3)
    mitigation: str = ""


class MilestoneApproveIn(BaseModel):
    approver: str = ""
    rationale: str = ""


class MilestoneDisputeIn(BaseModel):
    reason: str = Field(min_length=3)


class MilestoneResolveDisputeIn(BaseModel):
    clear_dispute: bool = True
    resolution_notes: str = Field(min_length=4)


# ── Traceability & GS1 EPCIS 2.0 ──────────────────────────────────────────────

class LotIn(BaseModel):
    code: str = Field(min_length=2)
    commodity: str = Field(min_length=1)
    variety: str = ""
    quantity: float = Field(gt=0)
    unit: str = "kg"
    origin: str = ""
    current_location: str = ""
    owner: str = ""
    quality_grade: str = "A"
    project_id: Optional[int] = None


class EventIn(BaseModel):
    event_type: str = Field(min_length=2)
    occurred_at: str = ""
    location: str = ""
    quantity: Optional[float] = Field(default=None, ge=0)
    unit: str = ""
    actor: str = ""
    notes: str = ""
    evidence_ids: list[int] = []
    sensor_snapshot: dict[str, Any] = {}


class EpcisImportIn(BaseModel):
    epcis_document: dict[str, Any]


# ── Sensors & Observations (OGC SensorThings API 2.0) ────────────────────────

class SensorDeviceIn(BaseModel):
    device_uid: str = Field(min_length=2)
    name: str = Field(min_length=2)
    device_type: Literal["manual", "iot_sensor", "laboratory_instrument"] = "iot_sensor"
    observed_property: str
    unit: str
    location: str = ""
    project_id: Optional[int] = None
    lot_id: Optional[int] = None
    calibration_ref: str = ""
    calibrated_at: str = ""
    min_valid_value: Optional[float] = None
    max_valid_value: Optional[float] = None


class ObservationIn(BaseModel):
    subject: str = Field(min_length=1)
    property: str = Field(min_length=1)
    value: float
    unit: str = Field(min_length=1)
    method: str = "manual"
    instrument: str = ""
    observed_at: str = ""
    location: str = ""
    observer: str = ""
    device_id: Optional[int] = None
    lot_id: Optional[int] = None
    project_id: Optional[int] = None
    uncertainty: Optional[float] = Field(default=None, ge=0)
    calibration_ref: str = ""
    quality_status: str = "unreviewed"
    client_uuid: Optional[str] = None


class SensorThingsObservationIn(BaseModel):
    device_uid: str
    phenomenonTime: str = ""
    result: float
    resultQuality: str = "unreviewed"
    parameters: dict[str, Any] = {}


class ObservationReviewIn(BaseModel):
    quality_status: Literal["valid", "flagged_anomaly", "rejected", "unreviewed"]
    notes: str = ""


# ── Impact Evaluation & Economics ─────────────────────────────────────────────

EvalDesign = Literal[
    "before_after_descriptive",
    "matched_comparison",
    "difference_in_differences",
    "randomised_evaluation",
    "repeated_measures",
]


class EvaluationIn(BaseModel):
    project_id: int
    indicator: str = Field(min_length=2)
    baseline_value: float
    followup_value: float
    control_baseline_value: Optional[float] = None
    control_followup_value: Optional[float] = None
    unit: str = "%"
    design: EvalDesign = "before_after_descriptive"
    sample_size: Optional[int] = Field(default=None, ge=1)
    comparison_group: Optional[str] = None
    uncertainty_pct: Optional[float] = Field(default=None, ge=0, le=100)
    additional_saleable_qty_kg: float = Field(default=0.0, ge=0)
    realized_price_per_kg: float = Field(default=0.0, ge=0)
    intervention_capex: float = Field(default=0.0, ge=0)
    annual_opex: float = Field(default=0.0, ge=0)
    environmental_co2e_saved_kg: float = Field(default=0.0, ge=0)
    environmental_water_saved_l: float = Field(default=0.0, ge=0)
    confounding_factors: str = ""
    notes: str = ""


# ── Independent Verification, Disputes & Appeals ──────────────────────────────

class VerificationIn(BaseModel):
    project_id: Optional[int] = None
    subject_type: str = Field(min_length=2)
    subject_id: int
    commitment_id: Optional[int] = None
    requested_by: str = ""
    requested_by_org: str = ""
    reviewer: str = ""
    reviewer_org: str = ""
    standard: str = "AgriVerity-Assurance-V1"
    evidence_ids: list[int] = []
    checklist: list[dict[str, Any]] = []
    baseline_loss_bps: int = Field(default=0, ge=0, le=10000)
    achieved_loss_bps: int = Field(default=0, ge=0, le=10000)
    notes: str = ""


class DecisionIn(BaseModel):
    decision: Literal["approved", "rejected", "needs_more_evidence", "disputed"]
    reviewer: str = Field(min_length=2)
    reviewer_org: str = ""
    rationale: str = Field(min_length=4)


class DisputeIn(BaseModel):
    challenger: str = Field(min_length=2)
    reason: str = Field(min_length=5)


class DisputeResolutionIn(BaseModel):
    final_decision: Literal["approved", "rejected", "needs_more_evidence"]
    resolver: str = Field(min_length=2)
    resolution_notes: str = Field(min_length=5)


# ── Finance, Escrow, Cooperative Pools, Batch Payouts, Conditional Finance ───

class FundingAgreementIn(BaseModel):
    project_id: int
    title: str = Field(min_length=2)
    funder_name: str = ""
    funder_stellar_address: str = ""
    implementer_name: str = ""
    implementer_stellar_address: str = ""
    asset_code: str = "USDC"
    asset_issuer_or_sac: str = ""
    total_budget: float = Field(gt=0)
    approval_threshold: int = Field(default=1, ge=1)
    deadline_ledger: int = Field(default=0, ge=0)
    rbf_enabled: bool = False
    rbf_min_reduction_bps: int = Field(default=0, ge=0, le=10000)
    rbf_full_reduction_bps: int = Field(default=0, ge=0, le=10000)
    is_cooperative_pool: bool = False


class AgreementFundIn(BaseModel):
    contributor_name: str = Field(min_length=2)
    contributor_stellar_address: str = ""
    amount: float = Field(gt=0)
    external_reference: str = ""
    stellar_tx_hash: str = ""


class FundingIn(BaseModel):
    project_id: int
    agreement_id: Optional[int] = None
    milestone_id: Optional[int] = None
    transaction_type: Literal[
        "commitment",
        "receipt",
        "deposit",
        "escrow_lock",
        "disbursement",
        "rbf_payout",
        "supplier_payout",
        "farmer_payout",
        "verifier_fee",
        "refund",
        "fee",
        "adjustment",
    ]
    amount: float = Field(gt=0)
    currency: str = "USD"
    settlement_asset: str = "USDC"
    fx_rate: float = Field(default=1.0, gt=0)
    fx_quote_ref: str = ""
    provider_fee: float = Field(default=0.0, ge=0)
    network_fee: float = Field(default=0.0, ge=0)
    payer: str = ""
    payee: str = ""
    payee_stellar_address: str = ""
    provider: str = "stellar_soroban"
    anchor_domain: str = ""
    external_reference: str = ""
    stellar_tx_hash: str = ""
    status: str = "recorded"
    notes: str = ""


class BatchPayoutItem(BaseModel):
    recipient_name: str = Field(min_length=2)
    recipient_role: str = "farmer"
    stellar_address: str = ""
    amount: float = Field(gt=0)


class BatchPayoutIn(BaseModel):
    agreement_id: int
    currency: str = "USD"
    settlement_asset: str = "USDC"
    notes: str = ""
    items: list[BatchPayoutItem] = Field(min_length=1)


class ReversalIn(BaseModel):
    reason: str = Field(min_length=4)


class WarehouseReceiptIn(BaseModel):
    lot_id: int
    receipt_number: str = Field(min_length=2)
    custodian_name: str = Field(min_length=2)
    custodian_licence: str = ""
    stored_quantity: float = Field(gt=0)
    unit: str = "kg"
    quality_grade: str = "A"
    lien_holder: str = ""
    insured: bool = False
    legal_enforceability_verified: bool = False


class InsuranceClaimIn(BaseModel):
    project_id: Optional[int] = None
    policy_reference: str = Field(min_length=2)
    insurer_name: str = Field(min_length=2)
    event_description: str = Field(min_length=5)
    claimed_loss_amount: float = Field(gt=0)
    currency: str = "USD"
    evidence_ids: list[int] = []


class InsuranceClaimDecisionIn(BaseModel):
    assessor_status: Literal["approved_by_insurer", "rejected_by_insurer", "needs_inspection"]
    approved_payout_amount: float = Field(default=0.0, ge=0)
    notes: str = ""


# ── Offline Sync & Conflict Resolution ────────────────────────────────────────

class OfflineSyncOperation(BaseModel):
    client_uuid: str = Field(min_length=4)
    entity_type: Literal["loss_assessment", "observation", "lot_event"]
    client_timestamp: str = ""
    payload: dict[str, Any]


class OfflineSyncBatchIn(BaseModel):
    device_id: str = "pwa-client"
    operations: list[OfflineSyncOperation] = Field(min_length=1)


class ConflictResolveIn(BaseModel):
    resolution: Literal["kept_existing", "accepted_incoming", "merged_both"]
    notes: str = ""


# ── AI Research & Decision Assistant ──────────────────────────────────────────

class AiQueryIn(BaseModel):
    question: str = Field(min_length=3)
    commodity: str = ""
    stage: str = ""
    country: str = ""


# ── Stellar / Soroban Operations ──────────────────────────────────────────────

class StellarWalletIn(BaseModel):
    label: str = Field(min_length=2)
    account_type: Literal[
        "beneficiary",
        "cooperative_treasury",
        "implementer",
        "funder",
        "verifier",
        "operational",
        "contract_account",
    ]
    public_key: str = Field(min_length=56, max_length=56)
    network: str = "testnet"
    multisig_threshold: int = Field(default=1, ge=1)
    signers: list[str] = []
    sponsored: bool = False


class CommitmentCreateIn(BaseModel):
    subject_type: Literal["evidence", "project", "evaluation", "verification", "lot", "funding_agreement"]
    subject_id: int
    submit_to_chain: bool = False


class AnchorQuoteIn(BaseModel):
    domain: str
    sell_asset: str = "USDC"
    buy_asset: str = "KES"
    amount: float = Field(gt=0)


class EvidenceBulkImportIn(BaseModel):
    records: list[dict[str, Any]] = Field(min_length=1)
    require_licence: bool = True


class ProjectPolicyUpdateIn(BaseModel):
    budget: Optional[float] = Field(default=None, ge=0)
    target_loss_pct: Optional[float] = Field(default=None, ge=0, le=100)
    notes: str = ""


class IssueResolveIn(BaseModel):
    resolution: str = Field(min_length=3)


class ChecklistUpdateIn(BaseModel):
    checklist: list[dict[str, Any]]


class AgreementCancelIn(BaseModel):
    reason: str = Field(min_length=4)


class WebhookIn(BaseModel):
    name: str = Field(min_length=2)
    target_url: str = Field(min_length=8)
    event_types: list[str] = ["*"]
