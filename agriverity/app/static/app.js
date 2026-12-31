/* AgriVerity Full-Stack Client — Distinct Public Portal, Split-Screen Auth & Role-Based SaaS Workspace */
(() => {
  const $ = (sel, root = document) => root.querySelector(sel);
  const esc = (v) =>
    String(v ?? "").replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[c]);
  const fmtNum = (n, d = 2) =>
    n === null || n === undefined || Number.isNaN(Number(n))
      ? "—"
      : Number(n).toLocaleString(undefined, { maximumFractionDigits: d });
  const fmtDate = (iso) => (iso ? new Date(iso).toLocaleString() : "—");
  const shortHash = (h) => (h && h.length > 18 ? `${h.slice(0, 10)}…${h.slice(-8)}` : h || "—");
  const initials = (name) =>
    String(name || "AV")
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2)
      .map((s) => s[0].toUpperCase())
      .join("") || "AV";

  const BRAND_SVG = `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22c4.97 0 9-4.03 9-9-3.5 0-6.5 1.4-9 4-2.5-2.6-5.5-4-9-4 0 4.97 4.03 9 9 9Z"/><path d="M12 17V3"/><path d="M7 8l5-5 5 5"/></svg>`;

  const ICONS = {
    overview: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>`,
    evidence: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>`,
    losses: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 3v18h18"/><path d="m19 9-5 5-4-4-3 3"/></svg>`,
    interventions: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="m9 12 2 2 4-4"/></svg>`,
    projects: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M2 7h20"/><path d="M16 3H8l-2 4h12l-2-4Z"/><rect x="3" y="7" width="18" height="14" rx="2"/></svg>`,
    lots: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/></svg>`,
    observations: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 12h-4l-3 9L9 3l-3 9H2"/></svg>`,
    evaluations: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>`,
    verifications: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>`,
    finance: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="5" width="20" height="14" rx="2"/><line x1="2" y1="10" x2="22" y2="10"/></svg>`,
    stellar: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>`,
    ai: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>`,
    offline: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 20h.01"/><path d="M8.5 16.429a5 5 0 0 1 7 0"/><path d="M5 12.859a10 10 0 0 1 14 0"/></svg>`,
    catalog: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>`,
    governance: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.85 1 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>`,
  };

  const DEMO_ACCOUNTS = [
    { role: "admin", label: "Platform Admin", name: "Edwin Mwangi", email: "admin@agriverity.org", pass: "AgriVerity2026!", desc: "Manage partner organisations, team roles, disputes & live backups" },
    { role: "reviewer", label: "Independent Auditor", name: "Dr. Amina Ochieng", email: "verifier@assurance-ea.org", pass: "Verifier2026!", desc: "Inspect field proof, complete quality checklists & sign off outcomes" },
    { role: "funder", label: "Impact Funder", name: "Lukas Weber", email: "funder@impactfund.org", pass: "Funder2026!", desc: "Fund project pools, approve verified payouts & export balanced books" },
    { role: "project_manager", label: "Cooperative Manager", name: "Grace Wanjiku", email: "manager@nakuru-coop.org", pass: "Manager2026!", desc: "Manage harvest projects, print batch QR tags & resolve site issues" },
    { role: "analyst", label: "Research Analyst", name: "Dr. Samuel Mensah", email: "analyst@agriverity.org", pass: "Analyst2026!", desc: "Curate studies, compare ROI scenarios & ask the research assistant" },
    { role: "field_officer", label: "Field Officer", name: "Peter Kamau", email: "field@nakuru-coop.org", pass: "Field2026!", desc: "Capture crop losses offline, log moisture checks & tag harvest bags" },
  ];

  const NAV_CATALOG = [
    { group: "Home", id: "overview", label: "Executive Dashboard", badge: null },
    { group: "Research & Decisions", id: "evidence", label: "Research Library", badge: "evidence" },
    { group: "Research & Decisions", id: "losses", label: "Crop Loss Tracker", badge: "loss_assessment" },
    { group: "Research & Decisions", id: "interventions", label: "Solution Finder", badge: "intervention" },
    { group: "Research & Decisions", id: "ai", label: "Research Assistant", badge: null },
    { group: "Field Operations", id: "projects", label: "Projects & Milestones", badge: "project" },
    { group: "Field Operations", id: "lots", label: "Harvest Batch Tracking", badge: "lot" },
    { group: "Field Operations", id: "observations", label: "Sensors & Lab Checks", badge: "observation" },
    { group: "Field Operations", id: "catalog", label: "Crops & Sites", badge: null },
    { group: "Field Operations", id: "offline", label: "Offline Field Sync", badge: "offline" },
    { group: "Results & Finance", id: "evaluations", label: "Impact & Savings", badge: "evaluation" },
    { group: "Results & Finance", id: "verifications", label: "Independent Review", badge: "verification" },
    { group: "Results & Finance", id: "finance", label: "Funding & Escrow", badge: "funding" },
    { group: "Results & Finance", id: "stellar", label: "Audit & Receipts", badge: null },
    { group: "Administration", id: "governance", label: "Organisation & Admin", badge: null },
  ];

  const ROLE_CONFIG = {
    admin: {
      title: "Platform Administrator",
      defaultView: "overview",
      badgeCls: "",
      summary: "Full platform oversight — manage organisations and team roles, resolve payout disputes, oversee escrow pools, and run live data backups.",
      views: NAV_CATALOG.map((x) => x.id),
    },
    reviewer: {
      title: "Independent Auditor",
      defaultView: "verifications",
      badgeCls: "blue",
      summary: "Inspect uploaded weighing & lab records, complete independent assurance checklists, approve verified loss drops, or pause disputed payouts.",
      views: ["verifications", "evidence", "evaluations", "lots", "observations", "stellar", "ai", "overview"],
    },
    funder: {
      title: "Impact Funder",
      defaultView: "finance",
      badgeCls: "",
      summary: "Commit capital into conditional escrow pools, release outcome-verified payouts, manage co-funder refunds, and export balanced accounting ledgers.",
      views: ["finance", "projects", "evaluations", "verifications", "stellar", "overview", "evidence"],
    },
    project_manager: {
      title: "Cooperative Manager",
      defaultView: "projects",
      badgeCls: "",
      summary: "Run post-harvest programmes, manage crops and collection hubs, print scannable harvest batch QR tags, log site issues, and generate impact reports.",
      views: ["projects", "losses", "interventions", "lots", "observations", "catalog", "evaluations", "finance", "offline", "overview", "evidence", "ai"],
    },
    analyst: {
      title: "Research Analyst",
      defaultView: "evidence",
      badgeCls: "blue",
      summary: "Curate trusted agricultural studies, compare intervention economics, measure net crop savings against control farms, and query the research assistant.",
      views: ["evidence", "losses", "interventions", "catalog", "evaluations", "ai", "observations", "overview", "stellar"],
    },
    field_officer: {
      title: "Field Officer",
      defaultView: "offline",
      badgeCls: "amber",
      summary: "Record harvest losses and grain moisture readings even without internet, sync safely once signal returns, and print harvest bag QR tags.",
      views: ["offline", "losses", "lots", "observations", "catalog", "projects", "overview"],
    },
    viewer: {
      title: "Read-Only Observer",
      defaultView: "overview",
      badgeCls: "gray",
      summary: "Review project outcomes, impact reports, and verified audit receipts in read-only mode.",
      views: ["overview", "evidence", "losses", "projects", "evaluations", "stellar"],
    },
  };

  const BOOT_DATA = (() => {
    try {
      const el = document.getElementById("av-boot-data");
      return el ? JSON.parse(el.textContent || "{}") : {};
    } catch (_) {
      return {};
    }
  })();

  const STATE = {
    mode: "public", // "public" | "auth" | "app"
    publicView: "home", // "home" | "public-evidence" | "stellar-proof" | "verify"
    publicData: BOOT_DATA.overview || null,
    publicOrgs: BOOT_DATA.organisations || [],
    authTab: "login",
    view: "overview",
    subTabs: { finance: "escrow", stellar: "live", governance: "orgs", catalog: "commodities" },
    token: localStorage.getItem("av_jwt") || "",
    user: null,
    counts: {},
    connectedWallet: localStorage.getItem("av_wallet") || "",
    theme: localStorage.getItem("av_theme") || "light",
    offlineSimulated: false,
    offlineQueue: JSON.parse(localStorage.getItem("av_offline_queue") || "[]"),
    stellarStatus: null,
  };

  function roleCfg() {
    const r = STATE.user ? STATE.user.role : "viewer";
    return ROLE_CONFIG[r] || ROLE_CONFIG.viewer;
  }

  function isWriteAllowed(allowedRoles = null) {
    if (!STATE.user) return false;
    const r = STATE.user.role;
    if (r === "admin") return true;
    if (r === "viewer") return false;
    if (Array.isArray(allowedRoles)) return allowedRoles.includes(r);
    return true;
  }

  function applyTheme(t) {
    STATE.theme = t;
    document.documentElement.setAttribute("data-theme", t);
    localStorage.setItem("av_theme", t);
    document.querySelectorAll("[data-theme-toggle]").forEach((btn) => {
      btn.textContent = t === "dark" ? "☀ Light" : "☾ Dark";
    });
  }

  function copyBtn(text) {
    if (!text) return "";
    return `<button class="copy-btn" type="button" data-copy="${esc(text)}" title="Copy full value">Copy</button>`;
  }

  document.addEventListener("click", (e) => {
    const cb = e.target.closest("[data-copy]");
    if (cb) {
      navigator.clipboard?.writeText(cb.dataset.copy).then(() => {
        const old = cb.textContent;
        cb.textContent = "Copied ✓";
        setTimeout(() => { cb.textContent = old; }, 1400);
      }).catch(() => toast("Copy failed", "error"));
      return;
    }
    const dl = e.target.closest("[data-auth-dl]");
    if (dl) {
      e.preventDefault();
      downloadWithAuth(dl.dataset.authDl, dl.dataset.dlName || "download");
    }
  });

  async function downloadWithAuth(url, fallbackName) {
    try {
      const headers = STATE.token ? { Authorization: `Bearer ${STATE.token}` } : {};
      const resp = await fetch(url, { headers });
      if (!resp.ok) throw new Error(`Download failed (${resp.status})`);
      const blob = await resp.blob();
      const cd = resp.headers.get("content-disposition") || "";
      const m = cd.match(/filename="?([^";]+)"?/i);
      const fname = m ? m[1] : fallbackName;
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = fname;
      document.body.appendChild(a);
      a.click();
      setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
    } catch (err) {
      toast(err.message, "error");
    }
  }

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  }

  function toast(msg, kind = "success") {
    const el = $("#toast-root");
    el.textContent = msg;
    el.className = `toast ${kind}`;
    clearTimeout(el._t);
    el._t = setTimeout(() => el.classList.add("hidden"), 4500);
  }

  function openModal(title, html) {
    const root = $("#modal-root");
    root.innerHTML = `<div class="modal">
      <div class="panel-head"><h2>${esc(title)}</h2><button class="btn sm" id="modal-close">✕ Close</button></div>
      <div>${html}</div>
    </div>`;
    root.classList.remove("hidden");
    $("#modal-close", root).onclick = closeModal;
    root.onclick = (e) => { if (e.target === root) closeModal(); };
  }
  function closeModal() { $("#modal-root").classList.add("hidden"); }

  function saveQueue() {
    localStorage.setItem("av_offline_queue", JSON.stringify(STATE.offlineQueue));
    const el = $("#badge-offline");
    if (el) el.textContent = String(STATE.offlineQueue.length);
  }

  const HUMAN_LABELS = {
    // Evidence & evaluation classes
    literature_derived: "Published Research",
    direct_measurement: "Direct Weighing / Lab",
    survey_reported: "Farmer Survey",
    modelled: "Estimated Model",
    expert_assessed: "Expert Assessment",
    synthetic: "Illustrative Demo",
    independently_verified: "Independently Verified",
    difference_in_differences: "Treated vs Comparison Farms",
    before_after_descriptive: "Before & After Only",
    matched_comparison: "Matched Farms Comparison",
    randomised_evaluation: "Randomised Field Trial",
    repeated_measures: "Repeated Seasonal Tracking",
    // Value chain stages
    field_handling: "Field Handling",
    sorting_grading: "Sorting & Grading",
    loading_unloading: "Loading & Unloading",
    retail_distribution: "Retail & Distribution",
    // Lot events
    lot_created: "Batch Registered",
    harvest_completed: "Harvest Completed",
    lot_received: "Received at Hub",
    weight_recorded: "Weight Checked",
    quality_inspected: "Quality Inspected",
    lot_divided: "Batch Split",
    lot_combined: "Batches Combined",
    storage_started: "Entered Storage",
    storage_ended: "Left Storage",
    shipment_dispatched: "Dispatched in Transit",
    shipment_received: "Delivered to Buyer",
    loss_recorded: "Loss Recorded",
    intervention_applied: "Solution Applied",
    final_sale_recorded: "Final Sale Completed",
    // Sensors & devices
    iot_sensor: "Connected Sensor",
    laboratory_instrument: "Lab Instrument",
    manual: "Manual Field Check",
    // Verification, insurance & custody
    pending_insurer_review: "Awaiting Insurer",
    approved_by_insurer: "Approved by Insurer",
    rejected_by_insurer: "Declined by Insurer",
    needs_inspection: "Site Inspection Needed",
    flagged_anomaly: "Out-of-Range Alert",
    custody_verification_required: "Custody Verification Needed",
    custody_and_title_verified: "Custody & Title Verified",
    local_only: "Saved Locally",
    pending_chain: "Awaiting Final Receipt",
    awaiting_external_signature: "Awaiting Treasury Sign-Off",
    needs_more_evidence: "More Evidence Needed",
    reconciled: "Confirmed",
    unreconciled: "Recorded",
    confirmed: "Verified",
    released: "Paid Out",
    disputed: "Paused (Under Review)",
    valid: "Normal",
    unreviewed: "Pending Check",
    ok: "Healthy",
    strong: "Strong Evidence",
    moderate: "Moderate Evidence",
    limited: "Limited Evidence",
    conflicting: "Mixed Evidence",
    requires_contextual_review: "Local Context Needed",
    unassessed: "Not Rated Yet",
    // Settlement & currencies (plain human language)
    sandbox_reference_only: "Pilot Integration",
    eligible_testnet: "Pilot Active",
    testnet_active: "Pilot Active",
    mainnet_reference: "Production Reference",
    requires_licensed_provider_agreement: "Partner Licence Required",
    native_sac: "Network Utility Unit",
    stellar_asset_sac: "Fiat-Backed Digital Currency",
    omnichain_stablecoin: "Multi-Corridor Digital Dollar",
    testnet: "Pilot Environment",
    mainnet: "Production",
    // Accounting & financial transaction types
    rbf_payout: "Outcome Payout",
    supplier_payout: "Supplier Payment",
    farmer_payout: "Farmer Payment",
    escrow_lock: "Escrow Lock",
    verifier_fee: "Audit Fee",
    committed_funds: "Committed Budgets",
    funding_source: "Donor / Funder Commitments",
    escrow_vault: "Escrow Custody Vault",
    cooperative_pool_equity: "Co-Funding Pool Equity",
    settled_disbursement: "Released Payouts",
    refund_liability: "Co-Funder Refunds",
    fx_fee_expense: "Currency & Transfer Fees",
    // Reconciled ledger events
    proj_reg: "Project Registered",
    ver_auth: "Auditor Accredited",
    ev_comm: "Audit Seal Recorded",
    ver_dec: "Outcome Independently Verified",
    agr_new: "Escrow Agreement Opened",
    esc_fund: "Escrow Pool Funded",
    ms_rel: "Verified Outcome Payout Released",
    // Sensitivity scenarios
    pessimistic_price_minus_20_cost_plus_15: "Conservative (Lower Prices / Higher Costs)",
    base_case: "Expected Case",
    optimistic_price_plus_20_cost_minus_10: "Best Case (Stronger Prices / Lower Costs)",
    // Roles & org types
    project_manager: "Cooperative Manager",
    field_officer: "Field Officer",
    reviewer: "Independent Auditor",
    funder: "Impact Funder",
    analyst: "Research Analyst",
    admin: "Platform Admin",
    viewer: "Read-Only Observer",
    cooperative_treasury: "Cooperative Treasury",
    contract_account: "Escrow Vault Account",
    research_institute: "Research Institute",
    food_processor: "Food Processor",
    storage_operator: "Warehouse / Storage Operator",
    kept_existing: "Kept Existing",
    accepted_incoming: "Accepted New Reading",
    merged_both: "Kept Both Readings",
    review_decision: "Audit Decision",
    dispute_opened: "Dispute Flagged",
    dispute_resolved: "Dispute Resolved",
    // Entity types in activity logs & audit seals
    stellar_wallet: "Treasury Account",
    chain_commitment: "Audit Seal",
    funding_agreement: "Funding Pool",
    funding_transaction: "Payment Entry",
    loss_assessment: "Crop Loss Record",
    verification_case: "Review Case",
    warehouse_receipt: "Storage Receipt",
    insurance_claim: "Crop Insurance Claim",
    sensor_device: "Field Sensor",
    sync_conflict: "Sync Conflict",
    db_backup: "Database Backup",
    evidence_source: "Research Study",
    evidence_claim: "Research Finding",
    evidence_attachment: "Field Document",
    project_milestone: "Project Milestone",
    operational_issue: "Site Issue",
  };

  function humanLabel(val) {
    if (!val) return "—";
    const key = String(val).toLowerCase();
    if (HUMAN_LABELS[key]) return HUMAN_LABELS[key];
    return String(val).replaceAll("_", " ").replace(/\b\w/g, (m) => m.toUpperCase());
  }

  function statusPill(status) {
    const s = String(status || "").toLowerCase();
    let cls = "gray";
    if (["approved", "confirmed", "released", "valid", "active", "funded", "reconciled", "completed", "verified", "independently_verified", "processed", "resolved", "ok", "strong"].includes(s)) cls = "";
    else if (["pending", "submitted", "in_review", "needs_more_evidence", "planning", "unreviewed", "local_only", "queued", "synthetic", "pending_chain", "open", "pending_insurer_review", "moderate", "custody_verification_required", "sandbox_reference_only"].includes(s)) cls = "amber";
    else if (["rejected", "disputed", "failed", "flagged_anomaly", "cancelled", "reversed", "corrupted_checksum_mismatch", "rejected_by_insurer", "limited", "conflicting"].includes(s)) cls = "red";
    else if (["literature_derived", "direct_measurement", "modelled", "testnet_active", "approved_by_insurer", "reviewer", "analyst", "eligible_testnet"].includes(s)) cls = "blue";
    return `<span class="pill ${cls}">${esc(humanLabel(status))}</span>`;
  }

  async function api(url, opts = {}) {
    const headers = { ...(opts.headers || {}) };
    if (!(opts.body instanceof FormData) && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }
    if (STATE.token && !opts.publicOnly) {
      headers["Authorization"] = `Bearer ${STATE.token}`;
    }
    const resp = await fetch(url, { ...opts, headers });
    const ct = resp.headers.get("content-type") || "";
    const data = ct.includes("application/json") ? await resp.json() : await resp.text();
    if (!resp.ok) {
      if (resp.status === 401 && STATE.mode === "app" && !opts.noRedirectOn401) {
        STATE.token = "";
        STATE.user = null;
        localStorage.removeItem("av_jwt");
        toast("Your session expired. Please sign in again.", "error");
        renderAuthScreen("login");
        throw new Error("Session expired");
      }
      let msg = "Request failed";
      if (data && Array.isArray(data.detail)) {
        msg = data.detail.map((d) => `${(d.loc || []).slice(-1)[0] || "field"}: ${d.msg}`).join("; ");
      } else if (data && typeof data.detail === "string") {
        msg = data.detail;
      } else if (typeof data === "string" && data) {
        msg = data;
      }
      throw new Error(msg);
    }
    return data;
  }

  // ═══════════════════════════════════════════════════════════════════════════
  // EXPERIENCE A: PUBLIC TRANSPARENCY & VERIFICATION PORTAL (NOT SIGNED IN)
  // ═══════════════════════════════════════════════════════════════════════════

  async function enterPublicPortal(subView = "home") {
    STATE.mode = "public";
    STATE.publicView = subView;
    if (STATE.publicData) {
      renderPublicShell();
      api("/api/public/overview", { publicOnly: true }).then((fresh) => {
        STATE.publicData = fresh;
        if (STATE.mode === "public" && STATE.publicView === subView) renderPublicShell();
      }).catch(() => {});
      return;
    }
    try {
      STATE.publicData = await api("/api/public/overview", { publicOnly: true });
    } catch (err) {
      $("#root").innerHTML = `<div class="pub-container"><div class="notice danger">Unable to reach AgriVerity API: ${esc(err.message)}</div></div>`;
      return;
    }
    renderPublicShell();
  }

  function renderPublicShell() {
    const pv = STATE.publicView;
    const navLinks = `
      <button class="${pv === "home" ? "active" : ""}" data-pub-nav="home">Overview</button>
      <button class="${pv === "public-evidence" ? "active" : ""}" data-pub-nav="public-evidence">Research Library</button>
      <button class="${pv === "stellar-proof" ? "active" : ""}" data-pub-nav="stellar-proof">How Trust Works</button>
      <button class="${pv === "verify" ? "active" : ""}" data-pub-nav="verify">Verify a Record</button>
    `;
    $("#root").innerHTML = `
      <header class="pub-nav">
        <div class="pub-nav-inner">
          <div class="brand-wrap" id="pub-brand">
            <div class="brand-mark">${BRAND_SVG}</div>
            <div>
              <div class="brand-name">Agri<span>Verity</span></div>
              <div class="brand-tag">Post-Harvest Intelligence &amp; Outcomes</div>
            </div>
          </div>
          <nav class="pub-links">${navLinks}</nav>
          <div class="pub-actions">
            <button class="btn sm ghost" data-theme-toggle>${STATE.theme === "dark" ? "☀ Light" : "☾ Dark"}</button>
            <button class="btn sm" id="pub-btn-signin">Sign In</button>
            <button class="btn sm primary" id="pub-btn-signup">Create Account</button>
          </div>
        </div>
      </header>
      <nav class="pub-mobile-nav">${navLinks}</nav>
      <main class="pub-container" id="pub-main"></main>
    `;

    $("#pub-brand").onclick = () => { STATE.publicView = "home"; renderPublicShell(); };
    document.querySelectorAll("[data-pub-nav]").forEach((b) => {
      b.onclick = () => { STATE.publicView = b.dataset.pubNav; renderPublicShell(); };
    });
    document.querySelectorAll("[data-theme-toggle]").forEach((b) => {
      b.onclick = () => applyTheme(STATE.theme === "dark" ? "light" : "dark");
    });
    $("#pub-btn-signin").onclick = () => renderAuthScreen("login");
    $("#pub-btn-signup").onclick = () => renderAuthScreen("register");

    if (pv === "home") renderPublicHome();
    else if (pv === "public-evidence") renderPublicEvidence();
    else if (pv === "stellar-proof") renderPublicStellar();
    else renderPublicVerify();
  }

  async function quickRoleSignIn(roleKey, triggerBtn = null) {
    const acct = DEMO_ACCOUNTS.find((a) => a.role === roleKey);
    if (!acct) { renderAuthScreen("login"); return; }
    if (triggerBtn) { triggerBtn.disabled = true; triggerBtn.textContent = "Signing in…"; }
    try {
      const res = await api("/api/auth/login", {
        method: "POST",
        publicOnly: true,
        body: JSON.stringify({ email: acct.email, password: acct.pass }),
      });
      STATE.token = res.access_token;
      localStorage.setItem("av_jwt", res.access_token);
      const me = await api("/api/auth/me", { noRedirectOn401: true });
      STATE.user = me;
      toast(`Signed in as ${me.name} (${acct.label})`);
      enterAuthenticatedWorkspace((ROLE_CONFIG[me.role] || ROLE_CONFIG.viewer).defaultView);
    } catch (err) {
      if (triggerBtn) { triggerBtn.disabled = false; triggerBtn.textContent = "Launch Workspace →"; }
      toast(err.message, "error");
      renderAuthScreen("login");
    }
  }

  function renderPublicHome() {
    const d = STATE.publicData;
    const c = d.counts;
    const escSum = d.escrow_summary || {};
    const feat = d.featured_outcome || null;
    const models = d.estimator_models || [];
    const sampleDigest = (feat && feat.audit_digest) || (d.public_commitments[0] && d.public_commitments[0].digest) || "";
    const sampleReceipt = (feat && feat.receipt_hash) || (d.public_commitments.find((x) => x.tx_hash)?.tx_hash) || "";
    const pubProjects = d.public_projects || [];

    $("#pub-main").innerHTML = `
      <section class="pub-hero">
        <div>
          <span class="pill"><span class="pulse-dot"></span> Post-Harvest Intelligence · Traceability · Outcome Finance</span>
          <h1>Stop Losing <span>14%–30%</span> of Every Harvest. Fund Verified Outcomes.</h1>
          <p class="lead">AgriVerity connects agricultural research, harvest-to-market batch tracking, independent quality audits, and conditional escrow — releasing funding only when real crop losses measurably drop.</p>
          <div class="pub-cta-row">
            <button class="btn lg primary" id="hero-signin">Explore Live Workspaces →</button>
            <button class="btn lg" id="hero-verify">Verify an Audit Receipt</button>
          </div>
          <div class="trust-strip">
            <span class="trust-chip">Cited Global Research</span>
            <span class="trust-chip">13 Farm-to-Market Stages</span>
            <span class="trust-chip">Works Offline in Rural Areas</span>
            <span class="trust-chip">Independent Quality Audits</span>
            <span class="trust-chip">Balanced Escrow Books</span>
          </div>
        </div>

        <div class="proof-card">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:10px">
            <span style="font-size:12px;font-weight:750;letter-spacing:0.7px;text-transform:uppercase;color:#a5f5cc">Live Programme Snapshot</span>
            <span class="pill" style="background:rgba(255,255,255,0.14);color:#fff">${d.ledger_balanced ? "Books Balanced ✓" : "Check Books"}</span>
          </div>
          <div class="proof-metrics">
            <div class="proof-metric"><small>Cited Studies</small><strong>${c.evidence}</strong></div>
            <div class="proof-metric"><small>Active Programmes</small><strong>${c.project}</strong></div>
            <div class="proof-metric"><small>Capital in Escrow</small><strong>$${fmtNum(escSum.funded, 0)}</strong></div>
            <div class="proof-metric"><small>Verified Payouts</small><strong>$${fmtNum(escSum.released, 0)}</strong></div>
          </div>
          <div class="proof-tx-box">
            ${feat ? `
              <div style="opacity:0.78;margin-bottom:4px">Verified Outcome · ${esc(feat.project_name)}${feat.baseline_loss_pct != null && feat.verified_loss_pct != null ? ` (${feat.baseline_loss_pct}% → ${feat.verified_loss_pct}% Loss)` : ""}</div>
              ${sampleReceipt ? `<div class="mono" style="margin-bottom:6px">Receipt: ${shortHash(sampleReceipt)} ${copyBtn(sampleReceipt)}</div>` : ""}
              <a href="#verify" id="proof-verify-link">Verify Official Audit &amp; Payout Receipt →</a>
            ` : `
              <div style="opacity:0.78;margin-bottom:4px">Live Audit Ledger Ready</div>
              <div class="small" style="opacity:0.85;margin-bottom:6px">Approved project outcomes and official payout receipts appear here automatically as programmes are verified.</div>
              <a href="#verify" id="proof-verify-link">Open Public Record Verifier →</a>
            `}
          </div>
        </div>
      </section>

      <section class="pub-section">
        <div class="advert-banner-card">
          <img src="/static/media/agriverity-advert-banner.jpg" alt="AgriVerity — Measurable Post-Harvest Loss Reduction and Verified Outcomes Financing" />
          <div class="advert-banner-bar">
            <div>
              <b>From Evidence to Verified Impact in One Accountable Platform</b>
              <div class="small muted">Diagnose harvest losses across 13 stages · Tag every crop batch with scannable QR labels · Verify results independently · Release escrow funds on proof</div>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap">
              <button class="btn sm" id="adv-btn-contracts">How Trust Works</button>
              <button class="btn sm primary" id="adv-btn-demo">Try 6 Role Workspaces →</button>
            </div>
          </div>
        </div>
      </section>

      <section class="pub-section">
        <div class="pub-section-head">
          <div>
            <h2>How AgriVerity Works &amp; Live Harvest Savings Estimator</h2>
            <div class="muted">See how field measurements turn into verified escrow payouts — modelled dynamically from live crop prices, documented solutions, and active programmes.</div>
          </div>
        </div>
        <div class="showcase-split">
          <div class="showcase-visual-card">
            <div class="showcase-img-wrap">
              <img src="/static/media/agriverity-solution-flow.jpg" alt="AgriVerity Farm-to-Escrow Solution: Harvest Monitoring to Safe Storage Verification to Verified Escrow Payouts" />
            </div>
            <div class="flow-steps">
              <div class="flow-step"><span>01 Diagnose</span><b>Pinpoint Losses &amp; Proven Fixes</b></div>
              <div class="flow-step"><span>02 Track</span><b>Batch QR Tags &amp; Storage Sensors</b></div>
              <div class="flow-step"><span>03 Verify</span><b>Independent Field Audit</b></div>
              <div class="flow-step"><span>04 Settle</span><b>Verified Outcome Payouts</b></div>
            </div>
          </div>

          <div class="roi-calc">
            ${models.length ? `
              <div>
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
                  <h3 style="margin:0;font-size:17px">Live Post-Harvest Savings Estimator</h3>
                  <span class="pill blue" id="roi-basis-pill">Live Catalog Data</span>
                </div>
                <div class="crop-pills" id="crop-pills">
                  ${models.map((m, i) => `<button type="button" class="${i === 0 ? "active" : ""}" data-crop-idx="${i}">${esc(m.label)}</button>`).join("")}
                </div>
                <div style="display:flex;justify-content:space-between;align-items:center;font-size:13px">
                  <span class="muted">Cooperative Seasonal Harvest Volume</span>
                  <b id="roi-vol-label">50 tonnes (50,000 kg)</b>
                </div>
                <input type="range" id="roi-vol-slider" class="roi-range" min="10" max="250" step="5" value="50" />
                <div class="roi-kpis" id="roi-kpis"></div>
                <div class="card-item" style="margin:0;padding:12px 14px">
                  <div class="small" id="roi-rbf-tier"></div>
                  <div class="small muted" id="roi-caveat" style="margin-top:4px"></div>
                </div>
              </div>
              <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;margin-top:16px;flex-wrap:wrap">
                <span class="small muted">Need 3-scenario ROI &amp; comparison-farm analytics?</span>
                <button class="btn sm primary" id="roi-open-analyst">Open Research Analyst Desk →</button>
              </div>
            ` : `
              <div class="empty">Add crops in Crops &amp; Sites and solutions in Solution Finder to activate live seasonal savings modelling.</div>
            `}
          </div>
        </div>
      </section>

      ${pubProjects.length ? `<section class="pub-section">
        <div class="pub-section-head">
          <div>
            <h2>Active Multi-Country Pilot Programmes</h2>
            <div class="muted">End-to-end demonstration programmes spanning grains, tubers, and perishable horticulture (explicitly labelled illustrative pilots).</div>
          </div>
          <button class="btn sm" id="pilots-open-all">Inspect Inside Workspace →</button>
        </div>
        <div class="pilot-grid">
          ${pubProjects.slice(0, 3).map((p) => `
            <article class="pilot-card">
              <div>
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px">
                  <span class="pill gray">${esc(p.commodity)} · ${esc(p.country)}</span>
                  ${statusPill(p.status)}
                </div>
                <h3>${esc(p.name)}</h3>
                <div class="small muted" style="margin-top:4px">${esc(p.region || p.country)} · ${p.milestone_count} payout milestone${p.milestone_count === 1 ? "" : "s"}</div>
              </div>
              <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;padding-top:10px;border-top:1px solid var(--line)" class="small">
                <div><span class="muted">Loss Target</span><br/><b>${p.baseline_loss_pct ?? "—"}% → ${p.target_loss_pct ?? "—"}%</b></div>
                <div><span class="muted">Programme Budget</span><br/><b>$${fmtNum(p.budget, 0)}</b></div>
              </div>
            </article>
          `).join("")}
        </div>
      </section>` : ""}

      <section class="pub-section">
        <div class="pub-section-head">
          <div>
            <h2>Purpose-Built Workspaces for Every Stakeholder</h2>
            <div class="muted">Click any card below to step straight into that stakeholder's live workspace in one click.</div>
          </div>
        </div>
        <div class="solution-grid">
          <article class="sol-card">
            <div>
              <span class="pill">Cooperatives &amp; Storage Operators</span>
              <h3>Eliminate Blind Spots From Harvest to Market</h3>
              <p>Capture crop losses offline in rural hubs, print scannable QR batch tags for every bag or crate, and prove storage quality to wholesale buyers and lenders.</p>
              <ul class="sol-bullets">
                <li>Works without internet and safely resolves duplicate field readings</li>
                <li>Automatic grain moisture and cold-room temperature out-of-range alerts</li>
                <li>Versioned project targets, site issue logs, and printable executive reports</li>
              </ul>
            </div>
            <div class="sol-foot">
              <span class="small muted">Demo: Grace Wanjiku (Nakuru Coop)</span>
              <button class="btn sm primary" data-quick-role="project_manager">Launch Coop Manager Demo →</button>
            </div>
          </article>

          <article class="sol-card">
            <div>
              <span class="pill">Impact Funders &amp; Development Donors</span>
              <h3>Fund Proven Loss Reduction — Not Paper Promises</h3>
              <p>Hold capital in conditional escrow or cooperative co-funding pools that unlock graduated payouts only after independent auditors confirm real crop savings.</p>
              <ul class="sol-bullets">
                <li>Graduated payout tiers tied directly to verified crop-loss reduction</li>
                <li>Multi-funder co-financing pools with automatic proportional refunds</li>
                <li>Balanced double-entry accounting books, CSV export &amp; batch farmer payouts</li>
              </ul>
            </div>
            <div class="sol-foot">
              <span class="small muted">Demo: Lukas Weber (Impact Fund)</span>
              <button class="btn sm primary" data-quick-role="funder">Launch Impact Funder Demo →</button>
            </div>
          </article>

          <article class="sol-card">
            <div>
              <span class="pill blue">Independent Auditors &amp; Verifiers</span>
              <h3>Tamper-Evident Field Assurance &amp; Instant Safeguards</h3>
              <p>Inspect uploaded weighing sheets and lab certificates, complete structured assurance checklists, sign official audit records, or freeze disputed payouts immediately.</p>
              <ul class="sol-bullets">
                <li>Self-verification and same-organisation sign-off blocked automatically</li>
                <li>Flagging a dispute immediately pauses all linked escrow payouts</li>
                <li>Tamper-evident report seals verifiable publicly without exposing farmer data</li>
              </ul>
            </div>
            <div class="sol-foot">
              <span class="small muted">Demo: Dr. Amina Ochieng (Assurance EA)</span>
              <button class="btn sm primary" data-quick-role="reviewer">Launch Auditor Demo →</button>
            </div>
          </article>

          <article class="sol-card">
            <div>
              <span class="pill blue">Agricultural Researchers &amp; Policy Teams</span>
              <h3>Honest Evidence &amp; Rigorous Financial Evaluation</h3>
              <p>Preserve original study licences, limitations, and conflicting findings while modelling intervention ROI and measuring net impact against comparison farms.</p>
              <ul class="sol-bullets">
                <li>Cited FAO, Ceres2030, IFPRI, APHLIS &amp; WRI studies with structured import</li>
                <li>Treated vs. comparison farm trend charts, payback months &amp; CO₂e avoided</li>
                <li>Grounded research assistant that cites real studies and never guesses</li>
              </ul>
            </div>
            <div class="sol-foot">
              <span class="small muted">Demo: Dr. Samuel Mensah (Analyst)</span>
              <button class="btn sm primary" data-quick-role="analyst">Launch Analyst Demo →</button>
            </div>
          </article>
        </div>
      </section>

      <section class="pub-section">
        <div class="pub-section-head">
          <div>
            <h2>Verify Any Report or Receipt Without Signing In</h2>
            <div class="muted">Donors, buyers, and auditors can independently check whether a report seal or payout receipt is authentic — zero personal farmer data is ever revealed.</div>
          </div>
        </div>
        <div class="grid-2">
          <div class="panel">
            <div class="panel-head"><h2>Verify a Report Seal</h2><span class="pill gray">Privacy-Safe</span></div>
            <form id="home-digest-form" style="display:flex;gap:8px;margin-bottom:10px">
              <input name="digest" placeholder="Paste verification code from any AgriVerity report…" value="${esc(sampleDigest)}" required />
              <button class="btn primary" type="submit">Verify</button>
            </form>
            <div id="home-digest-out" class="small muted">Confirms the report has remained completely unaltered since it was sealed.</div>
          </div>
          <div class="panel">
            <div class="panel-head"><h2>Verify a Payout Receipt</h2><span class="pill gray">Independent Check</span></div>
            <form id="home-tx-form" style="display:flex;gap:8px;margin-bottom:10px">
              <input name="tx_hash" placeholder="Paste payout receipt code…" value="${esc(sampleReceipt)}" required />
              <button class="btn blue" type="submit">Check Receipt</button>
            </form>
            <div id="home-tx-out" class="small muted">Confirms the escrow disbursement was finalised and officially recorded.</div>
          </div>
        </div>
      </section>

      <section class="pub-section">
        <div class="grid-2">
          <div class="panel">
            <div class="panel-head"><h2>Observed Value-Chain Loss Hotspots</h2><span class="small muted">${d.hotspots.total_assessments} assessments</span></div>
            ${AVCharts.svgStageLossChart(d.hotspots.stage_hotspots || [])}
            <p class="small muted" style="margin:10px 0 0">${esc(d.hotspots.methodological_note)}</p>
          </div>
          <div class="panel">
            <div class="panel-head"><h2>13-Stage Research Coverage Map</h2><span class="small muted">Transparent evidence gap disclosure</span></div>
            ${AVCharts.svgStageHeatmap(d.evidence_coverage_by_stage)}
          </div>
        </div>
      </section>

      <section class="cta-band">
        <div>
          <h2>Ready to Explore or Deploy AgriVerity?</h2>
          <p>Launch any of the 6 pre-configured stakeholder workspaces in one click, or create your own account with tailored role permissions and a complete audit trail.</p>
        </div>
        <div style="display:flex;gap:10px;flex-wrap:wrap">
          <button class="btn lg primary" id="cta-signin">Sign In (6 Demo Roles Ready)</button>
          <button class="btn lg" id="cta-signup">Create Account</button>
        </div>
      </section>

      <footer class="pub-footer">
        <div><b>AgriVerity</b> · Global Post-Harvest Loss Intelligence, Crop Traceability &amp; Outcome Financing</div>
        <div>Public transparency portal · Demo pilot projects are clearly labelled illustrative; cited FAO, Ceres2030, IFPRI, APHLIS &amp; WRI studies preserve original licences.</div>
      </footer>
    `;

    // Interactive Crop Impact Estimator logic (driven 100% by live database models)
    if (models.length) {
      let activeCropIdx = 0;
      const updateEstimator = () => {
        const m = models[activeCropIdx] || models[0];
        const tonnes = Number($("#roi-vol-slider").value || 50);
        const kg = tonnes * 1000;
        const deltaPct = +Math.max(0, m.baseline_loss_pct - m.reduced_loss_pct).toFixed(1);
        const savedKg = Math.round(kg * (deltaPct / 100));
        const revUsd = Math.round(savedKg * m.price_per_kg);
        const co2Kg = Math.round(savedKg * m.co2_factor);
        const rbfShare = deltaPct >= 10 ? 100 : deltaPct >= 4 ? Math.round(((deltaPct - 4) / 6) * 100) : 0;

        $("#roi-basis-pill").textContent = m.basis || "Live Catalog Data";
        $("#roi-vol-label").textContent = `${tonnes} tonnes (${kg.toLocaleString()} kg)`;
        $("#roi-kpis").innerHTML = `
          <div class="roi-kpi"><small>Loss Reduction</small><strong>${m.baseline_loss_pct}% → ${m.reduced_loss_pct}%</strong></div>
          <div class="roi-kpi"><small>Harvest Saved</small><strong>${(savedKg / 1000).toFixed(1)} t</strong></div>
          <div class="roi-kpi"><small>Income Recovered (@ $${fmtNum(m.price_per_kg, 2)}/kg)</small><strong>$${revUsd.toLocaleString()}</strong></div>
        `;
        $("#roi-rbf-tier").innerHTML = `<b>Outcome-Verified Payout Unlock:</b> ${deltaPct} percentage-point verified reduction → <b>${rbfShare}% milestone unlock</b> · ~<b>${co2Kg.toLocaleString()} kg CO₂e</b> avoided.`;
        $("#roi-caveat").textContent = m.source_note ? `Evidence & prerequisites: ${m.source_note}` : "Grounded in stored commodity catalog and documented interventions.";
      };
      updateEstimator();
      $("#roi-vol-slider").oninput = updateEstimator;
      document.querySelectorAll("[data-crop-idx]").forEach((btn) => {
        btn.onclick = () => {
          activeCropIdx = Number(btn.dataset.cropIdx);
          document.querySelectorAll("[data-crop-idx]").forEach((x) => x.classList.toggle("active", x === btn));
          updateEstimator();
        };
      });
    }

    $("#hero-signin").onclick = () => renderAuthScreen("login");
    $("#hero-verify").onclick = () => { STATE.publicView = "verify"; renderPublicShell(); };
    if ($("#proof-verify-link")) $("#proof-verify-link").onclick = (e) => { e.preventDefault(); STATE.publicView = "verify"; renderPublicShell(); };
    $("#adv-btn-contracts").onclick = () => { STATE.publicView = "stellar-proof"; renderPublicShell(); };
    $("#adv-btn-demo").onclick = () => renderAuthScreen("login");
    if ($("#pilots-open-all")) $("#pilots-open-all").onclick = () => renderAuthScreen("login");
    if ($("#roi-open-analyst")) $("#roi-open-analyst").onclick = (e) => quickRoleSignIn("analyst", e.currentTarget);
    $("#cta-signin").onclick = () => renderAuthScreen("login");
    $("#cta-signup").onclick = () => renderAuthScreen("register");
    document.querySelectorAll("[data-quick-role]").forEach((btn) => {
      btn.onclick = () => quickRoleSignIn(btn.dataset.quickRole, btn);
    });
    bindPublicVerifiers("#home-digest-form", "#home-digest-out", "#home-tx-form", "#home-tx-out");
  }

  function renderPublicEvidence() {
    const evs = STATE.publicData.public_evidence || [];
    $("#pub-main").innerHTML = `
      <div class="page-head">
        <div>
          <h1>Public Agricultural Evidence Library</h1>
          <p>Cited FAO, Ceres2030, IFPRI, and APHLIS studies with reuse licences, methodological limitations, and counter-evidence.</p>
        </div>
        <button class="btn primary" id="ev-pub-signin">Sign In to Curate &amp; Anchor Evidence</button>
      </div>
      <div class="panel" style="padding:14px 16px">
        <input id="pub-ev-search" placeholder="Filter research by commodity, country, stage, or source organisation…" style="margin:0" />
      </div>
      <div id="pub-ev-grid" class="evidence-grid"></div>
    `;
    $("#ev-pub-signin").onclick = () => renderAuthScreen("login");

    const draw = (q = "") => {
      const term = q.trim().toLowerCase();
      const filtered = evs.filter((e) => !term || `${e.title} ${e.source_org} ${e.commodity} ${e.country} ${e.stage} ${e.findings_summary}`.toLowerCase().includes(term));
      $("#pub-ev-grid").innerHTML = filtered.map((e) => `
        <article class="ev-card">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
            <span class="pill gray">${esc(e.commodity || "Multi-crop")} · ${esc(e.stage || "multi-stage")}</span>
            ${statusPill(e.evidence_class)}
          </div>
          <h3>${esc(e.title)}</h3>
          <div class="small muted"><b>${esc(e.source_org)}</b> · ${esc(e.publication_date)} · ${esc(e.country || "Global")} · Licence: <b>${esc(e.licence || "Unspecified")}</b></div>
          <p class="small" style="margin:0">${esc(e.findings_summary || "—")}</p>
          ${e.limitations ? `<div class="small muted"><b>Limitations:</b> ${esc(e.limitations)}</div>` : ""}
          ${e.counter_evidence ? `<div class="small" style="color:var(--amber)"><b>⚠ Counter-evidence:</b> ${esc(e.counter_evidence)}</div>` : ""}
          ${e.doi_or_url ? `<div><a class="small" target="_blank" href="${esc(e.doi_or_url)}">Inspect Original Source ↗</a></div>` : ""}
        </article>
      `).join("") || `<div class="empty">No research records match "${esc(q)}".</div>`;
    };
    draw();
    $("#pub-ev-search").oninput = (e) => draw(e.target.value);
  }

  function renderPublicStellar() {
    const st = STATE.publicData.stellar;
    const comms = STATE.publicData.public_commitments || [];
    const expBase = st.explorer_base || "https://stellar.expert/explorer/testnet";
    const layerRows = [
      ["1. Project Governance Registry", st.contracts.project_registry, "Locks project targets, budgets, policy versions, and multi-party approval rosters so goals cannot be quietly changed mid-season."],
      ["2. Independent Audit Registry", st.contracts.evidence_verification, "Tracks accredited auditors, seals field evidence fingerprints, blocks self-approval automatically, and freezes payouts on any dispute."],
      ["3. Conditional Outcome Escrow", st.contracts.funding_escrow, "Holds donor and cooperative co-funding safely and releases graduated payouts only when independent audits confirm real crop-loss reduction."],
    ];

    $("#pub-main").innerHTML = `
      <div class="page-head">
        <div>
          <h1>How AgriVerity Guarantees Trust &amp; Accountability</h1>
          <p>Farmer identities, private contracts, and raw files stay strictly private off-ledger, while project rules, audit approvals, and escrow payouts are sealed for independent verification.</p>
        </div>
        <button class="btn primary" id="st-pub-signin">Sign In to Workspace</button>
      </div>

      <div class="pillar-grid" style="margin-bottom:22px">
        ${layerRows.map(([name, cid, desc]) => `
          <div class="pillar-card">
            <span class="pill" style="margin-bottom:10px">Active Safeguard</span>
            <h3>${esc(name)}</h3>
            <p style="margin-bottom:12px">${esc(desc)}</p>
            <div class="mono small" style="background:var(--panel-alt);padding:8px 10px;border-radius:8px;border:1px solid var(--line);margin-bottom:10px">Registry ID: ${shortHash(cid)}${copyBtn(cid)}</div>
            ${cid ? `<a class="btn sm" target="_blank" href="${expBase}/contract/${esc(cid)}">View Independent Proof ↗</a>` : ""}
          </div>
        `).join("")}
      </div>

      <div class="panel">
        <div class="panel-head"><h2>Public Tamper-Evident Audit Log (${comms.length} · Zero Personal Data)</h2></div>
        <div class="table-wrap"><table>
          <thead><tr><th>ID</th><th>Record Sealed</th><th>Verification Fingerprint</th><th>Status</th><th>Official Receipt</th></tr></thead>
          <tbody>
            ${comms.map((cm) => `<tr>
              <td>#${cm.id}</td>
              <td>${esc(humanLabel(cm.subject_type))} #${cm.subject_id}</td>
              <td class="mono small">${shortHash(cm.digest)}${copyBtn(cm.digest)}</td>
              <td>${statusPill(cm.chain_status)}</td>
              <td class="mono small">${cm.tx_hash ? `<a target="_blank" href="${expBase}/tx/${esc(cm.tx_hash)}">${shortHash(cm.tx_hash)} ↗</a>` : `<span class="muted">Local audit seal</span>`}</td>
            </tr>`).join("") || `<tr><td colspan="5" class="empty">No audit records yet.</td></tr>`}
          </tbody>
        </table></div>
      </div>
    `;
    $("#st-pub-signin").onclick = () => renderAuthScreen("login");
  }

  function renderPublicVerify() {
    const comms = STATE.publicData.public_commitments || [];
    const feat = STATE.publicData.featured_outcome || null;
    const sampleDigest = (feat && feat.audit_digest) || (comms[0] && comms[0].digest) || "";
    const sampleReceipt = (feat && feat.receipt_hash) || (comms.find((x) => x.tx_hash)?.tx_hash) || "";

    $("#pub-main").innerHTML = `
      <div class="page-head">
        <div>
          <h1>Public Report &amp; Payout Receipt Verifier</h1>
          <p>Donors, buyers, cooperatives, and auditors can independently verify AgriVerity report integrity and escrow payout receipts without creating an account.</p>
        </div>
      </div>
      <div class="grid-2">
        <div class="panel">
          <h2>1. Verify a Report Seal</h2>
          <p class="small muted">Recomputes the sealed report record and confirms whether it has remained completely unaltered since it was recorded.</p>
          <form id="pv-digest-form" class="form-grid">
            <label class="full">64-Character Report Verification Code<input name="digest" value="${esc(sampleDigest)}" required /></label>
            <div class="full actions"><button class="btn primary" type="submit">Verify Report Integrity</button></div>
          </form>
          <div id="pv-digest-out" style="margin-top:14px"></div>
        </div>
        <div class="panel">
          <h2>2. Verify a Payout Receipt</h2>
          <p class="small muted">Independently checks final settlement confirmation for an official escrow disbursement receipt.</p>
          <form id="pv-tx-form" class="form-grid">
            <label class="full">64-Character Payout Receipt Reference<input name="tx_hash" value="${esc(sampleReceipt)}" required /></label>
            <div class="full actions"><button class="btn blue" type="submit">Verify Payout Receipt</button></div>
          </form>
          <div id="pv-tx-out" style="margin-top:14px"></div>
        </div>
      </div>
      ${comms.length ? `<div class="panel">
        <h2>Click Any Recent Audit Seal to Test Verification</h2>
        <div class="chip-row">${comms.slice(0, 6).map((c) => `<button type="button" class="chip" data-pick-dig="${esc(c.digest)}">${esc(humanLabel(c.subject_type))} #${c.subject_id} · ${shortHash(c.digest)}</button>`).join("")}</div>
      </div>` : ""}
    `;
    bindPublicVerifiers("#pv-digest-form", "#pv-digest-out", "#pv-tx-form", "#pv-tx-out");
    document.querySelectorAll("[data-pick-dig]").forEach((b) => {
      b.onclick = () => {
        const f = $("#pv-digest-form");
        f.digest.value = b.dataset.pickDig;
        f.dispatchEvent(new Event("submit", { cancelable: true, bubbles: true }));
      };
    });
  }

  function bindPublicVerifiers(digFormSel, digOutSel, txFormSel, txOutSel) {
    const df = $(digFormSel);
    if (df) {
      df.onsubmit = async (e) => {
        e.preventDefault();
        const digest = new FormData(e.target).get("digest").trim();
        $(digOutSel).textContent = "Checking report seal…";
        try {
          const r = await api(`/api/public/verify/${encodeURIComponent(digest)}`, { publicOnly: true });
          $(digOutSel).innerHTML = r.found
            ? `<div class="notice success"><div><b>VERIFIED MATCH ✓</b> ${esc(humanLabel(r.subject_type))} #${r.subject_id} · Integrity: <b>${r.manifest_integrity_valid ? "INTACT" : "ALTERED"}</b> · Status: ${statusPill(r.chain_status)}</div>${r.explorer_tx_url ? `<a target="_blank" href="${esc(r.explorer_tx_url)}">Official Receipt ↗</a>` : ""}</div>`
            : `<div class="notice">No audit record found matching that verification code.</div>`;
        } catch (err) {
          $(digOutSel).innerHTML = `<div class="notice danger">${esc(err.message)}</div>`;
        }
      };
    }
    const tf = $(txFormSel);
    if (tf) {
      tf.onsubmit = async (e) => {
        e.preventDefault();
        const tx = new FormData(e.target).get("tx_hash").trim();
        $(txOutSel).textContent = "Checking payout receipt…";
        try {
          const r = await api(`/api/stellar/tx/${encodeURIComponent(tx)}/verify`, { publicOnly: true });
          $(txOutSel).innerHTML = r.verified_on_chain
            ? `<div class="notice success"><div><b>PAYOUT CONFIRMED ✓</b> Ledger Sequence #${r.ledger}</div><a target="_blank" href="${esc(r.explorer_url)}">View Independent Receipt ↗</a></div>`
            : `<div class="notice">Status: <b>${esc(humanLabel(r.status))}</b> ${esc(r.note || "")}</div>`;
        } catch (err) {
          $(txOutSel).innerHTML = `<div class="notice danger">${esc(err.message)}</div>`;
        }
      };
    }
  }

  // ═══════════════════════════════════════════════════════════════════════════
  // DEDICATED SPLIT-SCREEN SIGN IN / CREATE ACCOUNT EXPERIENCE
  // ═══════════════════════════════════════════════════════════════════════════

  async function renderAuthScreen(tab = "login") {
    STATE.mode = "auth";
    STATE.authTab = tab;
    let orgs = STATE.publicOrgs || [];
    if (!orgs.length) {
      try {
        orgs = await api("/api/public/organisations", { publicOnly: true });
        STATE.publicOrgs = orgs;
      } catch (_) {}
    }

    $("#root").innerHTML = `
      <div class="auth-screen">
        <aside class="auth-brand-pane">
          <div>
            <div style="display:flex;justify-content:space-between;align-items:center;gap:12px">
              <div class="brand-wrap" id="auth-back-brand">
                <div class="brand-mark">${BRAND_SVG}</div>
                <div>
                  <div class="brand-name" style="color:#fff">Agri<span style="color:#95f2c4">Verity</span></div>
                  <div class="brand-tag" style="color:rgba(220,247,232,0.75)">Role-Based Workspace</div>
                </div>
              </div>
              <button class="btn sm" id="auth-back-public" style="background:rgba(255,255,255,0.12);color:#fff;border-color:rgba(255,255,255,0.25)">← Public Portal</button>
            </div>

            <h1>Choose Your Role in One Click</h1>
            <p>Each demo role signs into its own tailored workspace with realistic data, clear actions, and role-based permissions.</p>

            <div class="demo-roles-grid">
              ${DEMO_ACCOUNTS.map((a, idx) => `
                <button type="button" class="role-card-btn" data-demo-login="${idx}">
                  <div class="rc-role">${esc(a.label)}</div>
                  <div class="rc-name">${esc(a.name)}</div>
                  <div class="rc-desc">${esc(a.desc)}</div>
                </button>
              `).join("")}
            </div>
          </div>

          <div class="small" style="opacity:0.78;margin-top:24px;border-top:1px solid rgba(255,255,255,0.16);padding-top:14px">
            Bank-grade password encryption · Instant sign-out protection · Role-scoped permissions · Complete audit history.
          </div>
        </aside>

        <section class="auth-form-pane">
          <div class="auth-card">
            <div class="auth-tabs">
              <button type="button" class="${tab === "login" ? "active" : ""}" id="tab-login">Sign In</button>
              <button type="button" class="${tab === "register" ? "active" : ""}" id="tab-register">Create Account</button>
            </div>

            <div id="auth-error" class="notice danger hidden"></div>

            ${tab === "login" ? `
              <h2 style="margin:0 0 6px;font-size:21px">Welcome back</h2>
              <p class="small muted" style="margin:0 0 18px">Sign in with your account credentials or pick any role card on the left.</p>
              <form id="login-form" class="form-grid">
                <label class="full">Work Email<input name="email" type="email" required placeholder="you@organisation.org" autocomplete="email" /></label>
                <label class="full">Password<input name="password" type="password" required placeholder="Enter your password" autocomplete="current-password" /></label>
                <div class="full" style="margin-top:4px"><button class="btn lg primary" style="width:100%" type="submit">Sign In to Workspace →</button></div>
              </form>
            ` : `
              <h2 style="margin:0 0 6px;font-size:21px">Create your workspace account</h2>
              <p class="small muted" style="margin:0 0 18px">Choose your operational role and organisation to enter your tailored workspace.</p>
              <form id="register-form" class="form-grid">
                <label class="full">Full Name *<input name="full_name" required placeholder="e.g., Jane Njeri" /></label>
                <label class="full">Work Email *<input name="email" type="email" required placeholder="jane@cooperative.org" /></label>
                <label class="full">Password (min 8 chars) *<input name="password" type="password" required minlength="8" placeholder="Create a strong password" /></label>
                <label>Operational Role<select name="role">
                  <option value="analyst">Research Analyst</option>
                  <option value="project_manager">Project Manager</option>
                  <option value="field_officer">Field Officer</option>
                  <option value="reviewer">Independent Verifier</option>
                  <option value="funder">Impact Funder</option>
                  <option value="viewer">Read-Only Observer</option>
                </select></label>
                <label>Organisation<select name="org_id">
                  <option value="">Independent</option>
                  ${orgs.map((o) => `<option value="${o.id}">${esc(o.name)}</option>`).join("")}
                </select></label>
                <label class="full">Treasury Account ID (Optional)<input name="stellar_address" placeholder="Optional 56-character public account ID for payouts" /></label>
                <div class="full" style="margin-top:4px"><button class="btn lg primary" style="width:100%" type="submit">Create Account &amp; Enter Workspace →</button></div>
              </form>
            `}
          </div>
        </section>
      </div>
    `;

    const goBack = () => {
      if (STATE.user && STATE.token) enterAuthenticatedWorkspace(STATE.view);
      else enterPublicPortal("home");
    };
    $("#auth-back-public").onclick = goBack;
    $("#auth-back-brand").onclick = goBack;
    $("#tab-login").onclick = () => renderAuthScreen("login");
    $("#tab-register").onclick = () => renderAuthScreen("register");

    const showErr = (msg) => {
      const el = $("#auth-error");
      el.textContent = msg;
      el.classList.remove("hidden");
    };

    const completeAuth = async (res, label) => {
      STATE.token = res.access_token;
      localStorage.setItem("av_jwt", res.access_token);
      const me = await api("/api/auth/me", { noRedirectOn401: true });
      STATE.user = me;
      toast(`Signed in as ${me.name} (${label || me.role})`);
      const targetView = (ROLE_CONFIG[me.role] || ROLE_CONFIG.viewer).defaultView;
      enterAuthenticatedWorkspace(targetView);
    };

    document.querySelectorAll("[data-demo-login]").forEach((btn) => {
      btn.onclick = async () => {
        const acct = DEMO_ACCOUNTS[Number(btn.dataset.demoLogin)];
        btn.disabled = true;
        try {
          const res = await api("/api/auth/login", {
            method: "POST",
            publicOnly: true,
            body: JSON.stringify({ email: acct.email, password: acct.pass }),
          });
          await completeAuth(res, acct.label);
        } catch (err) {
          btn.disabled = false;
          showErr(err.message);
        }
      };
    });

    if ($("#login-form")) {
      $("#login-form").onsubmit = async (e) => {
        e.preventDefault();
        try {
          const res = await api("/api/auth/login", {
            method: "POST",
            publicOnly: true,
            body: JSON.stringify(Object.fromEntries(new FormData(e.target).entries())),
          });
          await completeAuth(res);
        } catch (err) { showErr(err.message); }
      };
    }

    if ($("#register-form")) {
      $("#register-form").onsubmit = async (e) => {
        e.preventDefault();
        try {
          const d = Object.fromEntries(new FormData(e.target).entries());
          d.org_id = d.org_id ? Number(d.org_id) : null;
          const res = await api("/api/auth/register", {
            method: "POST",
            publicOnly: true,
            body: JSON.stringify(d),
          });
          await completeAuth(res);
        } catch (err) { showErr(err.message); }
      };
    }
  }

  // ═══════════════════════════════════════════════════════════════════════════
  // EXPERIENCE B: AUTHENTICATED ROLE-BASED WORKSPACE (SIGNED IN)
  // ═══════════════════════════════════════════════════════════════════════════

  function enterAuthenticatedWorkspace(initialView) {
    STATE.mode = "app";
    const cfg = roleCfg();
    STATE.view = cfg.views.includes(initialView) ? initialView : cfg.defaultView;
    renderAppShell();
    refreshBadges();
    navigate(STATE.view);
  }

  function renderAppShell() {
    const u = STATE.user;
    const cfg = roleCfg();
    const allowedSet = new Set(cfg.views);
    const items = NAV_CATALOG.filter((n) => allowedSet.has(n.id));
    const grouped = [];
    for (const item of items) {
      let g = grouped.find((x) => x.name === item.group);
      if (!g) { g = { name: item.group, items: [] }; grouped.push(g); }
      g.items.push(item);
    }

    const online = navigator.onLine && !STATE.offlineSimulated;

    $("#root").innerHTML = `
      <div class="app-shell">
        <aside class="app-sidebar">
          <div class="sidebar-head">
            <div class="brand-wrap" id="app-brand">
              <div class="brand-mark">${BRAND_SVG}</div>
              <div>
                <div class="brand-name">Agri<span>Verity</span></div>
                <div class="brand-tag">${esc(cfg.title)}</div>
              </div>
            </div>
          </div>

          <nav class="sidebar-scroll" id="app-nav">
            ${grouped.map((g) => `
              <div class="nav-group">${esc(g.name)}</div>
              ${g.items.map((it) => `
                <button class="nav-btn ${STATE.view === it.id ? "active" : ""}" data-nav="${it.id}">
                  <span class="nav-left">${ICONS[it.id] || ""}<span>${esc(it.label)}</span></span>
                  ${it.badge ? `<span class="nav-badge" id="badge-${it.badge}">${it.badge === "offline" ? STATE.offlineQueue.length : (STATE.counts[it.badge] ?? "·")}</span>` : ""}
                </button>
              `).join("")}
            `).join("")}
          </nav>

          <div class="profile-card">
            <div class="profile-top">
              <div class="avatar">${esc(initials(u.name))}</div>
              <div class="profile-meta">
                <div class="profile-name" title="${esc(u.name)}">${esc(u.name)}</div>
                <div class="profile-org" title="${esc(u.organisation_name)}">${esc(u.organisation_name)}</div>
              </div>
            </div>
            <div style="margin-bottom:10px;display:flex;align-items:center;justify-content:space-between;gap:6px">
              <span class="pill ${cfg.badgeCls}">${esc(humanLabel(u.role))}</span>
              <span class="small muted">Signed In ✓</span>
            </div>
            <div class="profile-btns">
              <button class="btn sm" id="btn-switch-acct">Switch Role</button>
              <button class="btn sm danger" id="btn-sign-out">Sign Out</button>
            </div>
          </div>
        </aside>

        <div class="app-main-wrap">
          <header class="app-topbar">
            <div class="topbar-left">
              <div class="topbar-title" id="topbar-title">Workspace</div>
              <span class="pill gray" id="topbar-org-pill">${esc(u.organisation_name)}</span>
            </div>
            <div class="topbar-right">
              <button class="search-trigger" id="btn-cmd-search" type="button">
                <span>Search records…</span><span class="kbd">⌘K</span>
              </button>
              ${["admin","funder","project_manager"].includes(u.role) ? `<button class="btn sm" id="btn-wallet-connect">${STATE.connectedWallet ? shortHash(STATE.connectedWallet) : "Settlement Account"}</button>` : ""}
              <span class="pill ${online ? "" : "amber"}" id="conn-pill">${online ? `<span class="pulse-dot"></span> Online` : "Offline Mode"}</span>
              <button class="btn sm ghost" data-theme-toggle>${STATE.theme === "dark" ? "☀ Light" : "☾ Dark"}</button>
            </div>
          </header>
          <main class="app-content" id="app-root"></main>
        </div>
      </div>
    `;

    $("#app-brand").onclick = () => navigate(cfg.defaultView);
    document.querySelectorAll("[data-nav]").forEach((b) => {
      b.onclick = () => navigate(b.dataset.nav);
    });
    document.querySelectorAll("[data-theme-toggle]").forEach((b) => {
      b.onclick = () => applyTheme(STATE.theme === "dark" ? "light" : "dark");
    });
    $("#btn-switch-acct").onclick = () => renderAuthScreen("login");
    $("#btn-sign-out").onclick = handleSignOut;
    $("#btn-cmd-search").onclick = openCommandSearchModal;
    if ($("#btn-wallet-connect")) $("#btn-wallet-connect").onclick = connectWalletModal;
  }

  async function handleSignOut() {
    try {
      await api("/api/auth/logout", { method: "POST", noRedirectOn401: true });
    } catch (_) {}
    STATE.token = "";
    STATE.user = null;
    localStorage.removeItem("av_jwt");
    toast("Signed out securely — returned to Public Transparency Portal");
    enterPublicPortal("home");
  }

  function updateAppChrome() {
    if (STATE.mode !== "app") return;
    const online = navigator.onLine && !STATE.offlineSimulated;
    const cp = $("#conn-pill");
    if (cp) {
      cp.innerHTML = online ? `<span class="pulse-dot"></span> Online` : "Offline Mode";
      cp.className = `pill ${online ? "" : "amber"}`;
    }
    const wb = $("#btn-wallet-connect");
    if (wb) wb.textContent = STATE.connectedWallet ? shortHash(STATE.connectedWallet) : "Settlement Account";
    saveQueue();
  }

  async function refreshBadges() {
    if (STATE.mode !== "app") return;
    try {
      const [d, st] = await Promise.all([api("/api/dashboard"), api("/api/integrations/stellar")]);
      STATE.counts = d.counts || {};
      STATE.stellarStatus = st;
      Object.entries(STATE.counts).forEach(([k, v]) => {
        const el = $(`#badge-${k}`);
        if (el) el.textContent = String(v ?? 0);
      });
      saveQueue();
    } catch (_) {}
  }

  function openCommandSearchModal() {
    openModal("Quick Search Across Workspace", `
      <form id="cmd-search-form" style="display:flex;gap:8px;margin-bottom:14px">
        <input name="q" id="cmd-search-input" placeholder="Search evidence, projects, lots, interventions, audit digests…" autofocus required />
        <button class="btn primary" type="submit">Search</button>
      </form>
      <div id="cmd-search-results" class="small muted">Type a keyword like Maize, Potato, Hermetic, LOT, FAO, or a transaction hash.</div>
    `);
    setTimeout(() => $("#cmd-search-input")?.focus(), 40);
    $("#cmd-search-form").onsubmit = async (e) => {
      e.preventDefault();
      const rawQuery = new FormData(e.target).get("q");
      const q = rawQuery.trim().toLowerCase();
      $("#cmd-search-results").textContent = "Searching…";
      const [evs, projs, lots, ivs, comms] = await Promise.all([
        api("/api/evidence"),
        api("/api/projects"),
        api("/api/lots"),
        api("/api/interventions"),
        api("/api/stellar/commitments"),
      ]);
      const allowed = new Set(roleCfg().views);
      const hits = [];
      evs.filter((x) => `${x.title} ${x.commodity} ${x.country} ${x.source_org}`.toLowerCase().includes(q))
        .slice(0, 5).forEach((x) => hits.push({ kind: "Evidence", title: x.title, sub: `${x.source_org} · ${x.commodity}`, view: "evidence" }));
      projs.filter((x) => `${x.name} ${x.commodity} ${x.country} ${x.policy_hash}`.toLowerCase().includes(q))
        .slice(0, 5).forEach((x) => hits.push({ kind: "Project", title: x.name, sub: `${x.commodity} · ${x.country} · ${x.status}`, view: "projects" }));
      lots.filter((x) => `${x.code} ${x.commodity} ${x.origin} ${x.current_location}`.toLowerCase().includes(q))
        .slice(0, 5).forEach((x) => hits.push({ kind: "Lot", title: `${x.code} (${x.commodity})`, sub: `${x.current_quantity} ${x.unit} · ${x.current_location}`, view: "lots" }));
      ivs.filter((x) => `${x.name} ${x.category} ${(x.suitable_commodities || []).join(" ")}`.toLowerCase().includes(q))
        .slice(0, 5).forEach((x) => hits.push({ kind: "Intervention", title: x.name, sub: `${x.category} · ${x.evidence_strength}`, view: "interventions" }));
      comms.filter((x) => `${x.digest} ${x.tx_hash} ${x.contract_id}`.toLowerCase().includes(q))
        .slice(0, 5).forEach((x) => hits.push({ kind: "Audit Seal", title: `${humanLabel(x.subject_type)} #${x.subject_id}`, sub: `Seal ${shortHash(x.digest)} · ${humanLabel(x.chain_status)}`, view: "stellar" }));

      $("#cmd-search-results").innerHTML = hits.length
        ? hits.map((h) => `<div class="card-item" style="display:flex;justify-content:space-between;align-items:center;gap:12px">
            <div><span class="pill blue">${esc(h.kind)}</span> <b style="margin-left:6px">${esc(h.title)}</b><div class="small muted" style="margin-top:3px">${esc(h.sub)}</div></div>
            ${allowed.has(h.view) ? `<button class="btn sm primary" data-search-go="${h.view}">Open →</button>` : `<span class="small muted">Outside role scope</span>`}
          </div>`).join("")
        : `<div class="empty">No records matched "${esc(rawQuery)}".</div>`;
      document.querySelectorAll("[data-search-go]").forEach((b) => {
        b.onclick = () => { closeModal(); navigate(b.dataset.searchGo); };
      });
    };
  }

  async function connectWalletModal() {
    const extApi = window.varial || window.varialApi || window.freighterApi;
    const hasExt = typeof extApi !== "undefined";
    openModal("Link External Settlement Account", `
      <div class="notice info">
        <b>Non-Custodial Treasury Security:</b> AgriVerity NEVER asks for or stores private signing keys. Link an external treasury signer or enter a public settlement account ID to verify live balances.
      </div>
      ${hasExt ? `<button class="btn primary" id="btn-freighter-native" style="margin-bottom:12px">Connect Browser Treasury Signer</button>` : `<p class="small muted">Enter any organisation or cooperative public settlement account ID below to verify balances.</p>`}
      <form id="manual-wallet-form" class="form-grid">
        <label class="full">Public Settlement Account ID<input name="public_key" required minlength="56" maxlength="56" value="${esc(STATE.connectedWallet || STATE.user?.stellar_address || "")}" placeholder="Paste 56-character public account ID (starts with G or C)" /></label>
        <div class="full actions">
          ${STATE.connectedWallet ? `<button type="button" class="btn danger" id="btn-wallet-disconnect">Unlink Account</button>` : ""}
          <button type="submit" class="btn primary">Link &amp; Check Balance</button>
        </div>
      </form>
      <div id="wallet-balance-out" style="margin-top:12px"></div>
    `);

    if (hasExt && $("#btn-freighter-native")) {
      $("#btn-freighter-native").onclick = async () => {
        try {
          const res = await extApi.requestAccess();
          const addr = typeof res === "string" ? res : res.address;
          STATE.connectedWallet = addr;
          localStorage.setItem("av_wallet", addr);
          updateAppChrome();
          toast(`Linked settlement account ${shortHash(addr)}`);
          closeModal();
        } catch (err) { toast(err.message || "Connection cancelled", "error"); }
      };
    }
    if ($("#btn-wallet-disconnect")) {
      $("#btn-wallet-disconnect").onclick = () => {
        STATE.connectedWallet = "";
        localStorage.removeItem("av_wallet");
        updateAppChrome(); closeModal(); toast("Settlement account unlinked");
      };
    }
    $("#manual-wallet-form").onsubmit = async (e) => {
      e.preventDefault();
      const pk = new FormData(e.target).get("public_key").trim();
      if (!/^[GC][A-Z2-7]{55}$/.test(pk)) {
        toast("Must be a valid 56-character public account ID (starting with G or C). Never enter private signing keys!", "error");
        return;
      }
      STATE.connectedWallet = pk;
      localStorage.setItem("av_wallet", pk);
      updateAppChrome();
      $("#wallet-balance-out").textContent = "Checking live treasury balance…";
      try {
        const res = await api(`/api/stellar/accounts/${encodeURIComponent(pk)}/balance`);
        if (res.funded && res.balances && res.balances.length) {
          const bals = res.balances.map((b) => `<b>${fmtNum(b.balance, 2)} ${esc(b.asset === "XLM" ? "Network Units" : b.asset)}</b>`).join(" · ");
          $("#wallet-balance-out").innerHTML = `<div class="notice success">Linked <code>${esc(shortHash(pk))}</code><br/>Verified Available Balances: ${bals}</div>`;
        } else {
          $("#wallet-balance-out").innerHTML = `<div class="notice">${esc(res.note || "Treasury account linked locally.")}</div>`;
        }
      } catch (_) {
        $("#wallet-balance-out").innerHTML = `<div class="notice">Treasury account linked locally (live balance unavailable offline).</div>`;
      }
    };
  }

  function roleBannerHtml(actionsHtml = "") {
    const u = STATE.user;
    const cfg = roleCfg();
    return `<div class="role-banner">
      <div>
        <span class="pill" style="background:rgba(255,255,255,0.15);color:#aef6d1">${esc(cfg.title)} · ${esc(u.organisation_name)}</span>
        <h2>Welcome, ${esc(u.name.split(" ")[0])}</h2>
        <p>${esc(cfg.summary)}</p>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap">${actionsHtml}</div>
    </div>`;
  }

  // ── VIEW 1: COMMAND CENTER OVERVIEW ─────────────────────────────────────────
  async function renderOverview() {
    const [d, eco, st] = await Promise.all([
      api("/api/dashboard"),
      api("/api/analytics/ecosystem"),
      api("/api/integrations/stellar"),
    ]);
    STATE.stellarStatus = st;
    const c = d.counts;
    const escSum = d.escrow_summary || {};
    const expBase = st.explorer_base || "https://stellar.expert/explorer/testnet";
    const available = Math.max(0, Number(escSum.funded || 0) - Number(escSum.released || 0) - Number(escSum.refunded || 0));
    const unfunded = Math.max(0, Number(escSum.committed || 0) - Number(escSum.funded || 0));

    $("#app-root").innerHTML = `
      ${roleBannerHtml(`
        ${roleCfg().views.includes("projects") ? `<button class="btn-on-dark" id="btn-go-projects">Projects &amp; Milestones</button>` : ""}
        <button class="btn-on-dark" onclick="window.print()">🖨 Print Executive Brief</button>
        ${roleCfg().views.includes("finance") ? `<button class="btn-on-dark-solid" id="btn-go-finance">Funding &amp; Escrow →</button>` : (roleCfg().views.includes("stellar") ? `<button class="btn-on-dark-solid" id="btn-go-audit">Audit &amp; Receipts →</button>` : "")}
      `)}

      <div class="stats-grid">
        <div class="stat"><small>Cited Research</small><strong>${c.evidence}</strong><div class="stat-sub">FAO · Ceres2030 · IFPRI · WRI</div></div>
        <div class="stat"><small>Crop Loss Records</small><strong>${c.loss_assessment}</strong><div class="stat-sub">Weight, grade &amp; value distinct</div></div>
        <div class="stat"><small>Programmes / Milestones</small><strong>${c.project} / ${c.milestone}</strong><div class="stat-sub">Version-locked targets</div></div>
        <div class="stat"><small>Escrow Funded / Paid Out</small><strong>$${fmtNum(escSum.funded, 0)} / $${fmtNum(escSum.released, 0)}</strong><div class="stat-sub">${d.ledger_balanced ? "Books Balanced ✓" : "Check Books"}</div></div>
      </div>

      <div class="grid-2">
        <div class="panel">
          <div class="panel-head"><h2>Harvest-to-Market Loss Hotspots</h2>${roleCfg().views.includes("losses") ? `<button class="btn sm" onclick="window._nav('losses')">Full Loss Tracker →</button>` : ""}</div>
          ${AVCharts.svgStageLossChart((eco.hotspots && eco.hotspots.stage_hotspots) || [])}
          <p class="small muted" style="margin:10px 0 0">${esc(eco.hotspots.methodological_note)}</p>
        </div>

        <div class="panel">
          <div class="panel-head"><h2>Escrow Capital Allocation</h2>${roleCfg().views.includes("finance") ? `<button class="btn sm" onclick="window._nav('finance')">Funding Desk →</button>` : ""}</div>
          ${AVCharts.svgDonutChart(
            [
              { label: "Paid Out (Verified Results)", value: escSum.released || 0, display: `$${fmtNum(escSum.released, 0)}`, color: "#146c43" },
              { label: "Held in Escrow Vault", value: available, display: `$${fmtNum(available, 0)}`, color: "#1a56a8" },
              { label: "Refunded to Co-Funders", value: escSum.refunded || 0, display: `$${fmtNum(escSum.refunded, 0)}`, color: "#c9851e" },
              { label: "Committed Unfunded", value: unfunded, display: `$${fmtNum(unfunded, 0)}`, color: "#cbd6cc" },
            ],
            `$${fmtNum(escSum.funded, 0)}`,
            "Funded Escrow"
          )}
          <div style="margin-top:14px;border-top:1px solid var(--line);padding-top:12px;display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap" class="small">
            <div>Accounting Books: <b>${d.ledger_balanced ? "Balanced (Debits = Credits) ✓" : "Needs Review"}</b> · Verified Reviews: <b>${d.verification_breakdown.approved || 0}</b></div>
            ${roleCfg().views.includes("stellar") ? `<button class="btn sm" onclick="window._nav('stellar')">Audit &amp; Receipts →</button>` : ""}
          </div>
        </div>
      </div>

      <div class="panel">
        <div class="panel-head"><h2>13-Stage Research Coverage Map</h2><span class="small muted">Highlights under-researched stages honestly</span></div>
        ${AVCharts.svgStageHeatmap(eco.evidence_coverage_by_stage)}
      </div>

      <div class="grid-2">
        <div class="panel">
          <div class="panel-head"><h2>Cross-Programme Impact Outcomes</h2>${roleCfg().views.includes("evaluations") ? `<button class="btn sm" onclick="window._nav('evaluations')">Impact &amp; Savings →</button>` : ""}</div>
          <div class="table-wrap"><table>
            <thead><tr><th>Programme</th><th>Method</th><th>Before → After</th><th>Net Financial Gain</th><th>Verified</th></tr></thead>
            <tbody>
              ${(eco.intervention_performance || []).map((p) => `<tr>
                <td><b>${esc(p.project_name)}</b><div class="small muted">${esc(p.commodity)} · ${esc(p.country)}</div></td>
                <td class="small">${esc(humanLabel(p.design))}</td>
                <td>${p.baseline_value}% → <b>${p.followup_value}%</b>${p.did_effect !== null ? `<div class="small muted">Net Adjusted: ${p.did_effect}%</div>` : ""}</td>
                <td>$${fmtNum(p.net_economic_benefit, 0)} ${p.roi_pct !== null ? `<div class="small muted">ROI: ${p.roi_pct}%</div>` : ""}</td>
                <td>${p.independently_verified ? statusPill("approved") : statusPill("pending")}</td>
              </tr>`).join("") || `<tr><td colspan="5" class="empty">No impact evaluations recorded yet.</td></tr>`}
            </tbody>
          </table></div>
        </div>

        <div class="panel">
          <div class="panel-head"><h2>Recent Activity Log</h2>${roleCfg().views.includes("governance") ? `<button class="btn sm" onclick="window._nav('governance')">Organisation &amp; Admin →</button>` : ""}</div>
          <div class="table-wrap"><table>
            <thead><tr><th>Action</th><th>Record</th><th>Actor</th><th>Time</th></tr></thead>
            <tbody>
              ${d.recent_activity.slice(0, 8).map((a) => `<tr>
                <td>${statusPill(a.action)}</td>
                <td>${esc(humanLabel(a.entity_type))} #${a.entity_id ?? ""}</td>
                <td class="small">${esc(a.actor)}</td>
                <td class="small muted">${fmtDate(a.created_at)}</td>
              </tr>`).join("") || `<tr><td colspan="4" class="empty">No activity recorded yet.</td></tr>`}
            </tbody>
          </table></div>
        </div>
      </div>
    `;

    if ($("#btn-go-projects")) $("#btn-go-projects").onclick = () => navigate("projects");
    if ($("#btn-go-finance")) $("#btn-go-finance").onclick = () => navigate("finance");
    if ($("#btn-go-audit")) $("#btn-go-audit").onclick = () => navigate("stellar");
  }

  // ── VIEW 2: EVIDENCE LIBRARY ────────────────────────────────────────────────
  async function renderEvidence(filters = {}) {
    const qs = new URLSearchParams(filters).toString();
    const rows = await api(`/api/evidence${qs ? "?" + qs : ""}`);
    const canWrite = isWriteAllowed(["admin", "analyst", "project_manager", "reviewer"]);

    $("#app-root").innerHTML = `
      ${STATE.user.role === "analyst" ? roleBannerHtml(`<button class="btn-on-dark-solid" onclick="window._nav('ai')">Ask Research Assistant →</button>`) : ""}
      <div class="page-head">
        <div><h1>Research &amp; Evidence Library</h1><p>Trusted agricultural studies with original licences, limitations, counter-evidence, uploaded lab files, and tamper-evident audit seals.</p></div>
        ${canWrite ? `<div style="display:flex;gap:8px">
          <button class="btn" id="btn-bulk-ev">⬆ Bulk Dataset Import</button>
          <button class="btn primary" id="btn-new-ev">＋ Add Research Source</button>
        </div>` : `<span class="pill gray">Read-Only Access</span>`}
      </div>

      <div class="panel">
        <form id="ev-filter" class="form-grid cols-3" style="margin-bottom:14px">
          <label>Search text<input name="q" value="${esc(filters.q || "")}" placeholder="FAO, hermetic, potato, moisture…" /></label>
          <label>Crop / Commodity<input name="commodity" value="${esc(filters.commodity || "")}" placeholder="Maize, Potatoes, Tomatoes…" /></label>
          <label>Source Type<select name="evidence_class">
            <option value="">All source types</option>
            ${["direct_measurement","survey_reported","modelled","literature_derived","expert_assessed","synthetic","independently_verified"].map((c) => `<option value="${c}" ${filters.evidence_class === c ? "selected" : ""}>${esc(humanLabel(c))}</option>`).join("")}
          </select></label>
          <div class="full actions" style="margin-top:0"><button class="btn sm" type="submit">Apply Filter</button></div>
        </form>
        <div class="table-wrap"><table>
          <thead><tr><th>ID</th><th>Study &amp; Provenance</th><th>Crop / Stage</th><th>Type</th><th>Licence</th><th>Actions</th></tr></thead>
          <tbody>
            ${rows.map((r) => `<tr>
              <td>#${r.id}</td>
              <td><b>${esc(r.title)}</b><div class="small muted">${esc(r.source_org)} · ${esc(r.publication_date)} · ${esc(r.study_design || humanLabel(r.method))}</div>${r.counter_evidence ? `<div class="small" style="color:var(--amber)">⚠ Counter-evidence: ${esc(r.counter_evidence)}</div>` : ""}</td>
              <td>${esc(r.commodity || "—")} / ${esc(humanLabel(r.stage))}<div class="small muted">${esc(r.country || "Global")}</div></td>
              <td>${statusPill(r.evidence_class)}</td>
              <td class="small">${esc(r.licence || "Unspecified")}</td>
              <td style="white-space:nowrap">
                <button class="btn sm" data-ev-view="${r.id}">Inspect &amp; Files</button>
                ${canWrite ? `<button class="btn sm blue" data-ev-commit="${r.id}">Seal Record</button>` : ""}
              </td>
            </tr>`).join("") || `<tr><td colspan="6" class="empty">No matching research records.</td></tr>`}
          </tbody>
        </table></div>
      </div>
    `;
    $("#ev-filter").onsubmit = (e) => {
      e.preventDefault();
      const fd = Object.fromEntries(new FormData(e.target).entries());
      Object.keys(fd).forEach((k) => !fd[k] && delete fd[k]);
      renderEvidence(fd);
    };
    if ($("#btn-new-ev")) $("#btn-new-ev").onclick = openEvidenceForm;
    if ($("#btn-bulk-ev")) $("#btn-bulk-ev").onclick = openBulkEvidenceModal;
    document.querySelectorAll("[data-ev-view]").forEach((b) => (b.onclick = () => inspectEvidence(Number(b.dataset.evView), canWrite)));
    document.querySelectorAll("[data-ev-commit]").forEach((b) => {
      b.onclick = async () => {
        try {
          const res = await api(`/api/evidence/${b.dataset.evCommit}/commitment`, { method: "POST" });
          toast(`Audit seal #${res.id} generated`);
          openModal("Tamper-Evident Audit Seal Generated", `
            <div class="notice success">This research record is now sealed. Anyone can verify that it has not been altered using the verification code below.</div>
            <p><b>Verification Code:</b> <span class="mono">${esc(res.digest)}</span>${copyBtn(res.digest)}</p>
            <p><b>Audit Status:</b> ${statusPill(res.chain_status)}</p>
            <div class="actions"><button class="btn primary" id="btn-submit-chain">Publish External Audit Proof</button></div>
            <details style="margin-top:12px"><summary class="small muted" style="cursor:pointer">View Sealed Record Details</summary><pre class="code-box" style="margin-top:8px">${esc(JSON.stringify(res.manifest, null, 2))}</pre></details>
          `);
          $("#btn-submit-chain").onclick = async () => {
            const sub = await api(`/api/stellar/commitments/${res.id}/submit`, { method: "POST" });
            toast(`Audit seal status: ${humanLabel(sub.chain_status)}`);
            openModal("External Audit Proof Prepared", `
              <div class="notice info">Status: ${statusPill(sub.chain_status)} — External treasury sign-off payload prepared safely without storing private keys.</div>
              <details open><summary class="small muted" style="cursor:pointer">Technical Proof Record</summary><pre class="code-box" style="margin-top:8px">${esc(JSON.stringify(sub, null, 2))}</pre></details>
            `);
            refreshBadges();
          };
          refreshBadges();
        } catch (err) { toast(err.message, "error"); }
      };
    });
  }

  function openBulkEvidenceModal() {
    const sample = JSON.stringify([{
      title: "WRI Food Loss and Waste Accounting and Reporting Standard (Version 1.0)",
      source_org: "World Resources Institute (WRI)",
      publication_date: "2024-01-01",
      country: "Global",
      commodity: "Multi-crop",
      stage: "processing",
      evidence_class: "literature_derived",
      findings_summary: "Defines globally consistent scope, material types, destinations, and quantification methods for FLW accounting.",
      limitations: "Accounting framework only; does not prescribe intervention efficacy.",
      licence: "CC BY 4.0",
    }], null, 2);
    openModal("Bulk Research Dataset Importer", `
      <p class="small muted">Protects source integrity automatically: duplicate titles are skipped and every imported study must include its original reuse licence.</p>
      <form id="bulk-ev-form" class="form-grid">
        <label class="full">Structured Research Records<textarea name="records" style="min-height:180px;font-family:monospace;font-size:12px">${esc(sample)}</textarea></label>
        <div class="full actions"><button class="btn primary" type="submit">Validate &amp; Import</button></div>
      </form>
    `);
    $("#bulk-ev-form").onsubmit = async (e) => {
      e.preventDefault();
      try {
        const recs = JSON.parse(new FormData(e.target).get("records"));
        const res = await api("/api/evidence/import-json", { method: "POST", body: JSON.stringify({ records: recs, require_licence: true }) });
        closeModal();
        toast(`Imported ${res.imported_count}, skipped ${res.skipped_count}, errors ${res.error_count}`);
        refreshBadges(); renderEvidence();
      } catch (err) { toast(err.message, "error"); }
    };
  }

  async function inspectEvidence(id, canWrite) {
    const r = await api(`/api/evidence/${id}`);
    openModal(`Evidence #${r.id}: ${r.title}`, `
      <div class="grid-2">
        <div>
          <p><b>Source Org:</b> ${esc(r.source_org)} (${esc(r.publication_date)})</p>
          <p><b>Authors:</b> ${esc(r.authors || "—")}</p>
          <p><b>Class:</b> ${statusPill(r.evidence_class)} · <b>Confidence:</b> ${r.extraction_confidence}</p>
          <p><b>Licence:</b> ${esc(r.licence || "—")}</p>
          <p><b>DOI/URL:</b> ${r.doi_or_url ? `<a target="_blank" href="${esc(r.doi_or_url)}">${esc(r.doi_or_url)}</a>` : "—"}</p>
        </div>
        <div>
          <p><b>Findings:</b> ${esc(r.findings_summary || "—")}</p>
          <p><b>Limitations:</b> ${esc(r.limitations || "—")}</p>
          <p><b>Counter-Evidence:</b> ${esc(r.counter_evidence || "None recorded")}</p>
        </div>
      </div>
      <hr style="border:0;border-top:1px solid var(--line);margin:14px 0" />
      <h3>Extracted Claims (${r.claims.length})</h3>
      ${r.claims.map((c) => `<div class="card-item"><b>${esc(c.claim_text)}</b><div class="small muted">${esc(c.metric_name)}: ${c.metric_value ?? ""} ${esc(c.metric_unit)} · Direction: ${esc(c.direction)}</div></div>`).join("") || `<p class="small muted">No atomic claims extracted yet.</p>`}
      ${canWrite ? `<form id="add-claim-form" class="form-grid" style="margin-top:10px">
        <label class="full">Add Extracted Claim<input name="claim_text" required placeholder="e.g., Hermetic bags reduced storage losses by 60–80%" /></label>
        <label>Metric Name<input name="metric_name" placeholder="storage_loss_reduction" /></label>
        <label>Metric Value<input name="metric_value" type="number" step="any" /></label>
        <label>Unit<input name="metric_unit" placeholder="%" /></label>
        <label>Direction<select name="direction"><option value="reduction">reduction</option><option value="increase">increase</option><option value="mixed">mixed</option><option value="neutral">neutral</option></select></label>
        <div class="full actions"><button class="btn sm primary" type="submit">Save Claim</button></div>
      </form>` : ""}
      <hr style="border:0;border-top:1px solid var(--line);margin:14px 0" />
      <h3>Uploaded Files &amp; Integrity Checks (${r.attachments.length})</h3>
      ${r.attachments.map((a) => `<div class="card-item">
        <b>${esc(a.filename)}</b> (${fmtNum(a.size_bytes / 1024, 1)} KB) · ${statusPill(a.integrity_status)}
        <div class="mono small">Fingerprint: ${shortHash(a.sha256_digest)}${copyBtn(a.sha256_digest)}</div>
        <div class="actions" style="justify-content:flex-start;margin-top:6px">
          <button class="btn sm" type="button" data-auth-dl="/api/attachments/${a.id}/download" data-dl-name="${esc(a.filename)}">⬇ Download</button>
          <button class="btn sm" data-verify-att="${a.id}">Check File Integrity</button>
        </div>
      </div>`).join("") || `<p class="small muted">No files uploaded yet.</p>`}
      ${canWrite ? `<form id="upload-att-form" style="display:flex;gap:8px;align-items:center;margin-top:8px">
        <input type="file" name="file" required />
        <button class="btn sm primary" type="submit">Upload &amp; Seal File</button>
      </form>` : ""}
    `);
    if ($("#add-claim-form")) {
      $("#add-claim-form").onsubmit = async (e) => {
        e.preventDefault();
        const fd = Object.fromEntries(new FormData(e.target).entries());
        fd.metric_value = fd.metric_value === "" ? null : Number(fd.metric_value);
        await api(`/api/evidence/${id}/claims`, { method: "POST", body: JSON.stringify(fd) });
        toast("Claim saved"); inspectEvidence(id, canWrite);
      };
    }
    if ($("#upload-att-form")) {
      $("#upload-att-form").onsubmit = async (e) => {
        e.preventDefault();
        await api(`/api/evidence/${id}/attachments`, { method: "POST", body: new FormData(e.target) });
        toast("File uploaded & integrity seal created"); inspectEvidence(id, canWrite);
      };
    }
    document.querySelectorAll("[data-verify-att]").forEach((b) => {
      b.onclick = async () => {
        const res = await api(`/api/attachments/${b.dataset.verifyAtt}/verify`);
        toast(res.valid ? `File Integrity Confirmed (${shortHash(res.actual_sha256)})` : `INTEGRITY ALERT: ${humanLabel(res.integrity_status)}`, res.valid ? "success" : "error");
      };
    });
  }

  function openEvidenceForm() {
    openModal("Add Evidence Source", `<form id="new-ev-form" class="form-grid">
      <label class="full">Title *<input name="title" required /></label>
      <label>Source Organisation<input name="source_org" placeholder="FAO, IFPRI, Ceres2030…" /></label>
      <label>Authors<input name="authors" /></label>
      <label>Publication Date<input name="publication_date" type="date" /></label>
      <label>DOI or URL<input name="doi_or_url" placeholder="https://…" /></label>
      <label>Country / Region<input name="country" placeholder="Kenya, Global…" /></label>
      <label>Commodity<input name="commodity" placeholder="Maize, Potatoes…" /></label>
      <label>Value-Chain Stage<input name="stage" placeholder="storage, transport, harvest…" /></label>
      <label>Source Type<select name="evidence_class">
        ${["literature_derived","direct_measurement","survey_reported","modelled","expert_assessed","independently_verified","synthetic"].map((c) => `<option value="${c}">${esc(humanLabel(c))}</option>`).join("")}
      </select></label>
      <label>Study Design<input name="study_design" placeholder="RCT, Baseline survey, Systematic review…" /></label>
      <label>Reuse Licence<input name="licence" placeholder="CC BY 4.0" /></label>
      <label class="full">Findings Summary<textarea name="findings_summary"></textarea></label>
      <label class="full">Methodological Limitations<textarea name="limitations"></textarea></label>
      <label class="full">Counter-Evidence / Conflicting Findings<textarea name="counter_evidence"></textarea></label>
      <div class="full actions"><button class="btn primary" type="submit">Save Evidence</button></div>
    </form>`);
    $("#new-ev-form").onsubmit = async (e) => {
      e.preventDefault();
      await api("/api/evidence", { method: "POST", body: JSON.stringify(Object.fromEntries(new FormData(e.target).entries())) });
      closeModal(); toast("Evidence source recorded"); refreshBadges(); renderEvidence();
    };
  }

  // ── VIEW 3: LOSS DIAGNOSIS ──────────────────────────────────────────────────
  async function renderLosses() {
    const [rows, hs, projs, lots] = await Promise.all([
      api("/api/loss-assessments"),
      api("/api/loss-assessments/hotspots"),
      api("/api/projects"),
      api("/api/lots"),
    ]);
    const canWrite = isWriteAllowed(["admin", "analyst", "project_manager", "field_officer"]);

    $("#app-root").innerHTML = `
      <div class="page-head">
        <div><h1>Crop Loss Tracker &amp; Hotspots</h1><p>Keep physical weight lost, quality grade drops, and financial value lost strictly separate across all 13 harvest-to-market stages.</p></div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          ${canWrite ? `<button class="btn" id="btn-import-csv">⬆ Import Spreadsheet (CSV)</button>` : ""}
          <button class="btn" type="button" data-auth-dl="/api/exports/loss-assessments.csv" data-dl-name="agriverity-loss-assessments.csv">⬇ Export CSV</button>
          ${canWrite ? `<button class="btn primary" id="btn-new-loss">＋ Record Crop Loss</button>` : ""}
        </div>
      </div>

      <div class="grid-2">
        <div class="panel">
          <h2>Loss Hotspots by Stage (${hs.total_assessments} Records)</h2>
          ${AVCharts.svgStageLossChart(hs.stage_hotspots)}
        </div>
        <div class="panel">
          <h2>Top Documented Causes &amp; Source Types</h2>
          ${hs.top_causes.map((c) => `<div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid var(--line)"><span>${esc(c.cause)}</span><b>${c.count}</b></div>`).join("") || `<div class="empty">No causes recorded yet.</div>`}
          <h3 style="margin-top:14px">Data Source Breakdown</h3>
          <div style="display:flex;gap:6px;flex-wrap:wrap">${Object.entries(hs.provenance_breakdown || {}).map(([k, v]) => `<span class="pill blue">${esc(humanLabel(k))}: ${v}</span>`).join("")}</div>
          <p class="small muted" style="margin-top:10px">${esc(hs.methodological_note)}</p>
        </div>
      </div>

      <div class="panel">
        <div class="panel-head"><h2>Recorded Crop Loss Assessments</h2></div>
        <div class="table-wrap"><table>
          <thead><tr><th>ID</th><th>Crop &amp; Location</th><th>Stage</th><th>Weight Lost</th><th>Quality Drop</th><th>Value Lost</th><th>Cause &amp; Source</th></tr></thead>
          <tbody>
            ${rows.map((r) => `<tr>
              <td>#${r.id}</td>
              <td><b>${esc(r.commodity)}</b> ${esc(r.variety)}<div class="small muted">${esc(r.country)} ${esc(r.region)}</div></td>
              <td><span class="pill gray">${esc(humanLabel(r.stage))}</span></td>
              <td><b>${r.physical_loss_pct}%</b><div class="small muted">${r.initial_quantity} → ${r.remaining_quantity} ${esc(r.unit)}</div></td>
              <td>${esc(r.quality_grade_before || "—")} → ${esc(r.quality_grade_after || "—")}<div class="small muted">${esc(r.quality_deterioration_notes || "")}</div></td>
              <td><b>${fmtNum(r.estimated_value_loss, 0)} ${esc(r.currency)}</b></td>
              <td>${esc(r.cause || "—")}<div>${statusPill(r.provenance_class)}</div></td>
            </tr>`).join("") || `<tr><td colspan="7" class="empty">No crop loss records yet.</td></tr>`}
          </tbody>
        </table></div>
      </div>
    `;
    if ($("#btn-import-csv")) {
      $("#btn-import-csv").onclick = () => {
        openModal("Import Crop Loss Spreadsheet (CSV)", `
          <p class="small muted">Required columns: <code>commodity,stage,initial_quantity,remaining_quantity</code>.</p>
          <form id="csv-imp-form" class="form-grid">
            <label class="full">Select CSV File *<input type="file" name="file" accept=".csv,text/csv" required /></label>
            <div class="full actions"><button class="btn primary" type="submit">Upload &amp; Import CSV</button></div>
          </form>
        `);
        $("#csv-imp-form").onsubmit = async (e) => {
          e.preventDefault();
          try {
            const res = await api("/api/imports/loss-assessments.csv", { method: "POST", body: new FormData(e.target) });
            closeModal(); toast(`Imported ${res.imported_count} rows (${res.error_count} errors)`); refreshBadges(); renderLosses();
          } catch (err) { toast(err.message, "error"); }
        };
      };
    }
    if ($("#btn-new-loss")) {
      $("#btn-new-loss").onclick = () => {
        openModal("Record Multi-Dimensional Crop Loss", `<form id="loss-form" class="form-grid">
          <label>Linked Programme (Optional)<select name="project_id"><option value="">Standalone Assessment</option>${projs.map((p) => `<option value="${p.id}">#${p.id} — ${esc(p.name)}</option>`).join("")}</select></label>
          <label>Linked Harvest Batch (Optional)<select name="lot_id"><option value="">No Specific Batch</option>${lots.map((l) => `<option value="${l.id}">${esc(l.code)} — ${esc(l.commodity)}</option>`).join("")}</select></label>
          <label>Crop / Commodity *<input name="commodity" required placeholder="Maize, Irish Potatoes, Tomatoes…" /></label>
          <label>Variety<input name="variety" placeholder="Shangi, H614D…" /></label>
          <label>Value-Chain Stage *<select name="stage">
            ${["production","harvest","field_handling","aggregation","drying","sorting_grading","packaging","storage","loading_unloading","transport","wholesale","processing","retail_distribution"].map((s) => `<option value="${s}">${esc(humanLabel(s))}</option>`).join("")}
          </select></label>
          <label>Country<input name="country" placeholder="Kenya" /></label>
          <label>Region<input name="region" placeholder="Nakuru" /></label>
          <label>Unit<input name="unit" value="kg" /></label>
          <label>Starting Weight / Quantity *<input name="initial_quantity" type="number" step="any" required /></label>
          <label>Remaining Good Quantity *<input name="remaining_quantity" type="number" step="any" required /></label>
          <label>Quality Grade Before<input name="quality_grade_before" placeholder="Grade A" /></label>
          <label>Quality Grade After<input name="quality_grade_after" placeholder="Grade B / C" /></label>
          <label>Estimated Value Lost<input name="estimated_value_loss" type="number" step="any" value="0" /></label>
          <label>Currency<input name="currency" value="USD" /></label>
          <label>Primary Cause<input name="cause" placeholder="Weevils, skin abrasion, heat…" /></label>
          <label>Measurement Source<select name="provenance_class">
            ${["direct_measurement","survey_reported","modelled","synthetic"].map((c) => `<option value="${c}">${esc(humanLabel(c))}</option>`).join("")}
          </select></label>
          <label>Margin of Error (%)<input name="uncertainty_pct" type="number" step="any" /></label>
          <label>Where Lost Produce Went<input name="destination_of_loss" placeholder="Animal feed, compost, discounted sale…" /></label>
          <label class="full">Quality &amp; Food Safety Notes<textarea name="quality_deterioration_notes"></textarea></label>
          <div class="full actions"><button class="btn primary" type="submit">Save Loss Record</button></div>
        </form>`);
        $("#loss-form").onsubmit = async (e) => {
          e.preventDefault();
          const data = Object.fromEntries(new FormData(e.target).entries());
          data.project_id = data.project_id === "" ? null : Number(data.project_id);
          data.lot_id = data.lot_id === "" ? null : Number(data.lot_id);
          ["initial_quantity","remaining_quantity","estimated_value_loss"].forEach((k) => (data[k] = Number(data[k])));
          data.uncertainty_pct = data.uncertainty_pct === "" ? null : Number(data.uncertainty_pct);
          if (!navigator.onLine || STATE.offlineSimulated) {
            STATE.offlineQueue.push({ client_uuid: `loss-${Date.now()}-${Math.random().toString(36).slice(2,7)}`, entity_type: "loss_assessment", client_timestamp: new Date().toISOString(), payload: data });
            saveQueue(); closeModal(); toast("Saved to local offline queue — ready to sync once online"); return;
          }
          await api("/api/loss-assessments", { method: "POST", body: JSON.stringify(data) });
          closeModal(); toast("Crop loss assessment recorded"); refreshBadges(); renderLosses();
        };
      };
    }
  }

  // ── VIEW 4: INTERVENTIONS & RECOMMENDER ─────────────────────────────────────
  async function renderInterventions() {
    const items = await api("/api/interventions");
    const canWrite = isWriteAllowed(["admin", "analyst", "project_manager"]);

    $("#app-root").innerHTML = `
      <div class="page-head">
        <div><h1>Intervention Intelligence &amp; Decision Support</h1><p>Compare evidence strength, prerequisites, counter-evidence, and 3-scenario economic return ranges.</p></div>
        ${canWrite ? `<button class="btn primary" id="btn-new-iv">＋ Add Intervention</button>` : ""}
      </div>

      <div class="panel">
        <h2>Context-Aware Intervention Recommender</h2>
        <form id="rec-form" class="form-grid cols-3">
          <label>Commodity *<input name="commodity" value="Maize" required /></label>
          <label>Target Stage<input name="stage" value="storage" placeholder="storage, transport, drying…" /></label>
          <label>Budget Limit (USD)<input name="budget_limit" type="number" step="any" placeholder="Optional" /></label>
          <label>Baseline Volume (kg)<input name="baseline_volume_kg" type="number" value="25000" required /></label>
          <label>Baseline Loss (%)<input name="baseline_loss_pct" type="number" step="any" value="18" required /></label>
          <label>Realised Price ($/kg)<input name="price_per_kg" type="number" step="any" value="0.42" required /></label>
          <div class="full actions"><button class="btn primary" type="submit">Run Evidence-Backed Comparison</button></div>
        </form>
        <div id="rec-out" style="margin-top:14px"></div>
      </div>

      <div class="panel">
        <h2>Intervention Catalogue (${items.length})</h2>
        <div class="table-wrap"><table>
          <thead><tr><th>Name &amp; Category</th><th>Commodities / Stages</th><th>CapEx / OpEx</th><th>Expected Reduction</th><th>Evidence Strength</th><th>Prerequisites &amp; Risks</th></tr></thead>
          <tbody>
            ${items.map((x) => `<tr>
              <td><b>${esc(x.name)}</b><div class="small muted">${esc(x.category)}</div></td>
              <td class="small">${esc((x.suitable_commodities || []).join(", "))}<div class="muted">${esc((x.suitable_stages || []).join(", "))}</div></td>
              <td>${fmtNum(x.estimated_cost, 0)} / ${fmtNum(x.annual_opex, 0)} ${esc(x.currency)}</td>
              <td>${x.expected_loss_reduction_min_pct != null ? `${x.expected_loss_reduction_min_pct}%–${x.expected_loss_reduction_max_pct}%` : "Unquantified"}</td>
              <td>${statusPill(x.evidence_strength)}</td>
              <td class="small"><div><b>Prereq:</b> ${esc(x.prerequisites || "—")}</div><div style="color:var(--amber)"><b>Risks:</b> ${esc(x.counter_evidence || x.risks || "—")}</div></td>
            </tr>`).join("") || `<tr><td colspan="6" class="empty">No interventions yet.</td></tr>`}
          </tbody>
        </table></div>
      </div>
    `;
    $("#rec-form").onsubmit = async (e) => {
      e.preventDefault();
      const d = Object.fromEntries(new FormData(e.target).entries());
      d.baseline_volume_kg = Number(d.baseline_volume_kg);
      d.baseline_loss_pct = Number(d.baseline_loss_pct);
      d.price_per_kg = Number(d.price_per_kg);
      d.budget_limit = d.budget_limit === "" ? null : Number(d.budget_limit);
      const res = await api("/api/interventions/recommend", { method: "POST", body: JSON.stringify(d) });
      if (res.status === "insufficient_evidence") {
        $("#rec-out").innerHTML = `<div class="notice">${esc(res.explanation)}</div>`;
        return;
      }
      $("#rec-out").innerHTML = `
        <div class="notice info">${esc(res.explanation)} Baseline annual loss: <b>${fmtNum(res.baseline_lost_kg, 0)} kg</b>.</div>
        ${res.recommendations.map((r) => `
          <div class="card-item">
            <div class="panel-head" style="margin-bottom:6px">
              <div><b>${esc(r.name)}</b> <span class="pill blue">Suitability: ${Math.round(r.suitability_score * 100)}/100</span> ${statusPill(r.evidence_strength)}</div>
              <span class="small muted">CapEx: $${fmtNum(r.estimated_capex, 0)} · OpEx: $${fmtNum(r.annual_opex, 0)}/yr</span>
            </div>
            <p class="small" style="margin:4px 0">${esc(r.mechanism)}</p>
            ${r.economic_scenarios.base ? `<div class="grid-3" style="margin:8px 0">
              ${["pessimistic","base","optimistic"].map((sc) => {
                const s = r.economic_scenarios[sc];
                return `<div style="background:var(--panel);border:1px solid var(--line);border-radius:9px;padding:10px">
                  <div class="small muted" style="text-transform:uppercase">${sc} (${s.relative_loss_reduction_pct}% red.)</div>
                  <div><b>$${fmtNum(s.year1_net_benefit, 0)}</b> Yr1 Net · ROI: <b>${s.year1_roi_pct ?? "—"}%</b></div>
                  <div class="small muted">${fmtNum(s.kg_saved, 0)} kg saved · $${fmtNum(s.revenue_recovered, 0)} rev</div>
                </div>`;
              }).join("")}
            </div>` : `<p class="small muted">${esc(r.economic_scenarios.note || "")}</p>`}
            ${r.warnings.length ? `<div class="small" style="color:var(--amber)">${r.warnings.map((w) => `⚠ ${esc(w)}`).join("<br/>")}</div>` : ""}
            <div class="small muted" style="margin-top:6px"><b>Linked Sources:</b> ${r.supporting_sources.map((s) => `#${s.id} ${esc(s.title)}`).join(" · ") || "None"}</div>
          </div>`).join("")}
      `;
    };
    $("#rec-form").dispatchEvent(new Event("submit", { cancelable: true, bubbles: true }));
    if ($("#btn-new-iv")) {
      $("#btn-new-iv").onclick = () => {
        openModal("Add Intervention", `<form id="iv-form" class="form-grid">
          <label>Name *<input name="name" required /></label>
          <label>Category *<input name="category" required placeholder="Storage, Packaging, Cold Chain…" /></label>
          <label>Suitable Commodities (comma-sep)<input name="suitable_commodities" placeholder="Maize, Beans, Sorghum" /></label>
          <label>Suitable Stages (comma-sep)<input name="suitable_stages" placeholder="storage, drying" /></label>
          <label>Estimated CapEx<input name="estimated_cost" type="number" step="any" value="0" /></label>
          <label>Annual OpEx<input name="annual_opex" type="number" step="any" value="0" /></label>
          <label>Expected Reduction Min (%)<input name="expected_loss_reduction_min_pct" type="number" step="any" /></label>
          <label>Expected Reduction Max (%)<input name="expected_loss_reduction_max_pct" type="number" step="any" /></label>
          <label>Evidence Strength<select name="evidence_strength">${["strong","moderate","limited","conflicting","requires_contextual_review","unassessed"].map((s) => `<option value="${s}">${esc(humanLabel(s))}</option>`).join("")}</select></label>
          <label>Currency<input name="currency" value="USD" /></label>
          <label class="full">Mechanism<textarea name="mechanism"></textarea></label>
          <label class="full">Prerequisites<textarea name="prerequisites"></textarea></label>
          <label class="full">Risks &amp; Counter-Evidence<textarea name="counter_evidence"></textarea></label>
          <div class="full actions"><button class="btn primary" type="submit">Save Intervention</button></div>
        </form>`);
        $("#iv-form").onsubmit = async (e) => {
          e.preventDefault();
          const d = Object.fromEntries(new FormData(e.target).entries());
          d.suitable_commodities = d.suitable_commodities.split(",").map((x) => x.trim()).filter(Boolean);
          d.suitable_stages = d.suitable_stages.split(",").map((x) => x.trim()).filter(Boolean);
          d.estimated_cost = Number(d.estimated_cost || 0);
          d.annual_opex = Number(d.annual_opex || 0);
          d.expected_loss_reduction_min_pct = d.expected_loss_reduction_min_pct === "" ? null : Number(d.expected_loss_reduction_min_pct);
          d.expected_loss_reduction_max_pct = d.expected_loss_reduction_max_pct === "" ? null : Number(d.expected_loss_reduction_max_pct);
          await api("/api/interventions", { method: "POST", body: JSON.stringify(d) });
          closeModal(); toast("Intervention added"); refreshBadges(); renderInterventions();
        };
      };
    }
  }

  // ── VIEW 5: PROJECTS & MILESTONES ───────────────────────────────────────────
  async function renderProjects() {
    const [projs, agreements, verCases] = await Promise.all([
      api("/api/projects"),
      api("/api/funding-agreements"),
      api("/api/verifications"),
    ]);
    const canManage = isWriteAllowed(["admin", "project_manager"]);
    const canApprove = isWriteAllowed(["admin", "project_manager", "funder", "reviewer"]);
    const canRelease = isWriteAllowed(["admin", "funder"]);
    const isAdmin = STATE.user.role === "admin";

    $("#app-root").innerHTML = `
      ${STATE.user.role === "project_manager" ? roleBannerHtml(`<button class="btn-on-dark-solid" id="banner-new-proj">＋ Create Programme</button>`) : ""}
      <div class="page-head">
        <div><h1>Post-Harvest Programmes &amp; Milestones</h1><p>Version-locked targets, multi-party milestone sign-offs, outcome-verified payouts, site issue logs &amp; printable Executive Impact Reports.</p></div>
        ${canManage ? `<button class="btn primary" id="btn-new-proj">＋ Create Programme</button>` : ""}
      </div>
      ${projs.map((p) => {
        const agr = agreements.find((a) => a.project_id === p.id);
        const issues = p.operational_issues || [];
        return `<div class="panel">
          <div class="panel-head">
            <div>
              <h2>#${p.id} ${esc(p.name)} ${statusPill(p.status)}</h2>
              <div class="small muted">${esc(p.commodity)} · ${esc(p.country)} ${esc(p.region)} · Lead: ${esc(p.lead_organisation)} · Plan <b>v${p.policy_version}</b> (Seal: <span class="mono">${shortHash(p.policy_hash)}</span>)</div>
            </div>
            <div style="display:flex;gap:6px;flex-wrap:wrap">
              ${canManage ? `<button class="btn sm" data-edit-pol="${p.id}">✎ Update Plan/Status</button><button class="btn sm" data-add-ms="${p.id}">＋ Milestone</button><button class="btn sm" data-add-issue="${p.id}">⚠ Log Issue</button>` : ""}
              <button class="btn sm" type="button" data-auth-dl="/api/projects/${p.id}/impact-report?format=markdown" data-dl-name="agriverity-project-${p.id}-impact-report.md">⬇ Download Brief</button>
              <button class="btn sm blue" data-impact-report="${p.id}">📄 Impact Report</button>
            </div>
          </div>
          <p style="margin:0 0 12px">${esc(p.objective)}</p>
          <div class="grid-3" style="margin-bottom:14px">
            <div class="card-item" style="margin:0"><small class="muted">Budget</small><div><b>${fmtNum(p.budget, 0)} ${esc(p.currency)}</b></div></div>
            <div class="card-item" style="margin:0"><small class="muted">Starting → Target Loss</small><div><b>${p.baseline_loss_pct ?? "—"}% → ${p.target_loss_pct ?? "—"}%</b></div></div>
            <div class="card-item" style="margin:0"><small class="muted">Linked Escrow Pool</small><div>${agr ? `#${agr.id} · Funded ${fmtNum(agr.funded_amount, 0)} / ${fmtNum(agr.total_budget, 0)} ${esc(agr.asset_code)}` : "No escrow pool linked yet"}</div></div>
          </div>
          <h3>Payout Milestones (${p.milestones.length})</h3>
          <div class="table-wrap"><table>
            <thead><tr><th>#</th><th>Milestone</th><th>Amount</th><th>Payout Rule</th><th>Sign-Offs</th><th>Status</th><th>Actions</th></tr></thead>
            <tbody>
              ${p.milestones.map((m) => `<tr>
                <td>${m.sequence_no}</td>
                <td><b>${esc(m.title)}</b><div class="small muted">Recipient: ${esc(m.recipient_name || "—")} ${m.verification_case_id ? `· Independent Review #${m.verification_case_id}` : ""}</div></td>
                <td>${fmtNum(m.amount, 0)} ${esc(m.currency)}${m.released_amount > 0 ? `<div class="small" style="color:var(--green)">Paid Out: ${fmtNum(m.released_amount, 0)}</div>` : ""}</td>
                <td>${m.is_rbf ? `<span class="pill blue">Outcome-Verified</span>` : `<span class="pill gray">Deliverable</span>`}</td>
                <td><b>${(m.approvals || []).length} / ${m.approval_threshold}</b><div class="small muted">${(m.approvals || []).map((a) => esc(a.approver)).join(", ")}</div></td>
                <td>${statusPill(m.status)}</td>
                <td style="white-space:nowrap">
                  ${m.status === "released" ? `<span class="small muted">Paid Out ✓</span>` : m.status === "disputed" ? `
                    ${isAdmin ? `<button class="btn sm blue" data-ms-unfreeze="${m.id}" data-ms-title="${esc(m.title)}">Resolve Freeze</button>` : `<span class="small muted">Frozen — Admin review</span>`}
                  ` : `
                    ${canApprove ? `<button class="btn sm" data-ms-approve="${m.id}" data-ms-title="${esc(m.title)}">✓ Approve</button>` : ""}
                    ${canRelease && agr ? `<button class="btn sm primary" data-ms-release="${m.id}" data-agr-id="${agr.id}">Release Payout</button>` : ""}
                    ${canApprove ? `<button class="btn sm danger" data-ms-dispute="${m.id}" data-ms-title="${esc(m.title)}">Freeze</button>` : ""}
                    ${!canApprove && !canRelease ? `<span class="small muted">View only</span>` : ""}
                  `}
                </td>
              </tr>`).join("") || `<tr><td colspan="7" class="empty">No milestones added yet.</td></tr>`}
            </tbody>
          </table></div>
          ${issues.length ? `<h3 style="margin-top:12px">Field &amp; Site Issues (${issues.length})</h3>
            ${issues.map((iss) => `<div class="card-item" style="display:flex;justify-content:space-between;align-items:center;gap:10px">
              <div>${statusPill(iss.status)} <b>[${esc(humanLabel(iss.severity))}]</b> ${esc(iss.summary)}${iss.mitigation ? `<div class="small muted">Mitigation: ${esc(iss.mitigation)}</div>` : ""}${iss.resolution ? `<div class="small" style="color:var(--green)">Resolution: ${esc(iss.resolution)}</div>` : ""}</div>
              ${canManage && iss.status === "open" ? `<button class="btn sm" data-res-issue="${p.id}:${iss.id}">Resolve</button>` : ""}
            </div>`).join("")}` : ""}
        </div>`;
      }).join("") || `<div class="panel empty">No programmes yet.</div>`}
    `;

    const openProjModal = () => {
      openModal("Create Agricultural Intervention Project", `<form id="proj-form" class="form-grid">
        <label class="full">Project Name *<input name="name" required /></label>
        <label class="full">Objective *<textarea name="objective" required></textarea></label>
        <label>Commodity<input name="commodity" placeholder="Maize, Potatoes…" /></label>
        <label>Country<input name="country" placeholder="Kenya" /></label>
        <label>Region<input name="region" placeholder="Nakuru" /></label>
        <label>Lead Organisation<input name="lead_organisation" value="${esc(STATE.user.organisation_name)}" /></label>
        <label>Funder Organisation<input name="funder_organisation" /></label>
        <label>Verifier Organisation<input name="verifier_organisation" /></label>
        <label>Budget<input name="budget" type="number" step="any" value="15000" /></label>
        <label>Currency<input name="currency" value="USDC" /></label>
        <label>Baseline Loss (%)<input name="baseline_loss_pct" type="number" step="any" value="18" /></label>
        <label>Target Loss (%)<input name="target_loss_pct" type="number" step="any" value="8" /></label>
        <div class="full actions"><button class="btn primary" type="submit">Create Project</button></div>
      </form>`);
      $("#proj-form").onsubmit = async (e) => {
        e.preventDefault();
        const d = Object.fromEntries(new FormData(e.target).entries());
        d.budget = Number(d.budget || 0);
        d.baseline_loss_pct = d.baseline_loss_pct === "" ? null : Number(d.baseline_loss_pct);
        d.target_loss_pct = d.target_loss_pct === "" ? null : Number(d.target_loss_pct);
        await api("/api/projects", { method: "POST", body: JSON.stringify(d) });
        closeModal(); toast("Project created & policy hashed"); refreshBadges(); renderProjects();
      };
    };
    if ($("#btn-new-proj")) $("#btn-new-proj").onclick = openProjModal;
    if ($("#banner-new-proj")) $("#banner-new-proj").onclick = openProjModal;

    document.querySelectorAll("[data-edit-pol]").forEach((b) => {
      b.onclick = () => {
        const p = projs.find((x) => x.id === Number(b.dataset.editPol));
        openModal(`Governance Update — Project #${p.id}`, `
          <form id="pol-form" class="form-grid" style="margin-bottom:14px">
            <h3 class="full">Bump Versioned Policy (Currently v${p.policy_version})</h3>
            <label>Revised Budget<input name="budget" type="number" step="any" value="${p.budget}" /></label>
            <label>Revised Target Loss (%)<input name="target_loss_pct" type="number" step="any" value="${p.target_loss_pct ?? ""}" /></label>
            <label class="full">Policy Revision Notes<input name="notes" required placeholder="Approved mid-season update" /></label>
            <div class="full actions"><button class="btn primary" type="submit">Bump Policy Version &amp; Re-Hash</button></div>
          </form>
          <hr style="border:0;border-top:1px solid var(--line);margin:12px 0" />
          <form id="st-form" class="form-grid">
            <h3 class="full">Transition Project Status</h3>
            <label>New Status<select name="status">${["planning","active","paused","completed","cancelled"].map((s) => `<option value="${s}" ${p.status === s ? "selected" : ""}>${s}</option>`).join("")}</select></label>
            <label>Transition Note<input name="notes" placeholder="Reason for status change" /></label>
            <div class="full actions"><button class="btn blue" type="submit">Update Status</button></div>
          </form>
        `);
        $("#pol-form").onsubmit = async (e) => {
          e.preventDefault();
          const d = Object.fromEntries(new FormData(e.target).entries());
          d.budget = d.budget === "" ? null : Number(d.budget);
          d.target_loss_pct = d.target_loss_pct === "" ? null : Number(d.target_loss_pct);
          await api(`/api/projects/${p.id}/policy`, { method: "PATCH", body: JSON.stringify(d) });
          closeModal(); toast("Policy version bumped & re-hashed"); renderProjects();
        };
        $("#st-form").onsubmit = async (e) => {
          e.preventDefault();
          try {
            await api(`/api/projects/${p.id}/status`, { method: "PATCH", body: JSON.stringify(Object.fromEntries(new FormData(e.target).entries())) });
            closeModal(); toast("Project status updated"); renderProjects();
          } catch (err) { toast(err.message, "error"); }
        };
      };
    });

    document.querySelectorAll("[data-add-ms]").forEach((b) => {
      b.onclick = () => {
        const pid = Number(b.dataset.addMs);
        const projAgrs = agreements.filter((a) => a.project_id === pid);
        const projVers = verCases.filter((v) => !v.project_id || v.project_id === pid);
        openModal(`Add Payout Milestone to Programme #${pid}`, `<form id="ms-form" class="form-grid">
          <label class="full">Milestone Title *<input name="title" required placeholder="Phase 2 Verified Storage Loss Reduction Payout" /></label>
          <label>Amount *<input name="amount" type="number" step="any" required value="5000" /></label>
          <label>Currency<input name="currency" value="USD" /></label>
          <label>Recipient Name<input name="recipient_name" placeholder="Nakuru Growers Cooperative" /></label>
          <label>Linked Escrow Pool<select name="agreement_id"><option value="">Attach later</option>${projAgrs.map((a) => `<option value="${a.id}">#${a.id} — ${esc(a.title)}</option>`).join("")}</select></label>
          <label>Sign-Offs Required<input name="approval_threshold" type="number" value="2" min="1" /></label>
          <label>Linked Independent Review<select name="verification_case_id"><option value="">None (Deliverable Milestone)</option>${projVers.map((v) => `<option value="${v.id}">Review #${v.id} (${esc(humanLabel(v.status))} · ${v.baseline_loss_bps/100}% → ${v.achieved_loss_bps/100}%)</option>`).join("")}</select></label>
          <label class="full"><input type="checkbox" name="is_rbf" style="width:auto;display:inline;margin-right:6px" /> Tie payout amount to verified harvest-loss reduction (Outcome-Based)</label>
          <div class="full actions"><button class="btn primary" type="submit">Add Milestone</button></div>
        </form>`);
        $("#ms-form").onsubmit = async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          const d = Object.fromEntries(fd.entries());
          d.amount = Number(d.amount);
          d.approval_threshold = Number(d.approval_threshold || 1);
          d.is_rbf = fd.get("is_rbf") === "on";
          d.agreement_id = d.agreement_id === "" ? null : Number(d.agreement_id);
          d.verification_case_id = d.verification_case_id === "" ? null : Number(d.verification_case_id);
          await api(`/api/projects/${pid}/milestones`, { method: "POST", body: JSON.stringify(d) });
          closeModal(); toast("Payout milestone added"); renderProjects();
        };
      };
    });

    document.querySelectorAll("[data-ms-approve]").forEach((b) => {
      b.onclick = () => {
        const mid = Number(b.dataset.msApprove);
        openModal(`Approve Milestone #${mid}: ${b.dataset.msTitle}`, `<form id="ms-app-form" class="form-grid">
          <label class="full">Approver Identity *<input name="approver" required value="${esc(STATE.user.id)}" /></label>
          <label class="full">Approval Rationale *<textarea name="rationale" required>Verified deliverable receipts, field inspection logs, and supporting evidence.</textarea></label>
          <div class="full actions"><button class="btn primary" type="submit">Record Multi-Party Approval</button></div>
        </form>`);
        $("#ms-app-form").onsubmit = async (e) => {
          e.preventDefault();
          try {
            await api(`/api/milestones/${mid}/approve`, { method: "POST", body: JSON.stringify(Object.fromEntries(new FormData(e.target).entries())) });
            closeModal(); toast("Milestone approval recorded"); renderProjects();
          } catch (err) { toast(err.message, "error"); }
        };
      };
    });

    document.querySelectorAll("[data-ms-release]").forEach((b) => {
      b.onclick = async () => {
        try {
          const res = await api(`/api/milestones/${b.dataset.msRelease}/release?agreement_id=${b.dataset.agrId}`, { method: "POST" });
          toast(`Released ${res.payout_amount} ${res.asset_code}! ${res.rbf_calculation ? res.rbf_calculation.reason : ""}`);
          renderProjects(); refreshBadges();
        } catch (err) { toast(err.message, "error"); }
      };
    });

    document.querySelectorAll("[data-ms-dispute]").forEach((b) => {
      b.onclick = () => {
        const mid = Number(b.dataset.msDispute);
        openModal(`Freeze / Dispute Milestone #${mid}`, `<form id="ms-disp-form" class="form-grid">
          <label class="full">Reason for Payout Freeze *<textarea name="reason" required placeholder="Explain discrepancy or missing evidence…"></textarea></label>
          <div class="full actions"><button class="btn danger" type="submit">Freeze Milestone Funds</button></div>
        </form>`);
        $("#ms-disp-form").onsubmit = async (e) => {
          e.preventDefault();
          try {
            await api(`/api/milestones/${mid}/dispute`, { method: "POST", body: JSON.stringify(Object.fromEntries(new FormData(e.target).entries())) });
            closeModal(); toast("Milestone frozen under dispute", "error"); renderProjects();
          } catch (err) { toast(err.message, "error"); }
        };
      };
    });

    document.querySelectorAll("[data-ms-unfreeze]").forEach((b) => {
      b.onclick = () => {
        const mid = Number(b.dataset.msUnfreeze);
        openModal(`Resolve Frozen Milestone #${mid}: ${b.dataset.msTitle}`, `<form id="ms-unfreeze-form" class="form-grid">
          <label class="full">Resolution Action<select name="clear_dispute">
            <option value="true">Clear Freeze &amp; Restore Milestone</option>
            <option value="false">Uphold Dispute &amp; Reject Milestone</option>
          </select></label>
          <label class="full">Governance Resolution Notes *<textarea name="resolution_notes" required placeholder="Explain review outcome and supporting evidence checked…"></textarea></label>
          <div class="full actions"><button class="btn primary" type="submit">Apply Resolution</button></div>
        </form>`);
        $("#ms-unfreeze-form").onsubmit = async (e) => {
          e.preventDefault();
          try {
            const d = Object.fromEntries(new FormData(e.target).entries());
            d.clear_dispute = d.clear_dispute === "true";
            await api(`/api/milestones/${mid}/resolve-dispute`, { method: "POST", body: JSON.stringify(d) });
            closeModal(); toast("Milestone dispute resolved"); renderProjects();
          } catch (err) { toast(err.message, "error"); }
        };
      };
    });

    document.querySelectorAll("[data-add-issue]").forEach((b) => {
      b.onclick = () => {
        const pid = Number(b.dataset.addIssue);
        openModal(`Log Operational Issue — Project #${pid}`, `<form id="iss-form" class="form-grid">
          <label>Severity<select name="severity"><option value="low">low</option><option value="medium" selected>medium</option><option value="high">high</option><option value="critical">critical</option></select></label>
          <label>Mitigation Plan<input name="mitigation" placeholder="Action owner & timeline" /></label>
          <label class="full">Issue Summary *<textarea name="summary" required></textarea></label>
          <div class="full actions"><button class="btn primary" type="submit">Log Issue</button></div>
        </form>`);
        $("#iss-form").onsubmit = async (e) => {
          e.preventDefault();
          await api(`/api/projects/${pid}/issues`, { method: "POST", body: JSON.stringify(Object.fromEntries(new FormData(e.target).entries())) });
          closeModal(); toast("Operational issue logged"); renderProjects();
        };
      };
    });

    document.querySelectorAll("[data-res-issue]").forEach((b) => {
      b.onclick = () => {
        const [pid, iid] = b.dataset.resIssue.split(":");
        openModal(`Resolve Operational Issue #${iid}`, `<form id="res-iss-form" class="form-grid">
          <label class="full">Resolution Notes *<textarea name="resolution" required minlength="3" placeholder="Describe how the issue was resolved…"></textarea></label>
          <div class="full actions"><button class="btn primary" type="submit">Mark Resolved</button></div>
        </form>`);
        $("#res-iss-form").onsubmit = async (e) => {
          e.preventDefault();
          try {
            await api(`/api/projects/${pid}/issues/${iid}/resolve`, { method: "POST", body: JSON.stringify(Object.fromEntries(new FormData(e.target).entries())) });
            closeModal(); toast("Operational issue resolved"); renderProjects();
          } catch (err) { toast(err.message, "error"); }
        };
      };
    });

    document.querySelectorAll("[data-impact-report]").forEach((b) => {
      b.onclick = async () => {
        const pid = b.dataset.impactReport;
        const rep = await api(`/api/projects/${pid}/impact-report`);
        openModal(`Auditable Impact Report — ${rep.project.name}`, `
          <div class="actions" style="margin:0 0 12px">
            <button class="btn sm" type="button" data-auth-dl="/api/projects/${pid}/impact-report?format=markdown" data-dl-name="agriverity-project-${pid}-impact-report.md">⬇ Download Report Brief</button>
            <button class="btn sm primary" onclick="window.print()">🖨 Print / Save PDF</button>
          </div>
          <div class="notice ${rep.independently_verified ? "success" : ""}">
            Independent Audit: <b>${rep.independently_verified ? "VERIFIED ✓" : "PENDING"}</b> · Accounting Books Balanced: <b>${rep.trial_balance.balanced ? "YES ✓" : "NO"}</b>
          </div>
          <p><b>Objective:</b> ${esc(rep.project.objective)}</p>
          <p class="small"><b>Plan v${rep.project.policy_version} Seal:</b> <span class="mono">${shortHash(rep.project.policy_hash)}${copyBtn(rep.project.policy_hash)}</span></p>
          <h3>Measured Outcomes (${rep.evaluations.length})</h3>
          ${rep.evaluations.map((e) => `<div class="card-item"><b>${esc(e.indicator)}</b> (${esc(humanLabel(e.design))}): ${e.baseline_value}${esc(e.unit)} → <b>${e.followup_value}${esc(e.unit)}</b> · Net Financial Gain: <b>$${fmtNum(e.net_economic_benefit, 0)}</b> (ROI ${e.roi_pct ?? "—"}%)<div class="small muted">${esc(e.interpretation)}</div></div>`).join("") || `<p class="small muted">No outcomes measured yet.</p>`}
          <h3>Tamper-Evident Audit Seals (${rep.stellar_commitments.length})</h3>
          ${rep.stellar_commitments.map((c) => `<div class="card-item mono small">${esc(humanLabel(c.subject_type))} #${c.subject_id} · ${shortHash(c.digest)} · ${statusPill(c.chain_status)}</div>`).join("") || `<p class="small muted">No audit seals yet.</p>`}
          <p class="small muted" style="margin-top:12px"><b>Disclosure:</b> ${esc(rep.limitations_disclosure)}</p>
        `);
      };
    });
  }

  // ── VIEW 6: HARVEST BATCH TRACKING ──────────────────────────────────────────
  async function renderLots() {
    const [lots, projs] = await Promise.all([api("/api/lots"), api("/api/projects")]);
    const canWrite = isWriteAllowed(["admin", "project_manager", "field_officer"]);

    $("#app-root").innerHTML = `
      <div class="page-head">
        <div><h1>Harvest Batch &amp; Bag Tracking</h1><p>Follow harvested crop batches from farm hub to warehouse to buyer, print scannable QR bag/crate passports, and exchange partner traceability files.</p></div>
        ${canWrite ? `<button class="btn primary" id="btn-new-lot">＋ Register Harvest Batch</button>` : ""}
      </div>
      ${lots.map((l) => `
        <div class="panel">
          <div class="panel-head">
            <div><h2>Batch ${esc(l.code)} — ${esc(l.commodity)} ${esc(l.variety)}</h2>
              <div class="small muted">Origin: ${esc(l.origin)} · Location: <b>${esc(l.current_location)}</b> · Weight: <b>${Number(l.current_quantity).toLocaleString()} / ${Number(l.quantity).toLocaleString()} ${esc(l.unit)}</b> · Grade: ${esc(l.quality_grade)}</div>
            </div>
            <div style="display:flex;gap:6px;flex-wrap:wrap">
              ${canWrite ? `<button class="btn sm primary" data-lot-ev="${l.id}">＋ Log Handover</button><button class="btn sm" data-lot-imp="${l.id}">⬆ Partner Import</button>` : ""}
              <button class="btn sm blue" data-lot-epcis="${l.id}">⬇ Export Trace File</button>
              <button class="btn sm" data-lot-qr="${l.id}">⊞ Print QR Tag</button>
            </div>
          </div>
          <div class="table-wrap"><table>
            <thead><tr><th>When</th><th>Event</th><th>Step</th><th>Location</th><th>Weight</th><th>Recorded By &amp; Notes</th></tr></thead>
            <tbody>
              ${(l.events || []).map((ev) => `<tr>
                <td class="small">${fmtDate(ev.occurred_at)}</td>
                <td>${statusPill(ev.event_type)}</td>
                <td class="small muted">${esc(humanLabel((ev.epcis_biz_step || "").split(":").pop()))}</td>
                <td>${esc(ev.location)}</td>
                <td>${ev.quantity ?? "—"} ${esc(ev.unit)}</td>
                <td class="small"><b>${esc(ev.actor)}</b>: ${esc(ev.notes)}</td>
              </tr>`).join("")}
            </tbody>
          </table></div>
        </div>`).join("") || `<div class="panel empty">No harvest batches registered yet.</div>`}
    `;

    if ($("#btn-new-lot")) {
      $("#btn-new-lot").onclick = () => {
        openModal("Register Harvest Batch", `<form id="lot-form" class="form-grid">
          <label class="full">Linked Programme (Optional)<select name="project_id"><option value="">Standalone Batch</option>${projs.map((p) => `<option value="${p.id}">#${p.id} — ${esc(p.name)}</option>`).join("")}</select></label>
          <label>Batch Code *<input name="code" required placeholder="LOT-KE-2026-009" /></label>
          <label>Crop / Commodity *<input name="commodity" required placeholder="Maize, Irish Potatoes…" /></label>
          <label>Variety<input name="variety" placeholder="H614D, Shangi…" /></label>
          <label>Starting Weight *<input name="quantity" type="number" step="any" required value="5000" /></label>
          <label>Unit<input name="unit" value="kg" /></label>
          <label>Origin Hub<input name="origin" placeholder="Molo Cooperative, Nakuru" /></label>
          <label>Owner / Custodian<input name="owner" value="${esc(STATE.user.organisation_name)}" /></label>
          <label>Quality Grade<input name="quality_grade" value="Grade A" /></label>
          <div class="full actions"><button class="btn primary" type="submit">Register Batch</button></div>
        </form>`);
        $("#lot-form").onsubmit = async (e) => {
          e.preventDefault();
          const d = Object.fromEntries(new FormData(e.target).entries());
          d.project_id = d.project_id === "" ? null : Number(d.project_id);
          d.quantity = Number(d.quantity);
          await api("/api/lots", { method: "POST", body: JSON.stringify(d) });
          closeModal(); toast("Harvest batch registered"); refreshBadges(); renderLots();
        };
      };
    }
    document.querySelectorAll("[data-lot-ev]").forEach((b) => {
      b.onclick = () => {
        const lid = Number(b.dataset.lotEv);
        openModal(`Log Supply-Chain Event — Batch #${lid}`, `<form id="lev-form" class="form-grid">
          <label>Event Type *<select name="event_type">
            ${["harvest_completed","lot_received","weight_recorded","quality_inspected","lot_divided","lot_combined","storage_started","storage_ended","shipment_dispatched","shipment_received","loss_recorded","intervention_applied","final_sale_recorded"].map((t) => `<option value="${t}">${esc(humanLabel(t))}</option>`).join("")}
          </select></label>
          <label>Location<input name="location" placeholder="Nakuru Grain Warehouse Bay 2" /></label>
          <label>Weight / Quantity (optional)<input name="quantity" type="number" step="any" /></label>
          <label>Unit<input name="unit" value="kg" /></label>
          <label class="full">Notes<textarea name="notes"></textarea></label>
          <div class="full actions"><button class="btn primary" type="submit">Record Event</button></div>
        </form>`);
        $("#lev-form").onsubmit = async (e) => {
          e.preventDefault();
          const d = Object.fromEntries(new FormData(e.target).entries());
          d.quantity = d.quantity === "" ? null : Number(d.quantity);
          await api(`/api/lots/${lid}/events`, { method: "POST", body: JSON.stringify(d) });
          closeModal(); toast("Supply-chain handover recorded"); renderLots();
        };
      };
    });
    document.querySelectorAll("[data-lot-imp]").forEach((b) => {
      b.onclick = () => {
        const lid = Number(b.dataset.lotImp);
        const sample = JSON.stringify({
          type: "EPCISDocument",
          schemaVersion: "2.0",
          epcisBody: { eventList: [{ type: "ObjectEvent", eventTime: new Date().toISOString(), bizStep: "urn:epcglobal:cbv:bizstep:receiving", readPoint: { id: "urn:agriverity:location:Nairobi_Packhouse_Bay_4" }, quantityList: [{ quantity: 4850, uom: "kg" }], "agriverity:eventType": "shipment_received", "agriverity:notes": "Received at partner wholesale packhouse" }] },
        }, null, 2);
        openModal(`Import Partner Traceability File — Batch #${lid}`, `<form id="epcis-imp-form" class="form-grid">
          <p class="full small muted" style="margin:0">Paste a standards-compliant partner supply-chain event package to append verified handovers directly to this batch.</p>
          <label class="full">Partner Event Package<textarea name="doc" style="min-height:180px;font-family:monospace;font-size:12px">${esc(sample)}</textarea></label>
          <div class="full actions"><button class="btn primary" type="submit">Import Handover Events</button></div>
        </form>`);
        $("#epcis-imp-form").onsubmit = async (e) => {
          e.preventDefault();
          try {
            const doc = JSON.parse(new FormData(e.target).get("doc"));
            const res = await api(`/api/lots/${lid}/epcis`, { method: "POST", body: JSON.stringify({ epcis_document: doc }) });
            closeModal(); toast(`Imported ${res.imported_events} partner handover event(s)`); renderLots();
          } catch (err) { toast(err.message, "error"); }
        };
      };
    });
    document.querySelectorAll("[data-lot-epcis]").forEach((b) => {
      b.onclick = async () => {
        const doc = await api(`/api/lots/${b.dataset.lotEpcis}/epcis`);
        openModal("Exportable Supply-Chain Traceability File", `
          <p class="small muted">Industry-standard traceability export ready to share with food buyers, export inspectors, or partner warehouses.</p>
          <pre class="code-box">${esc(JSON.stringify(doc, null, 2))}</pre>
        `);
      };
    });
    document.querySelectorAll("[data-lot-qr]").forEach((b) => {
      b.onclick = () => {
        const lot = lots.find((x) => x.id === Number(b.dataset.lotQr));
        openModal(`Printable Harvest Batch Passport — ${lot.code}`, `
          ${AVCharts.svgLotQrCard(lot)}
          <div class="actions"><button class="btn primary" onclick="window.print()">🖨 Print Bag / Crate Tag</button></div>
        `);
      };
    });
  }

  // ── VIEW 7: STORAGE SENSORS & LAB CHECKS ────────────────────────────────────
  async function renderObservations() {
    const [obs, devs, projs, lots] = await Promise.all([
      api("/api/observations"),
      api("/api/sensors"),
      api("/api/projects"),
      api("/api/lots"),
    ]);
    const canWrite = isWriteAllowed(["admin", "project_manager", "field_officer", "analyst"]);
    const canReview = isWriteAllowed(["admin", "reviewer", "project_manager", "analyst"]);

    $("#app-root").innerHTML = `
      <div class="page-head">
        <div><h1>Storage Sensors &amp; Lab Checks</h1><p>Monitor grain moisture, cold-room temperature, and laboratory safety tests with automatic unit conversion and instant out-of-range alerts.</p></div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          ${canWrite ? `<button class="btn" id="btn-st-push">📡 Log Sensor Reading</button>` : ""}
          <button class="btn" id="btn-st-feed">Export Sensor Feed</button>
          ${canWrite ? `<button class="btn" id="btn-new-dev">＋ Add Sensor / Meter</button><button class="btn primary" id="btn-new-obs">＋ Record Check</button>` : ""}
        </div>
      </div>

      <div class="panel">
        <h2>Registered Sensors &amp; Lab Instruments (${devs.length})</h2>
        <div class="table-wrap"><table>
          <thead><tr><th>Device ID</th><th>Instrument &amp; Type</th><th>Measures</th><th>Safe Range</th><th>Calibration Certificate</th><th>Location</th></tr></thead>
          <tbody>
            ${devs.map((d) => `<tr>
              <td class="mono">${esc(d.device_uid)}</td>
              <td><b>${esc(d.name)}</b> <span class="pill gray">${esc(humanLabel(d.device_type))}</span></td>
              <td>${esc(humanLabel(d.observed_property))} (${esc(d.unit)})</td>
              <td>${d.min_valid_value ?? "—"} to ${d.max_valid_value ?? "—"}</td>
              <td class="small">${esc(d.calibration_ref || "—")}</td>
              <td>${esc(d.location)}</td>
            </tr>`).join("") || `<tr><td colspan="6" class="empty">No instruments registered yet.</td></tr>`}
          </tbody>
        </table></div>
      </div>

      <div class="panel">
        <h2>Recorded Readings &amp; Alerts (${obs.length})</h2>
        <div class="table-wrap"><table>
          <thead><tr><th>Batch / Location</th><th>Property</th><th>Recorded Value</th><th>Standardised</th><th>Method &amp; Calibration</th><th>Status</th><th>Action</th></tr></thead>
          <tbody>
            ${obs.map((o) => `<tr>
              <td><b>${esc(o.subject)}</b><div class="small muted">${esc(o.location)} · ${fmtDate(o.observed_at)}</div></td>
              <td>${esc(humanLabel(o.property))}</td>
              <td><b>${o.value} ${esc(o.unit)}</b></td>
              <td>${o.normalized_value} ${esc(o.normalized_unit)}</td>
              <td class="small">${esc(humanLabel(o.method))} · ${esc(o.calibration_ref || "—")}</td>
              <td>${statusPill(o.quality_status)}${o.anomaly_reason ? `<div class="small" style="color:var(--red)">${esc(o.anomaly_reason)}</div>` : ""}</td>
              <td style="white-space:nowrap">${canReview && o.quality_status === "flagged_anomaly" ? `<button class="btn sm" data-rev-obs="${o.id}">Review Alert</button>` : `<span class="small muted">—</span>`}</td>
            </tr>`).join("") || `<tr><td colspan="7" class="empty">No readings recorded yet.</td></tr>`}
          </tbody>
        </table></div>
      </div>
    `;
    document.querySelectorAll("[data-rev-obs]").forEach((b) => {
      b.onclick = () => {
        const oid = Number(b.dataset.revObs);
        openModal(`Review Flagged Reading #${oid}`, `<form id="obs-rev-form" class="form-grid">
          <label class="full">Updated Status<select name="quality_status">
            <option value="valid">Mark Normal (Verified After Recalibration)</option>
            <option value="rejected">Reject Faulty Probe Reading</option>
            <option value="flagged_anomaly">Keep Flagged for Follow-Up</option>
          </select></label>
          <label class="full">Investigation Notes<textarea name="notes" placeholder="e.g., Probe cable loosened during bin check; re-tested at 12.5% moisture."></textarea></label>
          <div class="full actions"><button class="btn primary" type="submit">Save Review</button></div>
        </form>`);
        $("#obs-rev-form").onsubmit = async (e) => {
          e.preventDefault();
          try {
            await api(`/api/observations/${oid}/review`, { method: "PATCH", body: JSON.stringify(Object.fromEntries(new FormData(e.target).entries())) });
            closeModal(); toast("Sensor alert review saved"); renderObservations();
          } catch (err) { toast(err.message, "error"); }
        };
      };
    });
    if ($("#btn-st-push")) {
      $("#btn-st-push").onclick = () => {
        if (!devs.length) { toast("Register a sensor or meter first", "error"); return; }
        openModal("Log Connected Sensor Reading", `<form id="st-push-form" class="form-grid">
          <label>Sensor / Instrument<select name="device_uid">${devs.map((d) => `<option value="${esc(d.device_uid)}">${esc(d.device_uid)} — ${esc(d.name)} (${esc(humanLabel(d.observed_property))})</option>`).join("")}</select></label>
          <label>Measured Value *<input name="result" type="number" step="any" required value="12.6" /></label>
          <div class="full actions"><button class="btn primary" type="submit">Save Reading</button></div>
        </form>`);
        $("#st-push-form").onsubmit = async (e) => {
          e.preventDefault();
          const d = Object.fromEntries(new FormData(e.target).entries());
          d.result = Number(d.result);
          const res = await api("/api/sensorthings/v2.0/Observations", { method: "POST", body: JSON.stringify(d) });
          closeModal();
          toast(res.anomaly_reason ? `OUT-OF-RANGE ALERT: ${res.anomaly_reason}` : `Saved (${humanLabel(res.quality_status)}): ${res.normalized_value} ${res.normalized_unit}`, res.anomaly_reason ? "error" : "success");
          refreshBadges(); renderObservations();
        };
      };
    }
    $("#btn-st-feed").onclick = async () => {
      const feed = await api("/api/sensorthings/v2.0");
      openModal("Standardised Sensor Telemetry Feed", `
        <p class="small muted">Structured live telemetry export compatible with external agricultural sensor networks and research tools.</p>
        <pre class="code-box">${esc(JSON.stringify(feed, null, 2))}</pre>
      `);
    };
    if ($("#btn-new-dev")) {
      $("#btn-new-dev").onclick = () => {
        openModal("Register Sensor or Lab Instrument", `<form id="dev-form" class="form-grid">
          <label>Linked Programme (Optional)<select name="project_id"><option value="">General Facility</option>${projs.map((p) => `<option value="${p.id}">#${p.id} — ${esc(p.name)}</option>`).join("")}</select></label>
          <label>Linked Harvest Batch (Optional)<select name="lot_id"><option value="">Any Batch</option>${lots.map((l) => `<option value="${l.id}">${esc(l.code)} — ${esc(l.commodity)}</option>`).join("")}</select></label>
          <label>Device ID *<input name="device_uid" required placeholder="SENS-NK-09" /></label>
          <label>Instrument Name *<input name="name" required placeholder="Silo Grain Moisture Probe" /></label>
          <label>Type<select name="device_type"><option value="iot_sensor">Connected Sensor</option><option value="laboratory_instrument">Lab Instrument</option><option value="manual">Manual Field Meter</option></select></label>
          <label>Measured Property *<input name="observed_property" required value="moisture_content" /></label>
          <label>Unit *<input name="unit" required value="%" /></label>
          <label>Location<input name="location" placeholder="Nakuru Silo B" /></label>
          <label>Safe Minimum<input name="min_valid_value" type="number" step="any" value="5" /></label>
          <label>Safe Maximum<input name="max_valid_value" type="number" step="any" value="25" /></label>
          <label class="full">Calibration Certificate Ref<input name="calibration_ref" placeholder="KEBS-CAL-2026-041" /></label>
          <div class="full actions"><button class="btn primary" type="submit">Register Instrument</button></div>
        </form>`);
        $("#dev-form").onsubmit = async (e) => {
          e.preventDefault();
          const d = Object.fromEntries(new FormData(e.target).entries());
          d.project_id = d.project_id === "" ? null : Number(d.project_id);
          d.lot_id = d.lot_id === "" ? null : Number(d.lot_id);
          d.min_valid_value = d.min_valid_value === "" ? null : Number(d.min_valid_value);
          d.max_valid_value = d.max_valid_value === "" ? null : Number(d.max_valid_value);
          await api("/api/sensors", { method: "POST", body: JSON.stringify(d) });
          closeModal(); toast("Instrument registered"); renderObservations();
        };
      };
    }
    if ($("#btn-new-obs")) {
      $("#btn-new-obs").onclick = () => {
        openModal("Record Quality / Storage Check", `<form id="obs-form" class="form-grid">
          <label>Linked Programme (Optional)<select name="project_id"><option value="">Standalone Check</option>${projs.map((p) => `<option value="${p.id}">#${p.id} — ${esc(p.name)}</option>`).join("")}</select></label>
          <label>Linked Harvest Batch (Optional)<select name="lot_id"><option value="">General Site</option>${lots.map((l) => `<option value="${l.id}">${esc(l.code)} — ${esc(l.commodity)}</option>`).join("")}</select></label>
          <label>Batch / Facility Checked *<input name="subject" required placeholder="Maize Batch #1 / Silo Bay B" /></label>
          <label>Property *<input name="property" required placeholder="moisture_content, temperature, aflatoxin_ppb" /></label>
          <label>Measured Value *<input name="value" type="number" step="any" required /></label>
          <label>Unit *<input name="unit" required placeholder="%, C, F, kg, ppb" /></label>
          <label>Method<select name="method"><option value="manual">Manual Field Check</option><option value="iot_sensor">Connected Sensor</option><option value="laboratory_instrument">Lab Test</option></select></label>
          <label>Calibration Certificate<input name="calibration_ref" /></label>
          <label>Location<input name="location" /></label>
          <label>Margin of Error<input name="uncertainty" type="number" step="any" /></label>
          <div class="full actions"><button class="btn primary" type="submit">Save Check</button></div>
        </form>`);
        $("#obs-form").onsubmit = async (e) => {
          e.preventDefault();
          const d = Object.fromEntries(new FormData(e.target).entries());
          d.project_id = d.project_id === "" ? null : Number(d.project_id);
          d.lot_id = d.lot_id === "" ? null : Number(d.lot_id);
          d.value = Number(d.value);
          d.uncertainty = d.uncertainty === "" ? null : Number(d.uncertainty);
          if (!navigator.onLine || STATE.offlineSimulated) {
            STATE.offlineQueue.push({ client_uuid: `obs-${Date.now()}-${Math.random().toString(36).slice(2,7)}`, entity_type: "observation", client_timestamp: new Date().toISOString(), payload: d });
            saveQueue(); closeModal(); toast("Check saved offline — ready to sync once connected"); return;
          }
          const res = await api("/api/observations", { method: "POST", body: JSON.stringify(d) });
          closeModal();
          toast(res.anomaly_reason ? `Flagged alert: ${res.anomaly_reason}` : "Check saved & standardised", res.anomaly_reason ? "error" : "success");
          refreshBadges(); renderObservations();
        };
      };
    }
  }

  // ── VIEW 7B: CROPS & COLLECTION SITES CATALOG ───────────────────────────────
  async function renderCatalog() {
    const [comms, geos] = await Promise.all([api("/api/commodities"), api("/api/geographies")]);
    const tab = STATE.subTabs.catalog || "commodities";
    const canWrite = isWriteAllowed(["admin", "project_manager", "analyst"]);

    $("#app-root").innerHTML = `
      <div class="page-head">
        <div><h1>Crops, Reference Prices &amp; Collection Sites</h1><p>Manage standard crop varieties, quality specifications, local market prices, and geographic aggregation hubs across your value chains.</p></div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          ${canWrite ? `<button class="btn" id="btn-new-geo">＋ Add Collection Site</button><button class="btn primary" id="btn-new-comm">＋ Add Crop / Commodity</button>` : ""}
        </div>
      </div>

      <div class="seg-tabs">
        <button class="${tab === "commodities" ? "active" : ""}" data-cat-tab="commodities">Crops &amp; Prices (${comms.length})</button>
        <button class="${tab === "geographies" ? "active" : ""}" data-cat-tab="geographies">Collection Hubs &amp; Regions (${geos.length})</button>
      </div>

      ${tab === "commodities" ? `
        <div class="panel">
          <h2>Tracked Crops &amp; Market Reference Benchmarks</h2>
          <div class="table-wrap"><table>
            <thead><tr><th>Crop</th><th>Category</th><th>Varieties</th><th>Reference Price</th><th>Perishability</th><th>Quality Attributes</th></tr></thead>
            <tbody>${comms.map((cm) => `<tr>
              <td><b>${esc(cm.name)}</b></td>
              <td><span class="pill gray">${esc(humanLabel(cm.category))}</span></td>
              <td class="small">${esc((cm.varieties || []).join(", ") || "—")}</td>
              <td><b>$${fmtNum(cm.reference_price_usd_per_kg, 2)} / ${esc(cm.standard_unit)}</b></td>
              <td>${statusPill(cm.perishability_class === "very_high" ? "limited" : cm.perishability_class === "high" ? "moderate" : "strong")}</td>
              <td class="small muted">${esc((cm.quality_attributes || []).map(humanLabel).join(", ") || "—")}</td>
            </tr>`).join("") || `<tr><td colspan="6" class="empty">No crops configured yet.</td></tr>`}</tbody>
          </table></div>
        </div>
      ` : `
        <div class="panel">
          <h2>Collection Hubs, Regions &amp; Climate Zones</h2>
          <div class="table-wrap"><table>
            <thead><tr><th>Site / Hub</th><th>Region &amp; Country</th><th>Climate Zone</th><th>GPS Coordinates</th></tr></thead>
            <tbody>${geos.map((g) => `<tr>
              <td><b>${esc(g.site_name || g.region || g.country)}</b></td>
              <td>${esc(g.region ? `${g.region}, ${g.country}` : g.country)} ${g.iso_code ? `<span class="pill gray">${esc(g.iso_code)}</span>` : ""}</td>
              <td class="small">${esc(g.climate_zone || "—")}</td>
              <td class="mono small">${g.latitude != null && g.longitude != null ? `${g.latitude}, ${g.longitude}` : "—"}</td>
            </tr>`).join("") || `<tr><td colspan="4" class="empty">No collection sites registered yet.</td></tr>`}</tbody>
          </table></div>
        </div>
      `}
    `;

    document.querySelectorAll("[data-cat-tab]").forEach((b) => {
      b.onclick = () => { STATE.subTabs.catalog = b.dataset.catTab; renderCatalog(); };
    });
    if ($("#btn-new-comm")) {
      $("#btn-new-comm").onclick = () => {
        openModal("Add Crop / Commodity Benchmark", `<form id="comm-form" class="form-grid">
          <label>Crop Name *<input name="name" required placeholder="e.g., Sorghum, Mangoes, Coffee" /></label>
          <label>Category<select name="category"><option value="grain">Grain</option><option value="legume">Legume</option><option value="tuber">Tuber</option><option value="vegetable">Vegetable</option><option value="fruit">Fruit</option><option value="cash_crop">Cash Crop</option></select></label>
          <label>Varieties (comma-separated)<input name="varieties" placeholder="Gadam, Serena" /></label>
          <label>Reference Market Price ($/kg)<input name="reference_price_usd_per_kg" type="number" step="0.01" value="0.50" /></label>
          <label>Standard Unit<input name="standard_unit" value="kg" /></label>
          <label>Perishability<select name="perishability_class"><option value="low">Low (Dry Grain/Legume)</option><option value="medium">Medium</option><option value="high">High (Tubers/Fruit)</option><option value="very_high">Very High (Fresh Horticulture)</option></select></label>
          <label class="full">Key Quality Attributes (comma-separated)<input name="quality_attributes" placeholder="moisture_content, bruising_pct, aflatoxin_ppb" /></label>
          <div class="full actions"><button class="btn primary" type="submit">Save Crop</button></div>
        </form>`);
        $("#comm-form").onsubmit = async (e) => {
          e.preventDefault();
          try {
            const d = Object.fromEntries(new FormData(e.target).entries());
            d.varieties = d.varieties.split(",").map((x) => x.trim()).filter(Boolean);
            d.quality_attributes = d.quality_attributes.split(",").map((x) => x.trim()).filter(Boolean);
            d.reference_price_usd_per_kg = Number(d.reference_price_usd_per_kg || 0);
            await api("/api/commodities", { method: "POST", body: JSON.stringify(d) });
            closeModal(); toast("Crop added to catalog"); STATE.subTabs.catalog = "commodities"; renderCatalog();
          } catch (err) { toast(err.message, "error"); }
        };
      };
    }
    if ($("#btn-new-geo")) {
      $("#btn-new-geo").onclick = () => {
        openModal("Add Collection Site / Hub", `<form id="geo-form" class="form-grid">
          <label>Country *<input name="country" required placeholder="Kenya, Uganda, Ghana…" /></label>
          <label>Country Code<input name="iso_code" placeholder="KE, UG, GH" /></label>
          <label>Region / County<input name="region" placeholder="Meru, Arusha, Ashanti…" /></label>
          <label>Hub / Site Name<input name="site_name" placeholder="Meru Packhouse & Cold Hub" /></label>
          <label>Climate Zone<input name="climate_zone" placeholder="Tropical Highland, Semi-Arid…" /></label>
          <label>Latitude (Optional)<input name="latitude" type="number" step="any" placeholder="0.047" /></label>
          <label>Longitude (Optional)<input name="longitude" type="number" step="any" placeholder="37.656" /></label>
          <div class="full actions"><button class="btn primary" type="submit">Save Collection Site</button></div>
        </form>`);
        $("#geo-form").onsubmit = async (e) => {
          e.preventDefault();
          try {
            const d = Object.fromEntries(new FormData(e.target).entries());
            d.latitude = d.latitude === "" ? null : Number(d.latitude);
            d.longitude = d.longitude === "" ? null : Number(d.longitude);
            await api("/api/geographies", { method: "POST", body: JSON.stringify(d) });
            closeModal(); toast("Collection site added"); STATE.subTabs.catalog = "geographies"; renderCatalog();
          } catch (err) { toast(err.message, "error"); }
        };
      };
    }
  }

  // ── VIEW 8: IMPACT & SAVINGS RESULTS ────────────────────────────────────────
  async function renderEvaluations() {
    const [evals, projs] = await Promise.all([api("/api/evaluations"), api("/api/projects")]);
    const projName = (pid) => projs.find((p) => p.id === pid)?.name || `Project #${pid}`;
    const canWrite = isWriteAllowed(["admin", "analyst", "project_manager"]);

    $("#app-root").innerHTML = `
      <div class="page-head">
        <div><h1>Impact &amp; Financial Savings</h1><p>See whether an intervention actually reduced crop loss, paid back its cost, and saved water &amp; emissions.</p></div>
        ${canWrite ? `<button class="btn primary" id="btn-new-eval">＋ Record Impact Results</button>` : ""}
      </div>
      ${evals.map((e) => `
        <div class="panel">
          <div class="panel-head">
            <div><h2>${esc(projName(e.project_id))} — ${esc(e.indicator)}</h2><div class="small muted">Method: <b>${esc(humanLabel(e.design))}</b> · Farms/Lots sampled: ${e.sample_size ?? "—"} · Comparison: ${esc(e.comparison_group || "None")}</div></div>
            <span class="pill blue">Return (ROI): ${e.roi_pct !== null ? `${e.roi_pct}%` : "—"}</span>
          </div>
          <div class="grid-2" style="align-items:center;margin-bottom:12px">
            <div>${AVCharts.svgDidChart(e)}</div>
            <div class="form-grid">
              <div class="card-item" style="margin:0"><small class="muted">Before → After</small><div><b>${e.baseline_value} → ${e.followup_value}${esc(e.unit)}</b></div><div class="small muted">${e.absolute_change}${esc(e.unit)} (${e.relative_change_pct ?? "—"}%)</div></div>
              <div class="card-item" style="margin:0"><small class="muted">True Net Improvement</small><div><b>${e.did_effect !== null ? `${e.did_effect}${esc(e.unit)}` : "N/A"}</b></div><div class="small muted">Likely range: ${e.ci_low ?? "—"} to ${e.ci_high ?? "—"}</div></div>
              <div class="card-item" style="margin:0"><small class="muted">Net Financial Gain</small><div><b>$${fmtNum(e.net_economic_benefit, 0)}</b></div><div class="small muted">Recovered: $${fmtNum(e.revenue_recovered, 0)} · Payback: ${e.payback_months ?? "—"} mo</div></div>
              <div class="card-item" style="margin:0"><small class="muted">Climate &amp; Water Saved</small><div><b>${fmtNum(e.environmental_co2e_saved_kg, 0)} kg CO₂e</b></div><div class="small muted">${fmtNum(e.environmental_water_saved_l, 0)} L water</div></div>
            </div>
          </div>
          <p class="small"><b>Plain-Language Summary:</b> ${esc(e.interpretation)}</p>
          ${e.sensitivity && e.sensitivity.base_case ? `<div class="grid-3" style="margin-top:8px">
            ${Object.entries(e.sensitivity).map(([k, v]) => `<div class="card-item" style="margin:0"><div class="small muted">${esc(humanLabel(k))}</div><div><b>Net $${fmtNum(v.net_benefit, 0)}</b> · ROI ${v.roi_pct ?? "—"}%</div></div>`).join("")}
          </div>` : ""}
        </div>`).join("") || `<div class="panel empty">No impact results recorded yet.</div>`}
    `;
    if ($("#btn-new-eval")) {
      $("#btn-new-eval").onclick = () => {
        openModal("Record Impact & Financial Savings", `<form id="eval-form" class="form-grid">
          <label class="full">Select Project *<select name="project_id" required>${projs.map((p) => `<option value="${p.id}">#${p.id} — ${esc(p.name)} (${esc(p.commodity)})</option>`).join("")}</select></label>
          <label>What Was Measured *<input name="indicator" required value="Storage crop loss rate" /></label>
          <label>Comparison Method<select name="design">
            <option value="difference_in_differences">Treated vs Control Farms (Strongest)</option>
            <option value="before_after_descriptive">Before &amp; After Only</option>
            <option value="matched_comparison">Matched Farms Comparison</option>
            <option value="randomised_evaluation">Randomised Trial</option>
          </select></label>
          <label>Unit<input name="unit" value="%" /></label>
          <label>Starting Loss Rate (Before) *<input name="baseline_value" type="number" step="any" required value="18.5" /></label>
          <label>New Loss Rate (After) *<input name="followup_value" type="number" step="any" required value="7.2" /></label>
          <label>Comparison Group Before (Optional)<input name="control_baseline_value" type="number" step="any" value="18.0" /></label>
          <label>Comparison Group After (Optional)<input name="control_followup_value" type="number" step="any" value="17.1" /></label>
          <label>Farms / Lots Sampled<input name="sample_size" type="number" value="120" /></label>
          <label>Margin of Error (%)<input name="uncertainty_pct" type="number" step="any" value="8" /></label>
          <label>Extra Crop Saved for Sale (kg)<input name="additional_saleable_qty_kg" type="number" step="any" value="28250" /></label>
          <label>Selling Price ($/kg)<input name="realized_price_per_kg" type="number" step="any" value="0.44" /></label>
          <label>Upfront Equipment Cost ($)<input name="intervention_capex" type="number" step="any" value="4800" /></label>
          <label>Yearly Running Cost ($)<input name="annual_opex" type="number" step="any" value="950" /></label>
          <label>Emissions Avoided (kg CO₂e)<input name="environmental_co2e_saved_kg" type="number" step="any" value="14125" /></label>
          <label>Water Saved (Litres)<input name="environmental_water_saved_l" type="number" step="any" value="22600000" /></label>
          <label class="full">Other Factors / Weather Notes<textarea name="confounding_factors"></textarea></label>
          <div class="full actions"><button class="btn primary" type="submit">Calculate &amp; Save Results</button></div>
        </form>`);
        $("#eval-form").onsubmit = async (e) => {
          e.preventDefault();
          const d = Object.fromEntries(new FormData(e.target).entries());
          ["project_id","sample_size","baseline_value","followup_value","control_baseline_value","control_followup_value","uncertainty_pct","additional_saleable_qty_kg","realized_price_per_kg","intervention_capex","annual_opex","environmental_co2e_saved_kg","environmental_water_saved_l"].forEach((k) => {
            d[k] = d[k] === "" ? null : Number(d[k]);
          });
          await api("/api/evaluations", { method: "POST", body: JSON.stringify(d) });
          closeModal(); toast("Impact & financial return calculated"); refreshBadges(); renderEvaluations();
        };
      };
    }
  }

  // ── VIEW 9: INDEPENDENT REVIEW & DISPUTES ───────────────────────────────────
  async function renderVerifications() {
    const [cases, projs, evs, evals] = await Promise.all([
      api("/api/verifications"),
      api("/api/projects"),
      api("/api/evidence"),
      api("/api/evaluations"),
    ]);
    const projName = (pid) => projs.find((p) => p.id === pid)?.name || (pid ? `Programme #${pid}` : "General");
    const evTitle = (eid) => evs.find((x) => x.id === eid)?.title || `Evidence #${eid}`;
    const canReview = isWriteAllowed(["admin", "reviewer"]);
    const canOpen = isWriteAllowed(["admin", "reviewer", "project_manager", "funder"]);
    const isAdmin = STATE.user.role === "admin";

    $("#app-root").innerHTML = `
      ${STATE.user.role === "reviewer" ? roleBannerHtml(`<button class="btn-on-dark-solid" onclick="window._nav('stellar')">Audit Seals &amp; Receipts →</button>`) : ""}
      <div class="page-head">
        <div><h1>Independent Review &amp; Quality Assurance</h1><p>Inspect supporting research and uploaded lab files, complete quality checklists, confirm real crop-loss reductions independently, or pause payouts if anything needs review.</p></div>
        ${canOpen ? `<button class="btn primary" id="btn-new-ver">＋ Request Independent Review</button>` : ""}
      </div>
      ${cases.map((v) => `
        <div class="panel">
          <div class="panel-head">
            <div><h2>Review #${v.id} — ${esc(projName(v.project_id))} ${statusPill(v.status)}</h2>
              <div class="small muted">Requested by: <b>${esc(v.requested_by)}</b> (${esc(v.requested_by_org || "—")}) · Auditor: <b>${esc(v.reviewer || "Unassigned")}</b> · Measured Loss Drop: <b>${v.baseline_loss_bps / 100}% → ${v.achieved_loss_bps / 100}%</b></div>
            </div>
            <div style="display:flex;gap:6px;flex-wrap:wrap">
              ${v.status !== "disputed" ? `
                ${canReview ? `<button class="btn sm primary" data-ver-dec="${v.id}">Approve / Decide</button>` : ""}
                ${canOpen ? `<button class="btn sm danger" data-ver-disp="${v.id}">Flag Problem</button>` : ""}
              ` : (isAdmin ? `<button class="btn sm blue" data-ver-res="${v.id}">Resolve Dispute (Admin)</button>` : `<span class="pill red">Paused — Waiting for Admin Review</span>`)}
            </div>
          </div>
          <div class="small" style="margin-bottom:10px">
            <b>Assurance Standard:</b> ${esc(v.standard)} · <b>Supporting Evidence:</b>
            ${(v.evidence_ids || []).length ? (v.evidence_ids || []).map((id) => `<button type="button" class="chip" style="padding:3px 9px;font-size:11.5px;margin-left:4px" data-ver-ev="${id}" title="${esc(evTitle(id))}">📄 #${id} ${esc(evTitle(id).slice(0, 36))}${evTitle(id).length > 36 ? "…" : ""}</button>`).join("") : `<span class="muted">None attached yet</span>`}
          </div>
          <div class="card-item">
            <div class="panel-head" style="margin-bottom:6px"><h3>Quality Assurance Checklist</h3>${canReview ? `<button class="btn sm" data-save-chk="${v.id}">Save Checklist</button>` : ""}</div>
            <div data-chk-box="${v.id}">
              ${(v.checklist || []).map((item, idx) => `<label style="display:flex;align-items:center;gap:8px;padding:4px 0;color:var(--ink);font-weight:500">
                <input type="checkbox" data-chk-idx="${idx}" ${item.passed ? "checked" : ""} ${canReview ? "" : "disabled"} style="width:auto;margin:0" /> ${esc(item.item)}
              </label>`).join("")}
            </div>
          </div>
          <h3>Decision &amp; Audit History (${v.decisions.length})</h3>
          <div class="table-wrap"><table>
            <thead><tr><th>Action</th><th>Outcome</th><th>Auditor</th><th>Notes</th><th>Audit Seal</th><th>Date</th></tr></thead>
            <tbody>
              ${v.decisions.map((d) => `<tr>
                <td>${esc(humanLabel(d.action_type))}</td>
                <td>${statusPill(d.decision)}</td>
                <td>${esc(d.reviewer)} <span class="small muted">${esc(d.reviewer_org)}</span></td>
                <td>${esc(d.rationale)}</td>
                <td class="mono small">${shortHash(d.rationale_hash)}</td>
                <td class="small">${fmtDate(d.decided_at)}</td>
              </tr>`).join("") || `<tr><td colspan="6" class="empty">Waiting for an independent auditor to inspect and sign off.</td></tr>`}
            </tbody>
          </table></div>
        </div>`).join("") || `<div class="panel empty">No independent reviews open yet.</div>`}
    `;

    document.querySelectorAll("[data-ver-ev]").forEach((b) => {
      b.onclick = () => inspectEvidence(Number(b.dataset.verEv), false);
    });
    document.querySelectorAll("[data-save-chk]").forEach((b) => {
      b.onclick = async () => {
        const cid = Number(b.dataset.saveChk);
        const vc = cases.find((x) => x.id === cid);
        const box = document.querySelector(`[data-chk-box="${cid}"]`);
        const updated = (vc.checklist || []).map((item, idx) => ({ item: item.item, passed: Boolean(box.querySelector(`[data-chk-idx="${idx}"]`).checked) }));
        try {
          await api(`/api/verifications/${cid}/checklist`, { method: "PUT", body: JSON.stringify({ checklist: updated }) });
          toast("Quality checklist saved"); renderVerifications();
        } catch (err) { toast(err.message, "error"); }
      };
    });
    if ($("#btn-new-ver")) {
      $("#btn-new-ver").onclick = () => {
        openModal("Request Independent Review", `<form id="ver-form" class="form-grid">
          <label class="full">Select Programme<select name="project_id">${projs.map((p) => `<option value="${p.id}">#${p.id} — ${esc(p.name)}</option>`).join("")}</select></label>
          <label>Record Type *<select name="subject_type"><option value="evaluation">Impact &amp; Savings Result</option><option value="evidence">Research Evidence</option><option value="project">Programme Milestone</option></select></label>
          <label>Linked Impact Result / Record *<select name="subject_id">
            ${evals.map((ev) => `<option value="${ev.id}">Result #${ev.id} — ${esc(ev.indicator)} (${ev.baseline_value}% → ${ev.followup_value}%)</option>`).join("") || `<option value="1">Record #1</option>`}
          </select></label>
          <label>Starting Loss Rate (%) *<input name="baseline_loss_pct" type="number" step="0.1" value="18.5" required /></label>
          <label>New Measured Loss Rate (%) *<input name="achieved_loss_pct" type="number" step="0.1" value="7.2" required /></label>
          <label>Requested By<input name="requested_by" value="${esc(STATE.user.id)}" /></label>
          <label>Your Organisation<input name="requested_by_org" value="${esc(STATE.user.organisation_name)}" /></label>
          <label class="full">Review Standard<input name="standard" value="AgriVerity-Assurance-V1" /></label>
          <div class="full">
            <label style="margin-bottom:6px">Attach Supporting Research / Evidence *</label>
            <div style="max-height:130px;overflow:auto;border:1px solid var(--line);border-radius:9px;padding:8px 10px;background:var(--panel-alt)">
              ${evs.map((e, i) => `<label style="display:flex;align-items:center;gap:8px;padding:3px 0;font-weight:500"><input type="checkbox" name="ev_pick" value="${e.id}" ${i === 0 ? "checked" : ""} style="width:auto;margin:0" /> #${e.id} ${esc(e.title)}</label>`).join("")}
            </div>
          </div>
          <label class="full">Notes for Independent Auditor<textarea name="notes" placeholder="Add field context or links to weighing records…"></textarea></label>
          <div class="full actions"><button class="btn primary" type="submit">Submit for Review</button></div>
        </form>`);
        $("#ver-form").onsubmit = async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          const d = Object.fromEntries(fd.entries());
          d.project_id = d.project_id === "" ? null : Number(d.project_id);
          d.subject_id = Number(d.subject_id);
          d.baseline_loss_bps = Math.round(Number(d.baseline_loss_pct || 0) * 100);
          d.achieved_loss_bps = Math.round(Number(d.achieved_loss_pct || 0) * 100);
          delete d.baseline_loss_pct;
          delete d.achieved_loss_pct;
          delete d.ev_pick;
          d.evidence_ids = fd.getAll("ev_pick").map(Number).filter(Boolean);
          await api("/api/verifications", { method: "POST", body: JSON.stringify(d) });
          closeModal(); toast("Submitted for independent review"); refreshBadges(); renderVerifications();
        };
      };
    }
    document.querySelectorAll("[data-ver-dec]").forEach((b) => {
      b.onclick = () => {
        const cid = Number(b.dataset.verDec);
        openModal(`Record Auditor Decision — Review #${cid}`, `<form id="vdec-form" class="form-grid">
          <label>Decision<select name="decision"><option value="approved">Approve Verified Outcome</option><option value="rejected">Reject Claim</option><option value="needs_more_evidence">Request More Proof</option></select></label>
          <label>Independent Auditor *<input name="reviewer" required value="${esc(STATE.user.id)}" /></label>
          <label class="full">Auditor Organisation<input name="reviewer_org" value="${esc(STATE.user.organisation_name)}" /></label>
          <label class="full">Audit Rationale *<textarea name="rationale" required>Cross-checked weighing logs, calibrated moisture observations, and random sampling records.</textarea></label>
          <div class="full actions"><button class="btn primary" type="submit">Submit Official Sign-Off</button></div>
        </form>`);
        $("#vdec-form").onsubmit = async (e) => {
          e.preventDefault();
          try {
            await api(`/api/verifications/${cid}/decision`, { method: "POST", body: JSON.stringify(Object.fromEntries(new FormData(e.target).entries())) });
            closeModal(); toast("Audit decision recorded"); renderVerifications();
          } catch (err) { toast(err.message, "error"); }
        };
      };
    });
    document.querySelectorAll("[data-ver-disp]").forEach((b) => {
      b.onclick = () => {
        const cid = Number(b.dataset.verDisp);
        openModal(`Flag Problem / Dispute — Review #${cid}`, `<form id="vdisp-form" class="form-grid">
          <label class="full">Raised By *<input name="challenger" required value="${esc(STATE.user.id)}" /></label>
          <label class="full">Reason (automatically pauses all linked escrow payouts) *<textarea name="reason" required></textarea></label>
          <div class="full actions"><button class="btn danger" type="submit">Open Dispute &amp; Pause Escrow</button></div>
        </form>`);
        $("#vdisp-form").onsubmit = async (e) => {
          e.preventDefault();
          await api(`/api/verifications/${cid}/dispute`, { method: "POST", body: JSON.stringify(Object.fromEntries(new FormData(e.target).entries())) });
          closeModal(); toast("Dispute flagged — linked payouts paused!", "error"); renderVerifications();
        };
      };
    });
    document.querySelectorAll("[data-ver-res]").forEach((b) => {
      b.onclick = () => {
        const cid = Number(b.dataset.verRes);
        openModal(`Admin Dispute Resolution — Review #${cid}`, `<form id="vres-form" class="form-grid">
          <label>Final Decision<select name="final_decision"><option value="approved">Approve &amp; Unfreeze Payouts</option><option value="rejected">Reject Claim</option><option value="needs_more_evidence">Request More Proof</option></select></label>
          <label>Resolver *<input name="resolver" required value="${esc(STATE.user.id)}" /></label>
          <label class="full">Resolution Notes *<textarea name="resolution_notes" required></textarea></label>
          <div class="full actions"><button class="btn primary" type="submit">Publish Resolution</button></div>
        </form>`);
        $("#vres-form").onsubmit = async (e) => {
          e.preventDefault();
          try {
            await api(`/api/verifications/${cid}/resolve`, { method: "POST", body: JSON.stringify(Object.fromEntries(new FormData(e.target).entries())) });
            closeModal(); toast("Dispute resolved"); renderVerifications();
          } catch (err) { toast(err.message, "error"); }
        };
      };
    });
  }

  // ── VIEW 10: FUNDING, ESCROW & PAYOUTS (SEGMENTED SUB-TABS!) ────────────────
  async function renderFinance() {
    const [agrs, txs, trial, wrs, claims, projs, lots] = await Promise.all([
      api("/api/funding-agreements"),
      api("/api/funding"),
      api("/api/ledger/trial-balance"),
      api("/api/warehouse-receipts"),
      api("/api/insurance-claims"),
      api("/api/projects"),
      api("/api/lots"),
    ]);
    const projName = (pid) => projs.find((p) => p.id === pid)?.name || `Project #${pid}`;
    const tab = STATE.subTabs.finance || "escrow";
    const canFund = isWriteAllowed(["admin", "funder"]);
    const canOps = isWriteAllowed(["admin", "funder", "project_manager"]);

    $("#app-root").innerHTML = `
      ${STATE.user.role === "funder" ? roleBannerHtml(`<button class="btn-on-dark-solid" id="banner-new-agr">＋ Create Funding Agreement</button>`) : ""}
      <div class="page-head">
        <div><h1>Project Funding, Escrow &amp; Payouts</h1><p>Hold project capital safely in escrow, release payments when loss reduction is confirmed, pay groups of farmers, and review balanced books.</p></div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <span class="pill ${trial.balanced ? "" : "red"}">Accounting Books: ${trial.balanced ? "Balanced ✓" : "Needs Check ⚠"}</span>
          ${canFund ? `<button class="btn" id="btn-batch-pay">Pay Multiple Farmers</button><button class="btn primary" id="btn-new-agr">＋ New Funding Pool</button>` : ""}
        </div>
      </div>

      <div class="seg-tabs">
        <button class="${tab === "escrow" ? "active" : ""}" data-fin-tab="escrow">Escrow &amp; Co-Funding (${agrs.length})</button>
        <button class="${tab === "ledger" ? "active" : ""}" data-fin-tab="ledger">Balanced Books (${txs.length})</button>
        <button class="${tab === "conditional" ? "active" : ""}" data-fin-tab="conditional">Storage Receipts &amp; Insurance (${wrs.length + claims.length})</button>
      </div>

      ${tab === "escrow" ? `
        <div class="panel">
          <div class="panel-head"><h2>Escrow &amp; Cooperative Co-Funding Pools</h2></div>
          ${agrs.map((a) => `
            <div class="card-item">
              <div class="panel-head" style="margin-bottom:6px">
                <div><b>#${a.id} ${esc(a.title)}</b> (${esc(projName(a.project_id))}) ${statusPill(a.status)} ${a.rbf_enabled ? `<span class="pill blue">Outcome Payout: ${a.rbf_min_reduction_bps/100}%–${a.rbf_full_reduction_bps/100}% Loss Drop</span>` : ""} ${a.is_cooperative_pool ? `<span class="pill">Co-Funding Pool</span>` : ""}</div>
                <div style="display:flex;gap:6px">
                  ${canFund && a.status !== "cancelled" ? `<button class="btn sm primary" data-fund-agr="${a.id}">＋ Deposit</button><button class="btn sm danger" data-cancel-agr="${a.id}">Cancel for Refunds</button>` : (a.status === "cancelled" ? `<span class="pill red">Cancelled — Refunds Open</span>` : "")}
                </div>
              </div>
              <div class="grid-3" style="margin:8px 0">
                <div><small class="muted">Funded / Budget</small><div><b>${fmtNum(a.funded_amount, 2)} / ${fmtNum(a.total_budget, 2)} ${esc(a.asset_code)}</b></div></div>
                <div><small class="muted">Paid Out / Available / Refunded</small><div><b>${fmtNum(a.released_amount, 2)} / ${fmtNum(a.available_balance, 2)} / ${fmtNum(a.refunded_amount, 2)} ${esc(a.asset_code)}</b></div></div>
                <div><small class="muted">Sign-Offs Required</small><div><b>${a.approval_threshold} approvers</b> ${a.stellar_tx_hash ? `· Receipt <span class="mono">${shortHash(a.stellar_tx_hash)}</span>` : ""}</div></div>
              </div>
              ${a.contributions.length ? `<div style="margin-top:8px">
                <div class="small muted" style="margin-bottom:4px"><b>Co-Funders &amp; Proportional Pool Shares:</b></div>
                ${a.contributions.map((c) => `<div style="display:flex;justify-content:space-between;align-items:center;padding:5px 0;border-top:1px solid var(--line)" class="small">
                  <span><b>${esc(c.contributor_name)}</b> — ${fmtNum(c.amount, 2)} ${esc(c.asset_code)} (<b>${c.share_pct}%</b> share) ${c.refunded_amount > 0 ? `· Refunded: ${fmtNum(c.refunded_amount, 2)}` : ""}</span>
                  ${canFund && a.status === "cancelled" && c.refunded_amount <= 0 ? `<button class="btn sm" data-ref-contrib="${a.id}:${c.id}">Claim Proportional Refund</button>` : statusPill(c.status)}
                </div>`).join("")}
              </div>` : ""}
            </div>`).join("") || `<div class="empty">No funding pools created yet.</div>`}
        </div>
      ` : tab === "ledger" ? `
        <div class="grid-2">
          <div class="panel">
            <div class="panel-head"><h2>Double-Entry Trial Balance</h2><button class="btn sm" type="button" data-auth-dl="/api/exports/ledger.csv" data-dl-name="agriverity-double-entry-ledger.csv">⬇ Export Ledger CSV</button></div>
            <div class="table-wrap"><table>
              <thead><tr><th>Account</th><th>Currency</th><th>Side</th><th>Total</th></tr></thead>
              <tbody>${trial.accounts.map((a) => `<tr><td><b>${esc(humanLabel(a.account_code))}</b></td><td>${esc(a.currency)}</td><td>${statusPill(a.direction)}</td><td><b>${fmtNum(a.total, 2)}</b></td></tr>`).join("") || `<tr><td colspan="4" class="empty">No accounting entries yet.</td></tr>`}</tbody>
            </table></div>
          </div>
          <div class="panel">
            <h2>Disbursement &amp; Deposit Ledger (${txs.length})</h2>
            <div class="table-wrap"><table>
              <thead><tr><th>ID</th><th>Type</th><th>Amount</th><th>From → To</th><th>Status</th><th>Action</th></tr></thead>
              <tbody>${txs.slice(0, 20).map((t) => `<tr>
                <td>#${t.id}</td>
                <td>${esc(humanLabel(t.transaction_type))}</td>
                <td><b>${fmtNum(t.amount, 2)} ${esc(t.currency)}</b></td>
                <td class="small">${esc(t.payer)} → ${esc(t.payee)}</td>
                <td>${statusPill(t.reconciliation_status)}</td>
                <td>${canFund && t.reconciliation_status !== "reversed" && t.status !== "reversal" ? `<button class="btn sm danger" data-rev-tx="${t.id}">Reverse</button>` : "—"}</td>
              </tr>`).join("") || `<tr><td colspan="6" class="empty">No transactions yet.</td></tr>`}</tbody>
            </table></div>
          </div>
        </div>
      ` : `
        <div class="grid-2">
          <div class="panel">
            <div class="panel-head"><h2>Warehouse Storage Receipts (Custody-Gated)</h2>${canOps ? `<button class="btn sm" id="btn-new-wr">＋ Register Receipt</button>` : ""}</div>
            <p class="small muted">Collateral financing remains locked until enforceable warehouse operator licensing and legal title are confirmed.</p>
            ${wrs.map((w) => `<div class="card-item"><b>${esc(w.receipt_number)}</b> (Batch #${w.lot_id}) · ${Number(w.stored_quantity).toLocaleString()} ${esc(w.unit)} · Operator: ${esc(w.custodian_name)}<div>${statusPill(w.legal_enforceability_status)} Collateral Ready: <b>${w.tokenisation_enabled ? "Yes" : "Pending Custody Check"}</b></div></div>`).join("") || `<div class="empty">No warehouse receipts registered yet.</div>`}
          </div>
          <div class="panel">
            <div class="panel-head"><h2>Crop Insurance Claims (Insurer-Governed)</h2>${canOps ? `<button class="btn sm" id="btn-new-ins">＋ Submit Claim</button>` : ""}</div>
            <p class="small muted">AgriVerity packages verified field evidence cleanly; licensed insurers always retain binding claim approval authority.</p>
            ${claims.map((cl) => `<div class="card-item" style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
              <div><b>${esc(cl.policy_reference)}</b> (${esc(cl.insurer_name)}) · Claimed: <b>$${fmtNum(cl.claimed_loss_amount, 0)}</b><div class="small muted" style="margin:3px 0">${esc(cl.event_description)}</div><div>${statusPill(cl.assessor_status)} Approved Payout: <b>$${fmtNum(cl.approved_payout_amount, 0)}</b></div></div>
              ${canFund && cl.assessor_status === "pending_insurer_review" ? `<button class="btn sm" data-ins-dec="${cl.id}" data-ins-amt="${cl.claimed_loss_amount}">Record Insurer Decision</button>` : ""}
            </div>`).join("") || `<div class="empty">No crop insurance claims submitted yet.</div>`}
          </div>
        </div>
      `}
    `;

    document.querySelectorAll("[data-fin-tab]").forEach((b) => {
      b.onclick = () => { STATE.subTabs.finance = b.dataset.finTab; renderFinance(); };
    });

    const openAgrModal = () => {
      openModal("Create Project Funding / Escrow Pool", `<form id="agr-form" class="form-grid">
        <label class="full">Select Project *<select name="project_id" required>${projs.map((p) => `<option value="${p.id}">#${p.id} — ${esc(p.name)} (${esc(p.commodity)})</option>`).join("")}</select></label>
        <label class="full">Funding Pool Name *<input name="title" required placeholder="e.g., Seasonal Grain Storage Outcome Fund" /></label>
        <label>Lead Funder<input name="funder_name" value="${esc(STATE.user.organisation_name)}" /></label>
        <label>Currency<select name="asset_code"><option value="USDC">US Dollar Digital (USDC)</option><option value="EURC">Euro Digital (EURC)</option><option value="XLM">Pilot Network Unit</option></select></label>
        <label>Total Budget *<input name="total_budget" type="number" step="any" required value="25000" /></label>
        <label>Approvers Required Before Release<input name="approval_threshold" type="number" value="2" min="1" /></label>
        <label>Minimum Loss Drop for Payout (%)<input name="rbf_min_pct" type="number" step="0.1" value="4.0" /></label>
        <label>Target Loss Drop for 100% Payout (%)<input name="rbf_full_pct" type="number" step="0.1" value="10.0" /></label>
        <label><input type="checkbox" name="rbf_enabled" checked style="width:auto;display:inline;margin-right:6px" /> Pay based on verified crop-loss reduction</label>
        <label><input type="checkbox" name="is_cooperative_pool" style="width:auto;display:inline;margin-right:6px" /> Allow multiple co-funders to pool funds</label>
        <div class="full actions"><button class="btn primary" type="submit">Create Funding Pool</button></div>
      </form>`);
      $("#agr-form").onsubmit = async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        const d = Object.fromEntries(fd.entries());
        d.project_id = Number(d.project_id);
        d.total_budget = Number(d.total_budget || 0);
        d.approval_threshold = Number(d.approval_threshold || 1);
        d.rbf_min_reduction_bps = Math.round(Number(d.rbf_min_pct || 0) * 100);
        d.rbf_full_reduction_bps = Math.round(Number(d.rbf_full_pct || 0) * 100);
        delete d.rbf_min_pct;
        delete d.rbf_full_pct;
        d.rbf_enabled = fd.get("rbf_enabled") === "on";
        d.is_cooperative_pool = fd.get("is_cooperative_pool") === "on";
        await api("/api/funding-agreements", { method: "POST", body: JSON.stringify(d) });
        closeModal(); toast("Funding pool created and recorded"); renderFinance();
      };
    };
    if ($("#btn-new-agr")) $("#btn-new-agr").onclick = openAgrModal;
    if ($("#banner-new-agr")) $("#banner-new-agr").onclick = openAgrModal;

    document.querySelectorAll("[data-fund-agr]").forEach((b) => {
      b.onclick = () => {
        const aid = Number(b.dataset.fundAgr);
        openModal(`Deposit into Agreement #${aid}`, `<form id="fund-form" class="form-grid">
          <label>Contributor Name *<input name="contributor_name" required value="${esc(STATE.user.organisation_name)}" /></label>
          <label>Amount *<input name="amount" type="number" step="any" required value="5000" /></label>
          <label>Contributor Settlement Account<input name="contributor_stellar_address" placeholder="Optional external account ID" /></label>
          <label>Settlement Receipt Reference (Optional)<input name="stellar_tx_hash" /></label>
          <div class="full actions"><button class="btn primary" type="submit">Record Escrow Deposit</button></div>
        </form>`);
        $("#fund-form").onsubmit = async (e) => {
          e.preventDefault();
          const d = Object.fromEntries(new FormData(e.target).entries());
          d.amount = Number(d.amount);
          await api(`/api/funding-agreements/${aid}/fund`, { method: "POST", body: JSON.stringify(d) });
          closeModal(); toast("Escrow deposit recorded"); renderFinance(); refreshBadges();
        };
      };
    });
    document.querySelectorAll("[data-cancel-agr]").forEach((b) => {
      b.onclick = () => {
        const aid = Number(b.dataset.cancelAgr);
        openModal(`Cancel Agreement #${aid}`, `<form id="canc-form" class="form-grid">
          <label class="full">Cancellation Reason *<textarea name="reason" required placeholder="Project closed early; opening proportional refunds."></textarea></label>
          <div class="full actions"><button class="btn danger" type="submit">Cancel Agreement</button></div>
        </form>`);
        $("#canc-form").onsubmit = async (e) => {
          e.preventDefault();
          try {
            await api(`/api/funding-agreements/${aid}/cancel`, { method: "POST", body: JSON.stringify(Object.fromEntries(new FormData(e.target).entries())) });
            closeModal(); toast("Agreement cancelled — proportional refunds open"); renderFinance();
          } catch (err) { toast(err.message, "error"); }
        };
      };
    });
    document.querySelectorAll("[data-ref-contrib]").forEach((b) => {
      b.onclick = async () => {
        const [aid, cid] = b.dataset.refContrib.split(":");
        try {
          const res = await api(`/api/funding-agreements/${aid}/contributions/${cid}/refund`, { method: "POST" });
          toast(`Refunded ${res.refund_amount} ${res.asset_code} to ${res.contributor_name}`);
          renderFinance(); refreshBadges();
        } catch (err) { toast(err.message, "error"); }
      };
    });
    if ($("#btn-batch-pay")) {
      $("#btn-batch-pay").onclick = () => {
        const activeAgrs = agrs.filter((a) => a.status !== "cancelled" && a.available_balance > 0);
        if (!activeAgrs.length) { toast("Deposit funds into an active funding pool first", "error"); return; }
        const recipientRowHtml = (name = "", role = "farmer", amt = "") => `
          <div class="bp-row" style="display:grid;grid-template-columns:1.5fr 1fr 0.9fr auto;gap:8px;align-items:end;margin-bottom:8px">
            <label>Recipient Name<input class="bp-name" value="${esc(name)}" placeholder="Farmer or Coop Name" required /></label>
            <label>Role<select class="bp-role">
              ${["farmer","cooperative","supplier","transporter","storage_operator"].map((r) => `<option value="${r}" ${role === r ? "selected" : ""}>${esc(humanLabel(r))}</option>`).join("")}
            </select></label>
            <label>Amount<input class="bp-amt" type="number" step="any" min="0.01" value="${esc(amt)}" required /></label>
            <button type="button" class="btn sm danger bp-del" title="Remove row">✕</button>
          </div>`;

        openModal("Pay Multiple Farmers / Suppliers", `<form id="bp-form" class="form-grid">
          <label>Funding Pool *<select name="agreement_id" required>${activeAgrs.map((a) => `<option value="${a.id}">#${a.id} — ${esc(a.title)} (${fmtNum(a.available_balance, 0)} ${esc(a.asset_code)} available)</option>`).join("")}</select></label>
          <label>Payout Description<input name="notes" value="Harvest quality bonus distribution" /></label>
          <div class="full">
            <div class="panel-head" style="margin-bottom:8px"><h3 style="margin:0">Recipients</h3><button type="button" class="btn sm" id="bp-add-row">＋ Add Recipient</button></div>
            <div id="bp-rows">
              ${recipientRowHtml("Wanjiku Smallholder Group", "farmer", "350")}
              ${recipientRowHtml("Rift Valley Silo Operators", "supplier", "450")}
            </div>
          </div>
          <div class="full actions"><button class="btn primary" type="submit">Send Batch Payout</button></div>
        </form>`);

        const bindDel = () => {
          document.querySelectorAll(".bp-del").forEach((btn) => {
            btn.onclick = () => {
              if (document.querySelectorAll(".bp-row").length > 1) btn.closest(".bp-row").remove();
            };
          });
        };
        bindDel();
        $("#bp-add-row").onclick = () => {
          $("#bp-rows").insertAdjacentHTML("beforeend", recipientRowHtml("", "farmer", "200"));
          bindDel();
        };
        $("#bp-form").onsubmit = async (e) => {
          e.preventDefault();
          try {
            const fd = new FormData(e.target);
            const items = Array.from(document.querySelectorAll(".bp-row")).map((row) => ({
              recipient_name: row.querySelector(".bp-name").value.trim(),
              recipient_role: row.querySelector(".bp-role").value,
              amount: Number(row.querySelector(".bp-amt").value),
            })).filter((it) => it.recipient_name && it.amount > 0);
            if (!items.length) { toast("Add at least one recipient with a valid amount", "error"); return; }
            const res = await api("/api/funding/batch-payout", {
              method: "POST",
              body: JSON.stringify({ agreement_id: Number(fd.get("agreement_id")), notes: fd.get("notes"), items }),
            });
            closeModal(); toast(`Paid ${res.total_disbursed} across ${res.recipient_count} recipients`); renderFinance(); refreshBadges();
          } catch (err) { toast(err.message, "error"); }
        };
      };
    }
    document.querySelectorAll("[data-rev-tx]").forEach((b) => {
      b.onclick = () => {
        const tid = Number(b.dataset.revTx);
        openModal(`Post Immutable Reversing Entry — TX #${tid}`, `<form id="rev-form" class="form-grid">
          <label class="full">Reversal Reason (original journal preserved) *<textarea name="reason" required></textarea></label>
          <div class="full actions"><button class="btn danger" type="submit">Post Reversal Journal</button></div>
        </form>`);
        $("#rev-form").onsubmit = async (e) => {
          e.preventDefault();
          try {
            await api(`/api/funding/${tid}/reverse`, { method: "POST", body: JSON.stringify(Object.fromEntries(new FormData(e.target).entries())) });
            closeModal(); toast("Reversing entry posted"); renderFinance();
          } catch (err) { toast(err.message, "error"); }
        };
      };
    });
    if ($("#btn-new-wr")) {
      $("#btn-new-wr").onclick = () => {
        openModal("Register Warehouse Storage Receipt", `<form id="wr-form" class="form-grid">
          <label class="full">Stored Crop Batch *<select name="lot_id" required>${lots.map((l) => `<option value="${l.id}">${esc(l.code)} — ${esc(l.commodity)} (${l.current_quantity} ${esc(l.unit)})</option>`).join("")}</select></label>
          <label>Receipt Number *<input name="receipt_number" required placeholder="WR-KE-2026-104" /></label>
          <label>Warehouse Operator *<input name="custodian_name" required placeholder="Nakuru Certified Grain Warehouse" /></label>
          <label>Operator Licence #<input name="custodian_licence" placeholder="WRSC-LIC-2026" /></label>
          <label>Stored Quantity *<input name="stored_quantity" type="number" step="any" value="2500" required /></label>
          <label>Unit<input name="unit" value="kg" /></label>
          <label class="full"><input type="checkbox" name="legal_enforceability_verified" style="width:auto;display:inline;margin-right:6px" /> Warehouse licence &amp; legal title verified</label>
          <div class="full actions"><button class="btn primary" type="submit">Register Receipt</button></div>
        </form>`);
        $("#wr-form").onsubmit = async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          const d = Object.fromEntries(fd.entries());
          d.lot_id = Number(d.lot_id);
          d.stored_quantity = Number(d.stored_quantity);
          d.legal_enforceability_verified = fd.get("legal_enforceability_verified") === "on";
          await api("/api/warehouse-receipts", { method: "POST", body: JSON.stringify(d) });
          closeModal(); toast("Warehouse receipt registered"); renderFinance();
        };
      };
    }
    if ($("#btn-new-ins")) {
      $("#btn-new-ins").onclick = () => {
        openModal("Submit Crop Insurance Claim", `<form id="ins-form" class="form-grid">
          <label class="full">Project<select name="project_id"><option value="">None / General</option>${projs.map((p) => `<option value="${p.id}">#${p.id} — ${esc(p.name)}</option>`).join("")}</select></label>
          <label>Policy Number *<input name="policy_reference" required placeholder="POL-AGRI-2026-88" /></label>
          <label>Insurance Company *<input name="insurer_name" required placeholder="ACRE Africa Partner" /></label>
          <label>Estimated Loss Claimed ($) *<input name="claimed_loss_amount" type="number" step="any" value="2400" required /></label>
          <label class="full">What Happened *<textarea name="event_description" required placeholder="Describe the weather, storage, or transit incident…"></textarea></label>
          <div class="full actions"><button class="btn primary" type="submit">Submit Claim to Insurer</button></div>
        </form>`);
        $("#ins-form").onsubmit = async (e) => {
          e.preventDefault();
          const d = Object.fromEntries(new FormData(e.target).entries());
          d.project_id = d.project_id ? Number(d.project_id) : null;
          d.claimed_loss_amount = Number(d.claimed_loss_amount);
          await api("/api/insurance-claims", { method: "POST", body: JSON.stringify(d) });
          closeModal(); toast("Claim submitted to insurer workflow"); renderFinance();
        };
      };
    }
    document.querySelectorAll("[data-ins-dec]").forEach((b) => {
      b.onclick = () => {
        const cid = Number(b.dataset.insDec);
        openModal(`Insurer Assessor Decision — Claim #${cid}`, `<form id="ins-dec-form" class="form-grid">
          <label>Assessor Status<select name="assessor_status"><option value="approved_by_insurer">Approve Claim Payout</option><option value="rejected_by_insurer">Decline Claim</option><option value="needs_inspection">Request Site Inspection</option></select></label>
          <label>Approved Payout<input name="approved_payout_amount" type="number" step="any" value="${esc(b.dataset.insAmt)}" /></label>
          <label class="full">Notes<textarea name="notes"></textarea></label>
          <div class="full actions"><button class="btn primary" type="submit">Record Insurer Decision</button></div>
        </form>`);
        $("#ins-dec-form").onsubmit = async (e) => {
          e.preventDefault();
          const d = Object.fromEntries(new FormData(e.target).entries());
          d.approved_payout_amount = Number(d.approved_payout_amount || 0);
          await api(`/api/insurance-claims/${cid}/decision`, { method: "POST", body: JSON.stringify(d) });
          closeModal(); toast("Insurer decision recorded"); renderFinance();
        };
      };
    });
  }

  // ── VIEW 11: AUDIT SEALS & PAYMENT RECEIPTS ─────────────────────────────────
  async function renderStellarHub() {
    const [st, assets, anchors, wallets, comms, events] = await Promise.all([
      api("/api/integrations/stellar"),
      api("/api/stellar/assets"),
      api("/api/stellar/anchors"),
      api("/api/stellar/wallets"),
      api("/api/stellar/commitments"),
      api("/api/stellar/events"),
    ]);
    const tab = STATE.subTabs.stellar || "live";
    const expBase = st.explorer_base || "https://stellar.expert/explorer/testnet";
    const canWrite = isWriteAllowed(["admin", "funder", "reviewer", "project_manager"]);

    $("#app-root").innerHTML = `
      <div class="page-head">
        <div><h1>Audit Seals &amp; Payment Receipts</h1><p>Verify tamper-evident report seals, check official payout receipts, preview local mobile-money &amp; bank payout corridors, and manage treasury accounts.</p></div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <button class="btn blue" id="btn-live-telemetry">Check Treasury Balances</button>
          ${canWrite ? `<button class="btn" id="btn-sync-indexer">⟳ Reconcile Receipts</button><button class="btn primary" id="btn-new-wallet">＋ Add Treasury Account</button>` : ""}
        </div>
      </div>

      <div id="live-telemetry-panel" class="panel hidden"></div>

      <div class="seg-tabs">
        <button class="${tab === "live" ? "active" : ""}" data-st-tab="live">Verify Records</button>
        <button class="${tab === "commitments" ? "active" : ""}" data-st-tab="commitments">Audit Seals (${comms.length})</button>
        <button class="${tab === "assets" ? "active" : ""}" data-st-tab="assets">Currencies &amp; Local Payout Rails</button>
        <button class="${tab === "wallets" ? "active" : ""}" data-st-tab="wallets">Treasury Accounts &amp; History (${wallets.length})</button>
      </div>

      ${tab === "live" ? `
        <div class="grid-2">
          <div class="panel">
            <h2>Verify a Report Seal</h2>
            <form id="pub-verify-form" style="display:flex;gap:8px;margin-bottom:10px">
              <input name="digest" placeholder="Paste 64-character verification code…" value="${esc(comms[0]?.digest || "")}" required />
              <button class="btn primary" type="submit">Verify</button>
            </form>
            <div id="pub-verify-out" class="small muted">Confirms any research, evaluation, or audit record has not been altered.</div>
          </div>
          <div class="panel">
            <h2>Verify an Official Payout Receipt</h2>
            <form id="tx-verify-form" style="display:flex;gap:8px;margin-bottom:10px">
              <input name="tx_hash" placeholder="Paste 64-character payout receipt reference…" value="${esc(events.find((e) => e.event_topic === "ms_rel" && e.tx_hash)?.tx_hash || comms.find((c) => c.tx_hash)?.tx_hash || events.find((e) => e.tx_hash)?.tx_hash || "")}" required />
              <button class="btn blue" type="submit">Check Receipt</button>
            </form>
            <div id="tx-verify-out" class="small muted">Confirms external payment finality and official confirmation sequence.</div>
          </div>
        </div>
        <div class="panel">
          <h2>Active Independent Safeguard Registries (${esc(humanLabel(st.network))})</h2>
          <div class="grid-3">
            ${[["Project Governance Registry", st.contracts.project_registry], ["Independent Audit Registry", st.contracts.evidence_verification], ["Conditional Outcome Escrow", st.contracts.funding_escrow]].map(([n, cid]) => `
              <div class="card-item" style="margin:0">
                <b>${esc(n)}</b>
                <div class="mono small" style="margin:6px 0">${shortHash(cid)}${copyBtn(cid)}</div>
                ${cid ? `<a class="btn sm" target="_blank" href="${expBase}/contract/${esc(cid)}">View Official Proof ↗</a>` : ""}
              </div>`).join("")}
          </div>
        </div>
      ` : tab === "commitments" ? `
        <div class="panel">
          <h2>Tamper-Evident Audit Seals (${comms.length})</h2>
          <div class="table-wrap"><table>
            <thead><tr><th>ID</th><th>Record Sealed</th><th>Verification Code</th><th>Status</th><th>Official Receipt</th><th>Action</th></tr></thead>
            <tbody>${comms.map((c) => `<tr>
              <td>#${c.id}</td>
              <td>${esc(humanLabel(c.subject_type))} #${c.subject_id}</td>
              <td class="mono small">${shortHash(c.digest)}${copyBtn(c.digest)}</td>
              <td>${statusPill(c.chain_status)}</td>
              <td class="mono small">${c.tx_hash ? `<a target="_blank" href="${expBase}/tx/${esc(c.tx_hash)}">${shortHash(c.tx_hash)}</a>${copyBtn(c.tx_hash)}` : "Saved locally"}</td>
              <td>${canWrite && c.chain_status !== "confirmed" ? `<button class="btn sm blue" data-sub-cm="${c.id}">Publish Proof</button>` : statusPill(c.chain_status)}</td>
            </tr>`).join("") || `<tr><td colspan="6" class="empty">No audit seals yet.</td></tr>`}</tbody>
          </table></div>
        </div>
      ` : tab === "assets" ? `
        <div class="grid-2">
          <div class="panel">
            <h2>Supported Currencies (${assets.length})</h2>
            <div class="table-wrap"><table>
              <thead><tr><th>Currency</th><th>Stage</th><th>Category</th><th>Notes &amp; Readiness</th></tr></thead>
              <tbody>${assets.map((a) => `<tr><td><b>${esc(a.asset_code)}</b></td><td class="small">${esc(humanLabel(a.network))}</td><td class="small">${esc(humanLabel(a.asset_type))}</td><td class="small">${statusPill(a.compliance_status)}<div>${esc(a.risk_warning)}</div></td></tr>`).join("")}</tbody>
            </table></div>
          </div>
          <div class="panel">
            <h2>Local Payout Corridors &amp; Indicative FX Preview</h2>
            ${anchors.map((an) => `<div class="card-item">
              <div class="panel-head" style="margin-bottom:4px"><b>${esc(an.provider_name)}</b> ${statusPill(an.operational_status)}</div>
              <div class="small muted">${esc(an.country)} · Payout Channels: ${esc(an.payment_rails.join(", "))} · Verification: ${esc(an.kyc_requirement)}</div>
              <div class="small" style="margin-top:4px">${esc(an.notes)}</div>
            </div>`).join("")}
            <form id="quote-form" class="form-grid" style="margin-top:10px">
              <label>Payout Corridor<select name="domain">${anchors.map((a) => `<option value="${esc(a.domain)}">${esc(a.provider_name)}</option>`).join("")}</select></label>
              <label>Amount (USD)<input name="amount" type="number" value="1000" required /></label>
              <label>Receive Currency<select name="buy_asset"><option value="KES">Kenyan Shilling (KES)</option><option value="USD">US Dollar (USD)</option><option value="EURC">Euro (EUR)</option></select></label>
              <div class="actions" style="align-items:end;margin:0"><button class="btn sm primary" type="submit">Preview FX Conversion</button></div>
            </form>
            <div id="quote-out" class="small" style="margin-top:8px"></div>
          </div>
        </div>
      ` : `
        <div class="grid-2">
          <div class="panel">
            <h2>Registered Treasury Accounts (${wallets.length} · Public IDs Only)</h2>
            <div class="table-wrap"><table>
              <thead><tr><th>Account Name</th><th>Role</th><th>Public Account ID</th><th>Sign-Off Rule</th></tr></thead>
              <tbody>${wallets.map((w) => `<tr><td><b>${esc(w.label)}</b></td><td>${esc(humanLabel(w.account_type))}</td><td class="mono small"><a target="_blank" href="${expBase}/account/${esc(w.public_key)}">${shortHash(w.public_key)}</a>${copyBtn(w.public_key)}</td><td>${w.multisig_threshold}-of-${Math.max(1, (w.signers || []).length)}</td></tr>`).join("") || `<tr><td colspan="4" class="empty">No treasury accounts linked yet.</td></tr>`}</tbody>
            </table></div>
          </div>
          <div class="panel">
            <h2>Reconciled Official Events (${events.length})</h2>
            <div class="table-wrap"><table>
              <thead><tr><th>Event</th><th>Sequence</th><th>Official Receipt</th><th>Status</th></tr></thead>
              <tbody>${events.slice(0, 15).map((ev) => `<tr><td><b>${esc(humanLabel(ev.event_topic))}</b></td><td class="mono small">${ev.ledger_sequence}</td><td class="mono small"><a target="_blank" href="${expBase}/tx/${esc(ev.tx_hash)}">${shortHash(ev.tx_hash)}</a></td><td>${ev.reconciled ? statusPill("reconciled") : statusPill("pending")}</td></tr>`).join("") || `<tr><td colspan="4" class="empty">No reconciled events yet.</td></tr>`}</tbody>
            </table></div>
          </div>
        </div>
      `}
    `;

    document.querySelectorAll("[data-st-tab]").forEach((b) => {
      b.onclick = () => { STATE.subTabs.stellar = b.dataset.stTab; renderStellarHub(); };
    });
    $("#btn-live-telemetry").onclick = async () => {
      const p = $("#live-telemetry-panel");
      p.classList.remove("hidden");
      p.innerHTML = `<div class="muted">Checking live treasury account balances…</div>`;
      const data = await api("/api/stellar/live-overview");
      const h = data.rpc_health || {};
      p.innerHTML = `
        <div class="panel-head"><h2>Live Treasury Verification Status</h2>${h.reachable ? `<span class="pill">Connected · Sequence #${esc(h.latestLedger)}</span>` : `<span class="pill amber">Offline Mode Fallback</span>`}</div>
        <div class="table-wrap"><table>
          <thead><tr><th>Account Name</th><th>Role</th><th>Public ID</th><th>Available Balance</th></tr></thead>
          <tbody>${(data.live_accounts || []).map((a) => `<tr>
            <td><b>${esc(a.label)}</b></td><td>${esc(humanLabel(a.account_type))}</td>
            <td class="mono small"><a target="_blank" href="${esc(a.explorer_url)}">${shortHash(a.public_key)}</a></td>
            <td>${a.funded ? `<b>${fmtNum(a.xlm_balance, 2)} Units</b>` : `<span class="muted">${esc(a.error || "Not funded yet")}</span>`}</td>
          </tr>`).join("")}</tbody>
        </table></div>
      `;
    };
    bindPublicVerifiers("#pub-verify-form", "#pub-verify-out", "#tx-verify-form", "#tx-verify-out");
    if ($("#quote-form")) {
      $("#quote-form").onsubmit = async (e) => {
        e.preventDefault();
        const d = Object.fromEntries(new FormData(e.target).entries());
        d.amount = Number(d.amount);
        try {
          const q = await api("/api/stellar/anchors/quote", { method: "POST", body: JSON.stringify(d) });
          $("#quote-out").innerHTML = `<div class="card-item"><b>${q.sell_amount} ${q.sell_asset} → ~${fmtNum(q.estimated_receive_amount, 2)} ${q.buy_asset}</b> (Indicative Rate: ${q.indicative_rate}, Est. Fee: ${q.estimated_fee})<div class="small muted">${esc(q.disclaimer)}</div></div>`;
        } catch (err) { toast(err.message, "error"); }
      };
    }
    if ($("#btn-sync-indexer")) {
      $("#btn-sync-indexer").onclick = async () => {
        const res = await api("/api/stellar/indexer/sync", { method: "POST" });
        toast(`Reconciliation complete: ${humanLabel(res.status)} (${res.newly_indexed || 0} new, ${res.reconciled_records || 0} matched)`);
        renderStellarHub();
      };
    }
    document.querySelectorAll("[data-sub-cm]").forEach((b) => {
      b.onclick = async () => {
        const res = await api(`/api/stellar/commitments/${b.dataset.subCm}/submit`, { method: "POST" });
        openModal("External Audit Proof Prepared", `
          <div class="notice info">Status: ${statusPill(res.chain_status)} — Prepared safely for external treasury approval without storing private keys.</div>
          <details open><summary class="small muted" style="cursor:pointer">Technical Proof Record</summary><pre class="code-box" style="margin-top:8px">${esc(JSON.stringify(res, null, 2))}</pre></details>
        `);
        renderStellarHub();
      };
    });
    if ($("#btn-new-wallet")) {
      $("#btn-new-wallet").onclick = () => {
        openModal("Register External Treasury Account", `<form id="wal-form" class="form-grid">
          <label>Account Name *<input name="label" required placeholder="Nakuru Coop Treasury" /></label>
          <label>Role<select name="account_type">${["cooperative_treasury","funder","implementer","verifier","beneficiary","contract_account"].map((t) => `<option value="${t}">${esc(humanLabel(t))}</option>`).join("")}</select></label>
          <label class="full">Public Account ID (56 characters) *<input name="public_key" required minlength="56" maxlength="56" placeholder="Public account ID only — NEVER enter private signing keys!" /></label>
          <label>Sign-Offs Required<input name="multisig_threshold" type="number" value="2" min="1" /></label>
          <label>Environment<select name="network"><option value="testnet">Pilot Environment</option><option value="mainnet">Production</option></select></label>
          <div class="full actions"><button class="btn primary" type="submit">Register Account</button></div>
        </form>`);
        $("#wal-form").onsubmit = async (e) => {
          e.preventDefault();
          try {
            const d = Object.fromEntries(new FormData(e.target).entries());
            d.multisig_threshold = Number(d.multisig_threshold || 1);
            await api("/api/stellar/wallets", { method: "POST", body: JSON.stringify(d) });
            closeModal(); toast("Treasury account registered"); renderStellarHub();
          } catch (err) { toast(err.message, "error"); }
        };
      };
    }
  }

  // ── VIEW 12: FIELD RESEARCH ASSISTANT & DATA QUALITY ALERTS ─────────────────
  async function renderAiAssistant() {
    const anomalies = await api("/api/ai/anomalies");
    const entityViewMap = {
      observation: "observations",
      loss_assessment: "losses",
      evaluation: "evaluations",
      funding_transaction: "finance",
      sync_conflict: "offline",
    };
    const allowedViews = new Set(roleCfg().views);

    $("#app-root").innerHTML = `
      <div class="page-head">
        <div><h1>Field Research Assistant &amp; Data Quality Alerts</h1><p>Ask practical harvest-loss and storage questions. Every answer cites verified studies in your library and tells you honestly whenever evidence is missing.</p></div>
      </div>

      <div class="panel">
        <h2>Ask a Grounded Research Question</h2>
        <div class="chip-row">
          <button type="button" class="chip" data-ai-chip="Which storage solutions reduce maize post-harvest losses and what are the caveats?|Maize|storage">Hermetic maize storage &amp; caveats</button>
          <button type="button" class="chip" data-ai-chip="Why do Kenyan Irish potatoes lose quality during transport and handling?|Irish Potatoes|transport">Kenyan potato transit damage</button>
          <button type="button" class="chip" data-ai-chip="When do zero-energy evaporative cool chambers fail for tomatoes?|Tomatoes|aggregation">When do cool chambers fail?</button>
          <button type="button" class="chip" data-ai-chip="What post-harvest curing evidence exists for vanilla in Kenya?|Vanilla|drying">Check missing-evidence safeguard</button>
        </div>
        <form id="ai-form" class="form-grid cols-3">
          <label class="full">Your Question *<input name="question" required value="Which storage solutions reduce maize post-harvest losses and what are the caveats?" /></label>
          <label>Crop / Commodity<input name="commodity" placeholder="Maize, Irish Potatoes, Tomatoes…" /></label>
          <label>Value-Chain Stage<input name="stage" placeholder="storage, transport, drying…" /></label>
          <label>Country<input name="country" placeholder="Kenya, Ghana…" /></label>
          <div class="full actions"><button class="btn primary" type="submit">Find Cited Evidence</button></div>
        </form>
        <div id="ai-out" style="margin-top:14px"></div>
      </div>

      <div class="panel">
        <div class="panel-head"><h2>Data Quality &amp; Consistency Alerts (${anomalies.total_anomalies} item${anomalies.total_anomalies === 1 ? "" : "s"})</h2></div>
        ${anomalies.findings.map((f) => {
          const targetView = entityViewMap[f.entity_type];
          return `<div class="card-item" style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap">
            <div>${statusPill(f.severity === "high" ? "flagged_anomaly" : "pending")} <b>${esc(humanLabel(f.entity_type))} #${f.entity_id}</b> — ${esc(f.issue)}</div>
            ${targetView && allowedViews.has(targetView) ? `<button class="btn sm" onclick="window._nav('${targetView}')">Inspect →</button>` : ""}
          </div>`;
        }).join("") || `<div class="notice success">All readings, evaluations, and financial records pass automated quality checks!</div>`}
      </div>
    `;
    $("#ai-form").onsubmit = async (e) => {
      e.preventDefault();
      const d = Object.fromEntries(new FormData(e.target).entries());
      const res = await api("/api/ai/query", { method: "POST", body: JSON.stringify(d) });
      $("#ai-out").innerHTML = `
        <div class="notice ${res.status === "grounded_response" ? "info" : ""}"><div><b>${esc(res.summary)}</b><div class="small" style="margin-top:4px">${esc(res.safeguard_notice)}</div></div></div>
        ${res.citations.length ? `<h3>Cited Studies (${res.citations.length})</h3>` : ""}
        ${res.citations.map((c) => `<div class="card-item">
          <b>[Study #${c.evidence_id}] ${esc(c.title)}</b> ${statusPill(c.evidence_class)} <span class="small muted">${esc(c.source_org)} (${esc(c.publication_date)})</span>
          <p class="small" style="margin:6px 0">${esc(c.findings_summary || "—")}</p>
          <div class="small muted"><b>Limitations:</b> ${esc(c.limitations || "—")} · <b>Licence:</b> ${esc(c.licence || "—")}</div>
        </div>`).join("")}
        ${res.contradictions_and_caveats.length ? `<h3>Important Caveats &amp; Counter-Evidence</h3>${res.contradictions_and_caveats.map((x) => `<div class="notice"><b>[Study #${x.evidence_id}]</b> ${esc(x.counter_evidence)}</div>`).join("")}` : ""}
      `;
    };
    document.querySelectorAll("[data-ai-chip]").forEach((ch) => {
      ch.onclick = () => {
        const [q, comm, st] = ch.dataset.aiChip.split("|");
        const f = $("#ai-form");
        f.question.value = q; f.commodity.value = comm || ""; f.stage.value = st || "";
        f.dispatchEvent(new Event("submit", { cancelable: true, bubbles: true }));
      };
    });
  }

  // ── VIEW 13: OFFLINE FIELD SYNC ─────────────────────────────────────────────
  async function renderOffline() {
    let conflicts = [];
    let liveComms = [];
    let liveGeos = [];
    try {
      [conflicts, liveComms, liveGeos] = await Promise.all([
        api("/api/sync/conflicts"),
        api("/api/commodities").catch(() => []),
        api("/api/geographies").catch(() => []),
      ]);
      if (liveComms.length) localStorage.setItem("av_cached_comms", JSON.stringify(liveComms));
      if (liveGeos.length) localStorage.setItem("av_cached_geos", JSON.stringify(liveGeos));
    } catch (_) {
      liveComms = JSON.parse(localStorage.getItem("av_cached_comms") || "[]");
      liveGeos = JSON.parse(localStorage.getItem("av_cached_geos") || "[]");
    }
    $("#app-root").innerHTML = `
      ${STATE.user.role === "field_officer" ? roleBannerHtml(`<button class="btn-on-dark-solid" onclick="window._nav('losses')">Record Field Loss →</button><button class="btn-on-dark" onclick="window._nav('lots')">Print Batch QR →</button>`) : ""}
      <div class="page-head">
        <div><h1>Offline Field Mode &amp; Sync</h1><p>Keep working in rural areas with no mobile signal — records save safely on this device and merge without overwriting conflicting field measurements.</p></div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <button class="btn" id="btn-toggle-off">${STATE.offlineSimulated ? "Reconnect Online" : "Simulate Offline Mode"}</button>
          <button class="btn" id="btn-queue-obs">＋ Record Offline Sensor / Moisture Check</button>
          <button class="btn" id="btn-queue-loss">＋ Record Offline Crop Loss</button>
          <button class="btn primary" id="btn-sync-now">⟳ Upload Pending Queue (${STATE.offlineQueue.length})</button>
        </div>
      </div>

      <div class="panel">
        <h2>Saved on This Device — Waiting to Upload (${STATE.offlineQueue.length})</h2>
        ${STATE.offlineQueue.map((q, idx) => `<div class="card-item" style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
          <div>
            <span class="pill blue">${esc(humanLabel(q.entity_type))}</span>
            <b style="margin-left:6px">${esc(q.payload.subject || q.payload.commodity || "Field Record")}</b>
            <div class="small muted" style="margin-top:3px">${q.entity_type === "observation" ? `${esc(humanLabel(q.payload.property))}: ${q.payload.value} ${esc(q.payload.unit)} · ${esc(q.payload.location || "")}` : `${esc(humanLabel(q.payload.stage))}: ${q.payload.initial_quantity} → ${q.payload.remaining_quantity} ${esc(q.payload.unit)}`}</div>
          </div>
          <button class="btn sm danger" data-drop-q="${idx}">Remove</button>
        </div>`).join("") || `<div class="empty">No offline records waiting. Record an offline moisture check or crop loss above — records stay safely saved on this device until synced.</div>`}
      </div>

      <div class="panel">
        <h2>Conflicting Field Measurements Requiring Review (${conflicts.length})</h2>
        ${conflicts.map((c) => {
          const ex = c.existing_payload || {};
          const inc = c.incoming_payload || {};
          return `<div class="card-item">
            <div class="panel-head" style="margin-bottom:6px">
              <div><b>Conflict #${c.id}</b> · ${esc(humanLabel(c.entity_type))} #${c.existing_record_id} ${statusPill(c.resolution_status)}</div>
              <div style="display:flex;gap:6px;flex-wrap:wrap">
                ${c.resolution_status === "open" ? `
                  <button class="btn sm" data-res-cf="${c.id}" data-mode="kept_existing">Keep Existing</button>
                  <button class="btn sm primary" data-res-cf="${c.id}" data-mode="accepted_incoming">Use Incoming</button>
                  <button class="btn sm blue" data-res-cf="${c.id}" data-mode="merged_both">Keep Both</button>
                ` : `<span class="small muted">Resolved by ${esc(c.resolved_by)}</span>`}
              </div>
            </div>
            <div class="small muted">${esc(c.conflict_reason)}</div>
            <div class="conflict-diff">
              <div class="conflict-box"><b>Existing Saved Record</b><div class="small muted" style="margin-top:4px">${c.entity_type === "observation" ? `${esc(ex.subject || "")}: <b>${ex.value} ${esc(ex.unit || "")}</b>` : `${esc(ex.commodity || "")} (${esc(humanLabel(ex.stage || ""))}): <b>${ex.initial_quantity} → ${ex.remaining_quantity} ${esc(ex.unit || "")}</b>`}</div></div>
              <div class="conflict-box"><b>Incoming Device Record</b><div class="small muted" style="margin-top:4px">${c.entity_type === "observation" ? `${esc(inc.subject || "")}: <b>${inc.value} ${esc(inc.unit || "")}</b>` : `${esc(inc.commodity || "")} (${esc(humanLabel(inc.stage || ""))}): <b>${inc.initial_quantity} → ${inc.remaining_quantity} ${esc(inc.unit || "")}</b>`}</div></div>
            </div>
          </div>`;
        }).join("") || `<div class="empty">No conflicting field measurements detected.</div>`}
      </div>
    `;
    $("#btn-toggle-off").onclick = () => { STATE.offlineSimulated = !STATE.offlineSimulated; updateAppChrome(); renderOffline(); };
    $("#btn-queue-obs").onclick = () => {
      openModal("Record Offline Moisture / Sensor Check", `<form id="off-obs-form" class="form-grid">
        <label class="full">Batch / Storage Unit Checked *<input name="subject" required placeholder="e.g., Silo Bay 3 — Bag Batch #12" /></label>
        <label>Property Measured<select name="property"><option value="moisture_content">Grain Moisture (%)</option><option value="temperature">Temperature (°C)</option><option value="relative_humidity">Relative Humidity (%)</option><option value="aflatoxin_ppb">Aflatoxin (ppb)</option></select></label>
        <label>Measured Value *<input name="value" type="number" step="any" required placeholder="12.6" /></label>
        <label>Unit<input name="unit" value="%" required /></label>
        <label>Location / Hub<input name="location" list="off-geo-list" placeholder="Collection centre or warehouse" /></label>
        <datalist id="off-geo-list">${liveGeos.map((g) => `<option value="${esc(g.region || g.country)} (${esc(g.country)})"></option>`).join("")}</datalist>
        <div class="full actions"><button class="btn primary" type="submit">Save to Device Queue</button></div>
      </form>`);
      $("#off-obs-form").onsubmit = (e) => {
        e.preventDefault();
        const d = Object.fromEntries(new FormData(e.target).entries());
        STATE.offlineQueue.push({
          client_uuid: `field-obs-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
          entity_type: "observation",
          client_timestamp: new Date().toISOString(),
          payload: { subject: d.subject, property: d.property, value: Number(d.value), unit: d.unit, method: "manual", location: d.location || "" },
        });
        saveQueue(); closeModal(); toast("Field reading saved locally to device queue"); renderOffline();
      };
    };
    $("#btn-queue-loss").onclick = () => {
      openModal("Record Offline Crop Loss Assessment", `<form id="off-loss-form" class="form-grid">
        <label>Crop / Commodity *<input name="commodity" list="off-comm-list" required placeholder="Select or enter crop" /></label>
        <datalist id="off-comm-list">${liveComms.map((c) => `<option value="${esc(c.name)}"></option>`).join("")}</datalist>
        <label>Value-Chain Stage<select name="stage"><option value="harvest">Harvest</option><option value="drying">Drying</option><option value="storage" selected>Storage</option><option value="transport">Transport</option><option value="sorting_grading">Sorting &amp; Grading</option><option value="wholesale">Wholesale</option></select></label>
        <label>Country *<input name="country" required placeholder="e.g., Kenya" /></label>
        <label>Region / Hub<input name="region" placeholder="e.g., Nakuru" /></label>
        <label>Starting Weight *<input name="initial_quantity" type="number" step="any" required placeholder="1000" /></label>
        <label>Remaining Good Weight *<input name="remaining_quantity" type="number" step="any" required placeholder="920" /></label>
        <label>Unit<select name="unit"><option value="kg">kg</option><option value="tonnes">tonnes</option></select></label>
        <label>Est. Value Lost (USD)<input name="estimated_value_loss" type="number" step="any" placeholder="0" /></label>
        <label class="full">Observed Cause<input name="cause" placeholder="e.g., Late rain during sun-drying or pest damage" /></label>
        <div class="full actions"><button class="btn primary" type="submit">Save to Device Queue</button></div>
      </form>`);
      $("#off-loss-form").onsubmit = (e) => {
        e.preventDefault();
        const d = Object.fromEntries(new FormData(e.target).entries());
        STATE.offlineQueue.push({
          client_uuid: `field-loss-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
          entity_type: "loss_assessment",
          client_timestamp: new Date().toISOString(),
          payload: {
            commodity: d.commodity,
            stage: d.stage,
            country: d.country,
            region: d.region || "",
            initial_quantity: Number(d.initial_quantity),
            remaining_quantity: Number(d.remaining_quantity),
            unit: d.unit || "kg",
            estimated_value_loss: d.estimated_value_loss ? Number(d.estimated_value_loss) : 0,
            currency: "USD",
            cause: d.cause || "",
            provenance_class: "direct_measurement",
          },
        });
        saveQueue(); closeModal(); toast("Crop loss saved locally to device queue"); renderOffline();
      };
    };
    document.querySelectorAll("[data-drop-q]").forEach((b) => {
      b.onclick = () => {
        STATE.offlineQueue.splice(Number(b.dataset.dropQ), 1);
        saveQueue(); renderOffline();
      };
    });
    $("#btn-sync-now").onclick = async () => {
      if (!STATE.offlineQueue.length) { toast("Queue is already empty"); return; }
      try {
        const res = await api("/api/sync/batch", { method: "POST", body: JSON.stringify({ device_id: `field-device-${STATE.user.id}`, operations: STATE.offlineQueue }) });
        STATE.offlineQueue = [];
        saveQueue();
        toast(`Sync complete! Saved: ${res.applied_count}, Duplicates skipped: ${res.duplicate_count}, Conflicts flagged: ${res.conflict_count}`);
        refreshBadges(); renderOffline();
      } catch (err) { toast(err.message, "error"); }
    };
    document.querySelectorAll("[data-res-cf]").forEach((b) => {
      b.onclick = async () => {
        await api(`/api/sync/conflicts/${b.dataset.resCf}/resolve`, {
          method: "POST",
          body: JSON.stringify({ resolution: b.dataset.mode, notes: `Resolved by ${STATE.user.id}` }),
        });
        toast(`Conflict #${b.dataset.resCf} resolved (${humanLabel(b.dataset.mode)})`);
        renderOffline(); refreshBadges();
      };
    });
  }

  // ── VIEW 14: ORGANISATION, TEAM, INTEGRATIONS, BACKUPS & ACTIVITY LOG ───────
  async function renderGovernance() {
    const [orgs, users, roles, audit, outbox, webhooks, backups] = await Promise.all([
      api("/api/organisations"),
      api("/api/users"),
      api("/api/auth/roles"),
      api("/api/audit?limit=40"),
      api("/api/outbox?limit=30"),
      api("/api/webhooks"),
      api("/api/admin/backups"),
    ]);
    const tab = STATE.subTabs.governance || "orgs";

    $("#app-root").innerHTML = `
      <div class="page-head">
        <div><h1>Organisation, Team &amp; Platform Administration</h1><p>Manage partner organisations, team member access roles, external partner alerts, live verified data backups, and the complete activity log.</p></div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <button class="btn" id="btn-run-backup">💾 Create Live Backup</button>
          <button class="btn" id="btn-proc-outbox">⚡ Send Queued Alerts</button>
          <button class="btn" id="btn-new-wh">＋ Add Partner Alert</button>
          <button class="btn" id="btn-new-user">＋ Add Team Member</button>
          <button class="btn primary" id="btn-new-org">＋ Add Organisation</button>
        </div>
      </div>

      <div class="seg-tabs">
        <button class="${tab === "orgs" ? "active" : ""}" data-gov-tab="orgs">Organisations &amp; Team (${orgs.length} / ${users.length})</button>
        <button class="${tab === "webhooks" ? "active" : ""}" data-gov-tab="webhooks">Partner Alerts &amp; Queue (${webhooks.length})</button>
        <button class="${tab === "backups" ? "active" : ""}" data-gov-tab="backups">Live Data Backups (${backups.length})</button>
        <button class="${tab === "audit" ? "active" : ""}" data-gov-tab="audit">Activity Log (${audit.length})</button>
      </div>

      ${tab === "orgs" ? `
        <div class="panel">
          <div class="panel-head"><h2>Team Members &amp; Access Roles (${users.length})</h2></div>
          <div class="table-wrap"><table>
            <thead><tr><th>Name &amp; Email</th><th>Organisation</th><th>Role</th><th>Status</th><th>Action</th></tr></thead>
            <tbody>${users.map((u) => `<tr>
              <td><b>${esc(u.full_name)}</b><div class="small muted">${esc(u.email)}</div></td>
              <td class="small">${esc(u.organisation_name || "Independent")}</td>
              <td>${statusPill(u.role)}</td>
              <td>${u.active ? `<span class="pill">Active</span>` : `<span class="pill red">Deactivated</span>`}</td>
              <td><button class="btn sm" data-edit-user="${u.id}">Edit Role / Status</button></td>
            </tr>`).join("")}</tbody>
          </table></div>
        </div>
        <div class="grid-2">
          <div class="panel">
            <h2>Partner Organisations (${orgs.length})</h2>
            <div class="table-wrap"><table>
              <thead><tr><th>Organisation</th><th>Type</th><th>Location</th><th>Treasury ID</th></tr></thead>
              <tbody>${orgs.map((o) => `<tr><td><b>${esc(o.name)}</b></td><td>${statusPill(o.org_type)}</td><td class="small">${esc(o.region ? `${o.region}, ${o.country}` : o.country)}</td><td class="mono small">${shortHash(o.stellar_treasury_address)}</td></tr>`).join("")}</tbody>
            </table></div>
          </div>
          <div class="panel">
            <h2>Role Capabilities Overview</h2>
            <div class="table-wrap"><table>
              <thead><tr><th>Role</th><th>Allowed Responsibilities</th></tr></thead>
              <tbody>${Object.entries(roles.matrix).map(([r, perms]) => `<tr><td><b>${esc(humanLabel(r))}</b></td><td class="small">${esc(perms.map(humanLabel).join(" · "))}</td></tr>`).join("")}</tbody>
            </table></div>
          </div>
        </div>
      ` : tab === "webhooks" ? `
        <div class="panel">
          <h2>External Partner Notification Endpoints (${webhooks.length})</h2>
          <div class="table-wrap"><table>
            <thead><tr><th>Integration Name &amp; Endpoint</th><th>Subscribed Events</th><th>Deliveries</th><th>Action</th></tr></thead>
            <tbody>${webhooks.map((w) => `<tr><td><b>${esc(w.name)}</b><div class="mono small muted">${esc(w.target_url)}</div></td><td class="small">${esc((w.event_types || []).join(", "))}</td><td>${w.delivery_count}</td><td><button class="btn sm danger" data-del-wh="${w.id}">Remove</button></td></tr>`).join("") || `<tr><td colspan="4" class="empty">No external partner alerts configured yet.</td></tr>`}</tbody>
          </table></div>
        </div>
        <div class="panel">
          <h2>Outbound Notification Queue (Latest 30)</h2>
          <div class="table-wrap"><table>
            <thead><tr><th>ID</th><th>Event</th><th>Record</th><th>Status</th><th>Attempts</th><th>Created</th></tr></thead>
            <tbody>${outbox.map((e) => `<tr><td>#${e.id}</td><td class="small"><b>${esc(humanLabel(e.event_type.replaceAll(".", "_")))}</b></td><td>${esc(humanLabel(e.aggregate_type))} #${e.aggregate_id ?? ""}</td><td>${statusPill(e.status)}</td><td>${e.attempts}</td><td class="small">${fmtDate(e.created_at)}</td></tr>`).join("")}</tbody>
          </table></div>
        </div>
      ` : tab === "backups" ? `
        <div class="panel">
          <h2>Verified Live Data Backups (${backups.length})</h2>
          <div class="table-wrap"><table>
            <thead><tr><th>Snapshot File</th><th>Size</th><th>Integrity Check</th><th>Verification Fingerprint</th></tr></thead>
            <tbody>${backups.map((b) => `<tr><td class="mono small">${esc(b.filename)}</td><td class="small">${fmtNum(b.size_bytes / 1024, 1)} KB</td><td>${statusPill(b.integrity_check)}</td><td class="mono small">${shortHash(b.sha256_digest)}${copyBtn(b.sha256_digest)}</td></tr>`).join("") || `<tr><td colspan="4" class="empty">Click "Create Live Backup" above to capture an integrity-verified snapshot of all records.</td></tr>`}</tbody>
          </table></div>
        </div>
      ` : `
        <div class="panel">
          <h2>Append-Only Activity Log (Latest 40)</h2>
          <div class="table-wrap"><table>
            <thead><tr><th>ID</th><th>Actor</th><th>Action</th><th>Record</th><th>Summary</th><th>Timestamp</th></tr></thead>
            <tbody>${audit.map((a) => `<tr><td>#${a.id}</td><td class="small">${esc(a.actor)}</td><td>${statusPill(a.action)}</td><td>${esc(humanLabel(a.entity_type))} #${a.entity_id ?? ""}</td><td class="small muted">${esc(JSON.stringify(a.detail)).slice(0, 110)}</td><td class="small">${fmtDate(a.created_at)}</td></tr>`).join("")}</tbody>
          </table></div>
        </div>
      `}
    `;

    document.querySelectorAll("[data-gov-tab]").forEach((b) => {
      b.onclick = () => { STATE.subTabs.governance = b.dataset.govTab; renderGovernance(); };
    });
    document.querySelectorAll("[data-edit-user]").forEach((b) => {
      b.onclick = () => {
        const usr = users.find((x) => x.id === Number(b.dataset.editUser));
        openModal(`Edit Team Member — ${usr.full_name}`, `<form id="edit-usr-form" class="form-grid">
          <label class="full">Full Name<input name="full_name" value="${esc(usr.full_name)}" required /></label>
          <label>Role<select name="role">${["admin","reviewer","funder","project_manager","analyst","field_officer","viewer"].map((r) => `<option value="${r}" ${usr.role === r ? "selected" : ""}>${esc(humanLabel(r))}</option>`).join("")}</select></label>
          <label>Organisation<select name="org_id"><option value="">Independent</option>${orgs.map((o) => `<option value="${o.id}" ${usr.org_id === o.id ? "selected" : ""}>${esc(o.name)}</option>`).join("")}</select></label>
          <label class="full">Account Status<select name="active"><option value="true" ${usr.active ? "selected" : ""}>Active</option><option value="false" ${!usr.active ? "selected" : ""}>Deactivated</option></select></label>
          <div class="full actions"><button class="btn primary" type="submit">Save Changes</button></div>
        </form>`);
        $("#edit-usr-form").onsubmit = async (e) => {
          e.preventDefault();
          try {
            const d = Object.fromEntries(new FormData(e.target).entries());
            d.org_id = d.org_id === "" ? null : Number(d.org_id);
            d.active = d.active === "true";
            await api(`/api/users/${usr.id}`, { method: "PATCH", body: JSON.stringify(d) });
            closeModal(); toast("Team member updated"); renderGovernance();
          } catch (err) { toast(err.message, "error"); }
        };
      };
    });
    $("#btn-new-user").onclick = () => {
      openModal("Add Team Member", `<form id="new-usr-form" class="form-grid">
        <label class="full">Full Name *<input name="full_name" required placeholder="e.g., Mary Akinyi" /></label>
        <label class="full">Work Email *<input name="email" type="email" required placeholder="mary@cooperative.org" /></label>
        <label class="full">Temporary Password (min 8 chars) *<input name="password" type="password" required minlength="8" placeholder="Assign initial password" /></label>
        <label>Role<select name="role">${["project_manager","field_officer","analyst","reviewer","funder","viewer","admin"].map((r) => `<option value="${r}">${esc(humanLabel(r))}</option>`).join("")}</select></label>
        <label>Organisation<select name="org_id"><option value="">Independent</option>${orgs.map((o) => `<option value="${o.id}">${esc(o.name)}</option>`).join("")}</select></label>
        <div class="full actions"><button class="btn primary" type="submit">Create Member Account</button></div>
      </form>`);
      $("#new-usr-form").onsubmit = async (e) => {
        e.preventDefault();
        try {
          const d = Object.fromEntries(new FormData(e.target).entries());
          d.org_id = d.org_id === "" ? null : Number(d.org_id);
          await api("/api/auth/register", { method: "POST", body: JSON.stringify(d) });
          closeModal(); toast("Team member added"); STATE.subTabs.governance = "orgs"; renderGovernance();
        } catch (err) { toast(err.message, "error"); }
      };
    };
    $("#btn-run-backup").onclick = async () => {
      try {
        const res = await api("/api/admin/backups", { method: "POST" });
        toast(`Backup ${res.filename} created (${humanLabel(res.integrity_check)})`);
        STATE.subTabs.governance = "backups";
        renderGovernance();
      } catch (err) { toast(err.message, "error"); }
    };
    $("#btn-proc-outbox").onclick = async () => {
      const res = await api("/api/outbox/process", { method: "POST" });
      toast(`Processed ${res.processed_events} queued events (${res.matched_webhook_deliveries} partner alerts matched)`);
      STATE.subTabs.governance = "webhooks";
      renderGovernance();
    };
    $("#btn-new-wh").onclick = () => {
      openModal("Add Partner Notification Endpoint", `<form id="wh-form" class="form-grid">
        <label>Partner / Integration Name *<input name="name" required placeholder="Cooperative ERP Sync" /></label>
        <label>Destination URL (HTTPS) *<input name="target_url" required placeholder="https://your-partner-system.org/webhooks/agriverity" /></label>
        <label class="full">Events to Deliver (comma-separated, or *)<input name="event_types" value="milestone.released,verification.approved,observation.flagged" /></label>
        <div class="full actions"><button class="btn primary" type="submit">Create Alert Endpoint</button></div>
      </form>`);
      $("#wh-form").onsubmit = async (e) => {
        e.preventDefault();
        try {
          const d = Object.fromEntries(new FormData(e.target).entries());
          d.event_types = d.event_types.split(",").map((x) => x.trim()).filter(Boolean);
          const res = await api("/api/webhooks", { method: "POST", body: JSON.stringify(d) });
          openModal("Partner Alert Created — Save Signing Key", `<div class="notice success"><b>Verification Secret (shown once):</b><div class="mono" style="margin-top:6px">${esc(res.signing_secret)}</div></div>`);
          STATE.subTabs.governance = "webhooks";
          renderGovernance();
        } catch (err) { toast(err.message, "error"); }
      };
    };
    document.querySelectorAll("[data-del-wh]").forEach((b) => {
      b.onclick = async () => {
        await api(`/api/webhooks/${b.dataset.delWh}`, { method: "DELETE" });
        toast("Partner alert removed"); renderGovernance();
      };
    });
    $("#btn-new-org").onclick = () => {
      openModal("Register Partner Organisation", `<form id="org-form" class="form-grid">
        <label>Organisation Name *<input name="name" required /></label>
        <label>Type<select name="org_type">${["cooperative","ngo","research_institute","funder","verifier","food_processor","storage_operator","logistics","government","insurer"].map((t) => `<option value="${t}">${esc(humanLabel(t))}</option>`).join("")}</select></label>
        <label>Country<input name="country" placeholder="Kenya" /></label>
        <label>Region<input name="region" /></label>
        <label class="full">Treasury Settlement Account ID (Optional)<input name="stellar_treasury_address" /></label>
        <div class="full actions"><button class="btn primary" type="submit">Register Organisation</button></div>
      </form>`);
      $("#org-form").onsubmit = async (e) => {
        e.preventDefault();
        try {
          await api("/api/organisations", { method: "POST", body: JSON.stringify(Object.fromEntries(new FormData(e.target).entries())) });
          closeModal(); toast("Organisation registered"); renderGovernance();
        } catch (err) { toast(err.message, "error"); }
      };
    };
  }

  const VIEW_HANDLERS = {
    overview: renderOverview,
    evidence: renderEvidence,
    losses: renderLosses,
    interventions: renderInterventions,
    projects: renderProjects,
    lots: renderLots,
    observations: renderObservations,
    catalog: renderCatalog,
    evaluations: renderEvaluations,
    verifications: renderVerifications,
    finance: renderFinance,
    stellar: renderStellarHub,
    ai: renderAiAssistant,
    offline: renderOffline,
    governance: renderGovernance,
  };

  async function navigate(view) {
    if (STATE.mode !== "app") return;
    const cfg = roleCfg();
    if (!cfg.views.includes(view)) {
      toast(`That module is outside the "${cfg.title}" workspace scope.`, "error");
      return;
    }
    STATE.view = view;
    document.querySelectorAll("[data-nav]").forEach((b) => b.classList.toggle("active", b.dataset.nav === view));
    const meta = NAV_CATALOG.find((x) => x.id === view);
    const titleEl = $("#topbar-title");
    if (titleEl && meta) titleEl.textContent = meta.label;
    const root = $("#app-root");
    if (root) root.innerHTML = `<div class="skeleton"></div>`;
    try {
      await VIEW_HANDLERS[view]();
    } catch (err) {
      if (STATE.mode === "app" && $("#app-root")) {
        $("#app-root").innerHTML = `<div class="panel"><div class="notice danger">Error loading view: ${esc(err.message)}</div></div>`;
      }
    }
  }
  window._nav = navigate;

  // Global keyboard shortcuts (Cmd/Ctrl+K in authenticated workspace; Esc closes modals)
  document.addEventListener("keydown", (e) => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k" && STATE.mode === "app") {
      e.preventDefault();
      openCommandSearchModal();
    }
    if (e.key === "Escape") closeModal();
  });
  window.addEventListener("online", updateAppChrome);
  window.addEventListener("offline", updateAppChrome);

  // ── BOOTSTRAP: VERIFY JWT SESSION OR SHOW PUBLIC PORTAL ─────────────────────
  async function boot() {
    applyTheme(STATE.theme);
    const hash = (window.location.hash || "").replace(/^#/, "").toLowerCase();
    if (STATE.token) {
      try {
        const me = await api("/api/auth/me", { noRedirectOn401: true });
        if (me && me.authenticated) {
          STATE.user = me;
          enterAuthenticatedWorkspace((ROLE_CONFIG[me.role] || ROLE_CONFIG.viewer).defaultView);
          return;
        }
      } catch (_) {}
      STATE.token = "";
      localStorage.removeItem("av_jwt");
    }
    if (hash === "signin" || hash === "login") {
      renderAuthScreen("login");
      return;
    }
    if (hash === "signup" || hash === "register") {
      renderAuthScreen("register");
      return;
    }
    if (hash === "evidence") { enterPublicPortal("public-evidence"); return; }
    if (hash === "contracts" || hash === "stellar") { enterPublicPortal("stellar-proof"); return; }
    if (hash === "verify") { enterPublicPortal("verify"); return; }
    enterPublicPortal("home");
  }

  boot();
})();
