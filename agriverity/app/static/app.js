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

  const CROP_PRESETS = [
    {
      id: "maize",
      label: "Maize · Hermetic Storage",
      baselineLossPct: 18.5,
      reducedLossPct: 7.2,
      pricePerKg: 0.42,
      co2Factor: 0.5,
      source: "Ceres2030 & APHLIS published studies (requires drying grain to <=13.0% moisture before sealing).",
    },
    {
      id: "potatoes",
      label: "Irish Potatoes · Rigid Crates",
      baselineLossPct: 22.0,
      reducedLossPct: 11.4,
      pricePerKg: 0.38,
      co2Factor: 0.35,
      source: "IFPRI 2025 Kenya potato value-chain findings (cuts transport skin abrasion and soft rot).",
    },
    {
      id: "tomatoes",
      label: "Tomatoes · Cool Chambers",
      baselineLossPct: 24.0,
      reducedLossPct: 13.5,
      pricePerKg: 0.65,
      co2Factor: 0.45,
      source: "FAO post-harvest horticulture trials (best suited to dry/semi-arid hubs; limited cooling in very humid zones).",
    },
    {
      id: "beans",
      label: "Dry Beans · Solar Dryer + Bags",
      baselineLossPct: 15.0,
      reducedLossPct: 5.5,
      pricePerKg: 0.88,
      co2Factor: 0.55,
      source: "Ceres2030 legume storage evidence (prevents bruchid damage without chemical fumigants).",
    },
  ];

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
      if (triggerBtn) { triggerBtn.disabled = false; triggerBtn.textContent = "Launch Demo →"; }
      toast(err.message, "error");
      renderAuthScreen("login");
    }
  }

  function renderPublicHome() {
    const d = STATE.publicData;
    const c = d.counts;
    const escSum = d.escrow_summary || {};
    const sampleDigest = (d.public_commitments[0] && d.public_commitments[0].digest) || "";
    const sampleReceipt = "620dc45f12b1e3bf8fafef89647a875152af46654aff07ab627d67f892659f1a";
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
            <div style="opacity:0.78;margin-bottom:4px">Verified Pilot Outcome · Nakuru Maize Storage (18.5% → 7.2% Loss)</div>
            <div class="mono" style="margin-bottom:6px">Receipt: ${shortHash(sampleReceipt)} ${copyBtn(sampleReceipt)}</div>
            <a href="#verify" id="proof-verify-link">Verify Official Payout Receipt →</a>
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
            <div class="muted">See how field measurements turn into verified escrow payouts — and model seasonal food saved and farmer income recovered for your crop.</div>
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
            <div>
              <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
                <h3 style="margin:0;font-size:17px">Interactive Post-Harvest Savings Estimator</h3>
                <span class="pill blue">Illustrative Model</span>
              </div>
              <div class="crop-pills" id="crop-pills">
                ${CROP_PRESETS.map((p, i) => `<button type="button" class="${i === 0 ? "active" : ""}" data-crop-idx="${i}">${esc(p.label)}</button>`).join("")}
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

    // Interactive Crop Impact Estimator logic
    let activeCropIdx = 0;
    const updateEstimator = () => {
      const p = CROP_PRESETS[activeCropIdx];
      const tonnes = Number($("#roi-vol-slider").value || 50);
      const kg = tonnes * 1000;
      const deltaPct = +(p.baselineLossPct - p.reducedLossPct).toFixed(1);
      const savedKg = Math.round(kg * (deltaPct / 100));
      const revUsd = Math.round(savedKg * p.pricePerKg);
      const co2Kg = Math.round(savedKg * p.co2Factor);
      const rbfShare = deltaPct >= 10 ? 100 : deltaPct >= 4 ? Math.round(((deltaPct - 4) / 6) * 100) : 0;

      $("#roi-vol-label").textContent = `${tonnes} tonnes (${kg.toLocaleString()} kg)`;
      $("#roi-kpis").innerHTML = `
        <div class="roi-kpi"><small>Loss Reduction</small><strong>${p.baselineLossPct}% → ${p.reducedLossPct}%</strong></div>
        <div class="roi-kpi"><small>Harvest Saved</small><strong>${(savedKg / 1000).toFixed(1)} t</strong></div>
        <div class="roi-kpi"><small>Income Recovered</small><strong>$${revUsd.toLocaleString()}</strong></div>
      `;
      $("#roi-rbf-tier").innerHTML = `<b>Outcome-Verified Payout Unlock:</b> ${deltaPct} percentage-point verified reduction → <b>${rbfShare}% milestone unlock</b> · ~<b>${co2Kg.toLocaleString()} kg CO₂e</b> avoided.`;
      $("#roi-caveat").textContent = `Evidence note: ${p.source}`;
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

    $("#hero-signin").onclick = () => renderAuthScreen("login");
    $("#hero-verify").onclick = () => { STATE.publicView = "verify"; renderPublicShell(); };
    $("#proof-verify-link").onclick = (e) => { e.preventDefault(); STATE.publicView = "verify"; renderPublicShell(); };
    $("#adv-btn-contracts").onclick = () => { STATE.publicView = "stellar-proof"; renderPublicShell(); };
    $("#adv-btn-demo").onclick = () => renderAuthScreen("login");
    if ($("#pilots-open-all")) $("#pilots-open-all").onclick = () => renderAuthScreen("login");
    $("#roi-open-analyst").onclick = (e) => quickRoleSignIn("analyst", e.currentTarget);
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
    const sampleDigest = (comms[0] && comms[0].digest) || "";
    const sampleReceipt = "620dc45f12b1e3bf8fafef89647a875152af46654aff07ab627d67f892659f1a";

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

})();
