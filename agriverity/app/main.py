"""AgriVerity FastAPI Application — Global Agricultural Loss Intelligence,
Intervention Management, Verification & Stellar/Soroban Impact Finance Platform.
"""
from __future__ import annotations

from contextlib import asynccontextmanager
import json
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, File, Header, HTTPException, Query, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import schemas
from .config import get_settings
from .db import init_db
from .domains import (
    ai_assistant,
    analytics,
    common,
    evaluation,
    evidence,
    finance,
    identity,
    interventions,
    loss_diagnosis,
    observations,
    offline_sync,
    projects,
    reference,
    traceability,
    verification,
    webhooks_and_ops,
)
from .integrations import stellar
from .security import (
    SecurityAndRateLimitMiddleware,
    check_idempotency,
    current_actor,
    require_roles,
    store_idempotency,
)

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    stellar.seed_default_assets_and_anchors()
    yield


settings = get_settings()
app = FastAPI(
    title="AgriVerity API",
    version=settings.app_version,
    description=(
        "Global Agricultural Loss Intelligence, Intervention Decision Support, "
        "GS1 EPCIS 2.0 Traceability, OGC SensorThings 2.0 Observations, Impact Evaluation, "
        "Independent Verification, and Stellar/Soroban Results-Based Financing Platform."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(
    SecurityAndRateLimitMiddleware,
    rate_limit_per_minute=settings.rate_limit_per_minute,
)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# ── Frontend PWA & Health Endpoints ───────────────────────────────────────────

@app.get("/", include_in_schema=False)
def home():
    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    try:
        boot_payload = {
            "overview": public_overview(),
            "organisations": public_organisations(),
        }
        safe_json = json.dumps(boot_payload, default=str).replace("</", "<\\/")
        boot_tag = f'<script type="application/json" id="av-boot-data">{safe_json}</script>\n'
        html = html.replace('<script src="/static/charts.js">', boot_tag + '  <script src="/static/charts.js">')
    except Exception:
        pass
    return HTMLResponse(html)


@app.get("/manifest.json", include_in_schema=False)
def pwa_manifest():
    return FileResponse(STATIC_DIR / "manifest.json", media_type="application/manifest+json")


@app.get("/sw.js", include_in_schema=False)
def service_worker():
    return FileResponse(STATIC_DIR / "sw.js", media_type="application/javascript")


@app.get("/health", tags=["System"])
def health():
    s = get_settings()
    return {
        "status": "ok",
        "application": s.app_name,
        "version": s.app_version,
        "environment": s.environment,
        "database": "sqlite",
        "auth_enabled": s.auth_enabled,
        "stellar_network": s.stellar_network,
    }


# ── Identity, Auth & Organisations ────────────────────────────────────────────

@app.post("/api/auth/register", tags=["Identity & Auth"])
def auth_register(payload: schemas.UserRegisterIn):
    return identity.register_user(payload.model_dump())


@app.post("/api/auth/login", tags=["Identity & Auth"])
def auth_login(payload: schemas.UserLoginIn):
    return identity.authenticate_user(payload.email, payload.password)


@app.post("/api/auth/logout", tags=["Identity & Auth"])
def auth_logout(user=Depends(current_actor)):
    return identity.logout_user(user)


@app.get("/api/auth/me", tags=["Identity & Auth"])
def auth_me(user=Depends(current_actor)):
    org = identity.get_organisation(user["org_id"]) if user.get("org_id") else None
    perms = identity.role_permission_matrix()["matrix"].get(user["role"], [])
    return {
        **user,
        "organisation_name": org["name"] if org else "Independent Workspace",
        "organisation_type": org["org_type"] if org else "",
        "permissions": perms,
    }


@app.get("/api/auth/roles", tags=["Identity & Auth"])
def auth_roles():
    return identity.role_permission_matrix()


@app.get("/api/organisations", tags=["Identity & Auth"])
def orgs_list(user=Depends(current_actor)):
    return identity.list_organisations()


@app.post("/api/organisations", tags=["Identity & Auth"])
def orgs_create(payload: schemas.OrganisationIn, user=Depends(current_actor)):
    return identity.create_organisation(payload.model_dump(), user)


@app.get("/api/users", tags=["Identity & Auth"])
def users_list(org_id: Optional[int] = None, user=Depends(current_actor)):
    return identity.list_users(org_id=org_id)


@app.patch("/api/users/{user_id}", tags=["Identity & Auth"])
def user_update(
    user_id: int,
    payload: schemas.UserUpdateIn,
    user=Depends(require_roles("admin")),
):
    return identity.update_user(user_id, payload.model_dump(exclude_unset=True), user)


# ── Reference: Geography, Commodities & Taxonomies ────────────────────────────

@app.get("/api/taxonomies", tags=["Reference"])
def taxonomies():
    return reference.get_taxonomies()


@app.get("/api/geographies", tags=["Reference"])
def geographies_list(country: str = "", user=Depends(current_actor)):
    return reference.list_geographies(country=country)


@app.post("/api/geographies", tags=["Reference"])
def geographies_create(payload: schemas.GeographyIn, user=Depends(current_actor)):
    return reference.create_geography(payload.model_dump(), user)


@app.get("/api/commodities", tags=["Reference"])
def commodities_list(category: str = "", user=Depends(current_actor)):
    return reference.list_commodities(category=category)


@app.post("/api/commodities", tags=["Reference"])
def commodities_create(payload: schemas.CommodityIn, user=Depends(current_actor)):
    return reference.create_commodity(payload.model_dump(), user)


# ── Dashboard & Analytics ─────────────────────────────────────────────────────

@app.get("/api/dashboard", tags=["Analytics"])
def get_dashboard(user=Depends(current_actor)):
    return analytics.dashboard_overview()


@app.get("/api/analytics/ecosystem", tags=["Analytics"])
def get_ecosystem_intelligence(user=Depends(current_actor)):
    return analytics.ecosystem_learning_intelligence()


@app.get("/api/projects/{project_id}/impact-report", tags=["Analytics"])
def get_project_impact_report(
    project_id: int, format: str = Query(default="json"), user=Depends(current_actor)
):
    if format.lower() == "markdown":
        md = analytics.render_impact_report_markdown(project_id)
        return Response(
            md,
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename=agriverity-project-{project_id}-impact-report.md"},
        )
    return analytics.generate_project_impact_report(project_id)


# ── Global Evidence Library, Claims & Checksummed Uploads ─────────────────────

@app.get("/api/evidence", tags=["Evidence"])
def evidence_list(
    commodity: str = "",
    country: str = "",
    stage: str = "",
    evidence_class: str = "",
    q: str = "",
    limit: int = 200,
    user=Depends(current_actor),
):
    return evidence.list_evidence(
        commodity=commodity,
        country=country,
        stage=stage,
        evidence_class=evidence_class,
        q=q,
        limit=limit,
    )


@app.get("/api/evidence/{evidence_id}", tags=["Evidence"])
def evidence_detail(evidence_id: int, user=Depends(current_actor)):
    rec = evidence.get_evidence(evidence_id)
    if not rec:
        raise HTTPException(404, "Evidence source not found.")
    return rec


@app.post("/api/evidence", tags=["Evidence"])
def evidence_create(payload: schemas.EvidenceIn, user=Depends(current_actor)):
    return evidence.create_evidence(payload.model_dump(), user)


@app.post("/api/evidence/import-json", tags=["Evidence"])
def evidence_bulk_import(payload: schemas.EvidenceBulkImportIn, user=Depends(current_actor)):
    return evidence.bulk_import_evidence(
        payload.records, user, require_licence=payload.require_licence
    )


@app.post("/api/evidence/{evidence_id}/claims", tags=["Evidence"])
def evidence_claim_add(
    evidence_id: int, payload: schemas.EvidenceClaimIn, user=Depends(current_actor)
):
    return evidence.add_evidence_claim(evidence_id, payload.model_dump(), user)


@app.post("/api/evidence/{evidence_id}/attachments", tags=["Evidence"])
async def evidence_attachment_upload(
    evidence_id: int,
    file: UploadFile = File(...),
    user=Depends(current_actor),
):
    raw = await file.read()
    return evidence.save_evidence_attachment(
        evidence_id, file.filename or "upload.bin", file.content_type or "application/octet-stream", raw, user
    )


@app.get("/api/attachments/{attachment_id}/verify", tags=["Evidence"])
def attachment_integrity_check(attachment_id: int, user=Depends(current_actor)):
    return evidence.verify_attachment_integrity(attachment_id)


@app.get("/api/attachments/{attachment_id}/download", tags=["Evidence"])
def attachment_download(attachment_id: int, user=Depends(current_actor)):
    meta = evidence.get_attachment_file(attachment_id)
    return FileResponse(
        meta["path"],
        media_type=meta["content_type"],
        filename=meta["filename"],
    )


@app.post("/api/evidence/{evidence_id}/commitment", tags=["Evidence"])
def evidence_commitment(
    evidence_id: int,
    submit_to_chain: bool = False,
    user=Depends(current_actor),
):
    rec = evidence.get_evidence(evidence_id)
    if not rec:
        raise HTTPException(404, "Evidence not found")
    cm = stellar.create_commitment("evidence", evidence_id, user, submit_to_chain=submit_to_chain)
    return {
        **cm,
        "chain_status": cm.get("chain_status", "local_only"),
        "stellar": stellar.status(),
    }


# ── Whole-Chain Loss Diagnosis & Hotspots ─────────────────────────────────────

@app.get("/api/loss-assessments", tags=["Loss Diagnosis"])
def loss_list(
    commodity: str = "",
    stage: str = "",
    country: str = "",
    project_id: Optional[int] = None,
    limit: int = 200,
    user=Depends(current_actor),
):
    return loss_diagnosis.list_loss_assessments(
        commodity=commodity, stage=stage, country=country, project_id=project_id, limit=limit
    )


@app.post("/api/loss-assessments", tags=["Loss Diagnosis"])
def loss_create(
    payload: schemas.LossAssessmentIn,
    idempotency_key: Optional[str] = Header(default=None),
    user=Depends(current_actor),
):
    cached = check_idempotency(idempotency_key)
    if cached:
        return JSONResponse(status_code=cached["status_code"], content=cached["response"])
    result = loss_diagnosis.create_loss_assessment(payload.model_dump(), user)
    store_idempotency(idempotency_key, "POST", "/api/loss-assessments", 200, result)
    return result


@app.get("/api/loss-assessments/hotspots", tags=["Loss Diagnosis"])
def loss_hotspots(commodity: str = "", country: str = "", user=Depends(current_actor)):
    return loss_diagnosis.diagnose_hotspots(commodity=commodity, country=country)


@app.get("/api/exports/loss-assessments.csv", tags=["Loss Diagnosis"])
def export_losses_csv(user=Depends(current_actor)):
    return Response(
        loss_diagnosis.export_losses_csv(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=agriverity-loss-assessments.csv"},
    )


@app.post("/api/imports/loss-assessments.csv", tags=["Loss Diagnosis"])
async def import_losses_csv(file: UploadFile = File(...), user=Depends(current_actor)):
    text = (await file.read()).decode("utf-8-sig")
    return loss_diagnosis.import_losses_csv(text, user)


# ── Intervention Intelligence & Decision Support ──────────────────────────────

@app.get("/api/interventions", tags=["Interventions"])
def interventions_list(
    commodity: str = "", category: str = "", limit: int = 200, user=Depends(current_actor)
):
    return interventions.list_interventions(commodity=commodity, category=category, limit=limit)


@app.post("/api/interventions", tags=["Interventions"])
def interventions_create(payload: schemas.InterventionIn, user=Depends(current_actor)):
    return interventions.create_intervention(payload.model_dump(), user)


@app.post("/api/interventions/recommend", tags=["Interventions"])
def interventions_recommend(payload: schemas.RecommendationQueryIn, user=Depends(current_actor)):
    return interventions.recommend_interventions(payload.model_dump())


# ── Projects & Milestones ─────────────────────────────────────────────────────

@app.get("/api/projects", tags=["Projects"])
def projects_list(
    country: str = "", commodity: str = "", limit: int = 200, user=Depends(current_actor)
):
    return projects.list_projects(country=country, commodity=commodity, limit=limit)


@app.get("/api/projects/{project_id}", tags=["Projects"])
def project_detail(project_id: int, user=Depends(current_actor)):
    p = projects.get_project(project_id)
    if not p:
        raise HTTPException(404, "Project not found.")
    return p


@app.post("/api/projects", tags=["Projects"])
def projects_create(payload: schemas.ProjectIn, user=Depends(current_actor)):
    return projects.create_project(payload.model_dump(), user)


@app.patch("/api/projects/{project_id}/status", tags=["Projects"])
def project_status_update(
    project_id: int, payload: schemas.ProjectStatusUpdateIn, user=Depends(current_actor)
):
    return projects.update_project_status(project_id, payload.status, payload.notes, user)


@app.post("/api/projects/{project_id}/issues", tags=["Projects"])
def project_issue_add(
    project_id: int, payload: schemas.OperationalIssueIn, user=Depends(current_actor)
):
    return projects.add_operational_issue(project_id, payload.model_dump(), user)


@app.post("/api/projects/{project_id}/issues/{issue_id}/resolve", tags=["Projects"])
def project_issue_resolve(
    project_id: int,
    issue_id: int,
    payload: schemas.IssueResolveIn,
    user=Depends(current_actor),
):
    return projects.resolve_operational_issue(project_id, issue_id, payload.resolution, user)


@app.patch("/api/projects/{project_id}/policy", tags=["Projects"])
def project_policy_update(
    project_id: int, payload: schemas.ProjectPolicyUpdateIn, user=Depends(current_actor)
):
    return projects.update_project_policy(
        project_id, payload.budget, payload.target_loss_pct, payload.notes, user
    )


@app.post("/api/projects/{project_id}/milestones", tags=["Projects"])
def project_milestone_add(
    project_id: int, payload: schemas.MilestoneIn, user=Depends(current_actor)
):
    return projects.add_milestone(project_id, payload.model_dump(), user)


@app.post("/api/milestones/{milestone_id}/approve", tags=["Projects"])
def milestone_approve(
    milestone_id: int, payload: schemas.MilestoneApproveIn, user=Depends(current_actor)
):
    return projects.approve_milestone(milestone_id, payload.approver, payload.rationale, user)


@app.post("/api/milestones/{milestone_id}/dispute", tags=["Projects"])
def milestone_dispute(
    milestone_id: int, payload: schemas.MilestoneDisputeIn, user=Depends(current_actor)
):
    return projects.dispute_milestone(milestone_id, payload.reason, user)


@app.post("/api/milestones/{milestone_id}/resolve-dispute", tags=["Projects"])
def milestone_resolve_dispute(
    milestone_id: int,
    payload: schemas.MilestoneResolveDisputeIn,
    user=Depends(require_roles("admin")),
):
    return projects.resolve_milestone_dispute(
        milestone_id, payload.clear_dispute, payload.resolution_notes, user
    )


# ── Agricultural Lots & GS1 EPCIS 2.0 Traceability ────────────────────────────

@app.get("/api/lots", tags=["Traceability"])
def lots_list(project_id: Optional[int] = None, limit: int = 200, user=Depends(current_actor)):
    return traceability.list_lots(project_id=project_id, limit=limit)


@app.get("/api/lots/{lot_id}", tags=["Traceability"])
def lot_detail(lot_id: int, user=Depends(current_actor)):
    lot = traceability.get_lot(lot_id)
    if not lot:
        raise HTTPException(404, "Lot not found.")
    return lot


@app.post("/api/lots", tags=["Traceability"])
def lots_create(payload: schemas.LotIn, user=Depends(current_actor)):
    return traceability.create_lot(payload.model_dump(), user)


@app.post("/api/lots/{lot_id}/events", tags=["Traceability"])
def lot_event_add(lot_id: int, payload: schemas.EventIn, user=Depends(current_actor)):
    return traceability.append_lot_event(lot_id, payload.model_dump(), user)


@app.get("/api/lots/{lot_id}/epcis", tags=["Traceability"])
def lot_epcis_export(lot_id: int, user=Depends(current_actor)):
    return traceability.export_lot_epcis2(lot_id)


@app.post("/api/lots/{lot_id}/epcis", tags=["Traceability"])
def lot_epcis_import(lot_id: int, payload: schemas.EpcisImportIn, user=Depends(current_actor)):
    return traceability.import_lot_epcis2(lot_id, payload.epcis_document, user)


# ── Sensors & Observations (OGC SensorThings API 2.0) ────────────────────────

@app.get("/api/sensors", tags=["Observations & IoT"])
def sensors_list(user=Depends(current_actor)):
    return observations.list_devices()


@app.post("/api/sensors", tags=["Observations & IoT"])
def sensors_create(payload: schemas.SensorDeviceIn, user=Depends(current_actor)):
    return observations.create_device(payload.model_dump(), user)


@app.get("/api/observations", tags=["Observations & IoT"])
def observations_list(
    project_id: Optional[int] = None,
    lot_id: Optional[int] = None,
    quality_status: str = "",
    limit: int = 200,
    user=Depends(current_actor),
):
    return observations.list_observations(
        project_id=project_id, lot_id=lot_id, quality_status=quality_status, limit=limit
    )


@app.post("/api/observations", tags=["Observations & IoT"])
def observations_create(payload: schemas.ObservationIn, user=Depends(current_actor)):
    return observations.create_observation(payload.model_dump(), user)


@app.patch("/api/observations/{observation_id}/review", tags=["Observations & IoT"])
def observations_review(
    observation_id: int,
    payload: schemas.ObservationReviewIn,
    user=Depends(current_actor),
):
    return observations.review_observation(
        observation_id, payload.quality_status, payload.notes, user
    )


@app.get("/api/sensorthings/v2.0", tags=["Observations & IoT"])
def sensorthings_feed(user=Depends(current_actor)):
    return observations.export_sensorthings_feed()


@app.post("/api/sensorthings/v2.0/Observations", tags=["Observations & IoT"])
def sensorthings_ingest(
    payload: schemas.SensorThingsObservationIn, user=Depends(current_actor)
):
    return observations.ingest_sensorthings_observation(payload.model_dump(), user)


# ── Impact Evaluations & Economic Modelling ───────────────────────────────────

@app.get("/api/evaluations", tags=["Impact Evaluation"])
def evaluations_list(
    project_id: Optional[int] = None, limit: int = 200, user=Depends(current_actor)
):
    return evaluation.list_evaluations(project_id=project_id, limit=limit)


@app.post("/api/evaluations", tags=["Impact Evaluation"])
def evaluations_create(payload: schemas.EvaluationIn, user=Depends(current_actor)):
    return evaluation.create_evaluation(payload.model_dump(), user)


# ── Independent Verification, Disputes & Appeals ──────────────────────────────

@app.get("/api/verifications", tags=["Verification"])
def verifications_list(
    project_id: Optional[int] = None, limit: int = 200, user=Depends(current_actor)
):
    return verification.list_verifications(project_id=project_id, limit=limit)


@app.post("/api/verifications", tags=["Verification"])
def verifications_create(payload: schemas.VerificationIn, user=Depends(current_actor)):
    return verification.create_verification(payload.model_dump(), user)


@app.post("/api/verifications/{case_id}/decision", tags=["Verification"])
def verification_decision(
    case_id: int, payload: schemas.DecisionIn, user=Depends(current_actor)
):
    return verification.record_decision(case_id, payload.model_dump(), user)


@app.post("/api/verifications/{case_id}/dispute", tags=["Verification"])
def verification_dispute(
    case_id: int, payload: schemas.DisputeIn, user=Depends(current_actor)
):
    return verification.open_dispute(case_id, payload.model_dump(), user)


@app.post("/api/verifications/{case_id}/resolve", tags=["Verification"])
def verification_resolve(
    case_id: int, payload: schemas.DisputeResolutionIn, user=Depends(current_actor)
):
    return verification.resolve_dispute(case_id, payload.model_dump(), user)


@app.put("/api/verifications/{case_id}/checklist", tags=["Verification"])
def verification_checklist_update(
    case_id: int, payload: schemas.ChecklistUpdateIn, user=Depends(current_actor)
):
    return verification.update_checklist(case_id, payload.checklist, user)


# ── Finance, Soroban Escrow, RBF, Cooperative Pools & Accounting ──────────────

@app.get("/api/funding-agreements", tags=["Finance & Escrow"])
def agreements_list(project_id: Optional[int] = None, user=Depends(current_actor)):
    return finance.list_funding_agreements(project_id=project_id)


@app.post("/api/funding-agreements", tags=["Finance & Escrow"])
def agreements_create(
    payload: schemas.FundingAgreementIn,
    idempotency_key: Optional[str] = Header(default=None),
    user=Depends(current_actor),
):
    cached = check_idempotency(idempotency_key)
    if cached:
        return JSONResponse(status_code=cached["status_code"], content=cached["response"])
    result = finance.create_funding_agreement(payload.model_dump(), user)
    store_idempotency(idempotency_key, "POST", "/api/funding-agreements", 200, result)
    return result


@app.post("/api/funding-agreements/{agreement_id}/fund", tags=["Finance & Escrow"])
def agreement_fund(
    agreement_id: int,
    payload: schemas.AgreementFundIn,
    idempotency_key: Optional[str] = Header(default=None),
    user=Depends(current_actor),
):
    cached = check_idempotency(idempotency_key)
    if cached:
        return JSONResponse(status_code=cached["status_code"], content=cached["response"])
    result = finance.fund_agreement(agreement_id, payload.model_dump(), user)
    store_idempotency(idempotency_key, "POST", f"/api/funding-agreements/{agreement_id}/fund", 200, result)
    return result


@app.post("/api/funding-agreements/{agreement_id}/cancel", tags=["Finance & Escrow"])
def agreement_cancel(
    agreement_id: int, payload: schemas.AgreementCancelIn, user=Depends(current_actor)
):
    return finance.cancel_funding_agreement(agreement_id, payload.reason, user)


@app.post("/api/funding-agreements/{agreement_id}/contributions/{contribution_id}/refund", tags=["Finance & Escrow"])
def agreement_contributor_refund(
    agreement_id: int, contribution_id: int, user=Depends(current_actor)
):
    return finance.refund_pool_contributor(agreement_id, contribution_id, user)


@app.post("/api/milestones/{milestone_id}/release", tags=["Finance & Escrow"])
def milestone_release(
    milestone_id: int,
    agreement_id: int = Query(...),
    stellar_tx_hash: str = Query(default=""),
    idempotency_key: Optional[str] = Header(default=None),
    user=Depends(current_actor),
):
    cached = check_idempotency(idempotency_key)
    if cached:
        return JSONResponse(status_code=cached["status_code"], content=cached["response"])
    result = finance.release_milestone_funds(
        milestone_id, agreement_id, user, stellar_tx_hash=stellar_tx_hash
    )
    store_idempotency(idempotency_key, "POST", f"/api/milestones/{milestone_id}/release", 200, result)
    return result


@app.post("/api/funding/batch-payout", tags=["Finance & Escrow"])
def funding_batch_payout(
    payload: schemas.BatchPayoutIn,
    idempotency_key: Optional[str] = Header(default=None),
    user=Depends(current_actor),
):
    cached = check_idempotency(idempotency_key)
    if cached:
        return JSONResponse(status_code=cached["status_code"], content=cached["response"])
    result = finance.execute_batch_payout(payload.model_dump(), user)
    store_idempotency(idempotency_key, "POST", "/api/funding/batch-payout", 200, result)
    return result


@app.get("/api/funding", tags=["Finance & Escrow"])
def funding_list(
    project_id: Optional[int] = None, limit: int = 200, user=Depends(current_actor)
):
    return finance.list_funding_transactions(project_id=project_id, limit=limit)


@app.post("/api/funding", tags=["Finance & Escrow"])
def funding_create(
    payload: schemas.FundingIn,
    idempotency_key: Optional[str] = Header(default=None),
    user=Depends(current_actor),
):
    cached = check_idempotency(idempotency_key)
    if cached:
        return JSONResponse(status_code=cached["status_code"], content=cached["response"])
    result = finance.record_funding_transaction(payload.model_dump(), user)
    store_idempotency(idempotency_key, "POST", "/api/funding", 200, result)
    return result


@app.post("/api/funding/{tx_id}/reverse", tags=["Finance & Escrow"])
def funding_reverse(
    tx_id: int, payload: schemas.ReversalIn, user=Depends(require_roles("funder", "admin"))
):
    return finance.reverse_funding_transaction(tx_id, payload.reason, user)


@app.get("/api/ledger/trial-balance", tags=["Finance & Escrow"])
def ledger_balance(project_id: Optional[int] = None, user=Depends(current_actor)):
    return finance.ledger_trial_balance(project_id=project_id)


@app.get("/api/exports/ledger.csv", tags=["Finance & Escrow"])
def export_ledger_csv(project_id: Optional[int] = None, user=Depends(current_actor)):
    return Response(
        finance.export_ledger_csv(project_id=project_id),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=agriverity-double-entry-ledger.csv"},
    )


@app.get("/api/warehouse-receipts", tags=["Conditional Finance"])
def warehouse_receipts_list(user=Depends(current_actor)):
    return finance.list_warehouse_receipts()


@app.post("/api/warehouse-receipts", tags=["Conditional Finance"])
def warehouse_receipts_create(
    payload: schemas.WarehouseReceiptIn, user=Depends(current_actor)
):
    return finance.create_warehouse_receipt(payload.model_dump(), user)


@app.get("/api/insurance-claims", tags=["Conditional Finance"])
def insurance_claims_list(user=Depends(current_actor)):
    return finance.list_insurance_claims()


@app.post("/api/insurance-claims", tags=["Conditional Finance"])
def insurance_claims_create(
    payload: schemas.InsuranceClaimIn, user=Depends(current_actor)
):
    return finance.create_insurance_claim(payload.model_dump(), user)


@app.post("/api/insurance-claims/{claim_id}/decision", tags=["Conditional Finance"])
def insurance_claims_decide(
    claim_id: int, payload: schemas.InsuranceClaimDecisionIn, user=Depends(current_actor)
):
    return finance.decide_insurance_claim(claim_id, payload.model_dump(), user)


