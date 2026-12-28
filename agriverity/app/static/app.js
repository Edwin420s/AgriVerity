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

})();
