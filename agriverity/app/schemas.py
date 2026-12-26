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


