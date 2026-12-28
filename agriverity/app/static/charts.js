/* AgriVerity Offline-Capable Theme-Aware SVG Visualization & Harvest Batch Passport Engine */
window.AVCharts = (() => {
  const esc = (v) =>
    String(v ?? "").replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[c]);

  const humanStage = (s) =>
    String(s || "")
      .replaceAll("_", " ")
      .replace(/\b\w/g, (m) => m.toUpperCase());

  function svgStageLossChart(hotspots) {
    if (!hotspots || !hotspots.length) return `<div class="empty">No crop loss records available to chart yet.</div>`;
    const w = 640, rowH = 44, padL = 142, padR = 75, padT = 16;
    const h = padT + hotspots.length * rowH + 24;
    const maxPct = Math.max(25, ...hotspots.map((s) => Number(s.avg_physical_loss_pct || 0)));
    const barW = w - padL - padR;

    const grid = [0, 0.25, 0.5, 0.75, 1].map((t) => {
      const x = padL + t * barW;
      const lbl = Math.round(t * maxPct);
      return `<line x1="${x}" y1="${padT}" x2="${x}" y2="${h - 22}" stroke="var(--line)" stroke-dasharray="3,3" />
              <text x="${x}" y="${h - 6}" text-anchor="middle" font-size="10.5" fill="var(--muted)">${lbl}%</text>`;
    }).join("");

    const rows = hotspots.map((s, i) => {
      const y = padT + i * rowH + 5;
      const pct = Number(s.avg_physical_loss_pct || 0);
      const bw = Math.max(6, (pct / maxPct) * barW);
      const fill = pct >= 18 ? "#d6454b" : pct >= 10 ? "#d99220" : "#1e8453";
      return `
        <text x="${padL - 10}" y="${y + 15}" text-anchor="end" font-size="12" font-weight="650" fill="var(--ink)">${esc(humanStage(s.stage))}</text>
        <rect x="${padL}" y="${y + 2}" width="${barW}" height="18" rx="6" fill="var(--panel-alt)" stroke="var(--line)" />
        <rect x="${padL}" y="${y + 2}" width="${bw.toFixed(1)}" height="18" rx="6" fill="${fill}" />
        <text x="${padL + bw + 8}" y="${y + 15}" font-size="12" font-weight="750" fill="var(--ink)">${pct}%</text>
        <text x="${padL}" y="${y + 34}" font-size="10.5" fill="var(--muted)">${Number(s.total_physical_loss_kg || 0).toLocaleString()} kg lost · $${Number(s.total_estimated_value_loss || 0).toLocaleString()} value impact · ${s.quality_downgrade_count || 0} quality downgrade${s.quality_downgrade_count === 1 ? "" : "s"}</text>
      `;
    }).join("");

    return `<svg viewBox="0 0 ${w} ${h}" style="width:100%;height:auto;display:block" role="img" aria-label="Harvest-to-market stage loss chart">${grid}${rows}</svg>`;
  }

  function svgDonutChart(segments, centerTitle, centerSub) {
    const total = segments.reduce((a, s) => a + Math.max(0, Number(s.value || 0)), 0);
    const size = 180, cx = 90, cy = 90, r = 64, circ = 2 * Math.PI * r;
    let offset = 0;
    const arcs = total > 0
      ? segments.filter((s) => Number(s.value) > 0).map((s) => {
          const frac = Number(s.value) / total;
          const dash = frac * circ;
          const el = `<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${s.color}" stroke-width="22"
            stroke-dasharray="${dash.toFixed(2)} ${(circ - dash).toFixed(2)}"
            stroke-dashoffset="${(-offset).toFixed(2)}" transform="rotate(-90 ${cx} ${cy})" />`;
          offset += dash;
          return el;
        }).join("")
      : `<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="var(--line)" stroke-width="22" />`;

    const legend = segments.map((s) => `
      <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;font-size:12.5px;padding:5px 0;border-bottom:1px solid var(--line)">
        <span style="display:flex;align-items:center;gap:8px;color:var(--ink-soft)">
          <span style="width:10px;height:10px;border-radius:3px;background:${s.color};display:inline-block;flex-shrink:0"></span>
          ${esc(s.label)}
        </span>
        <b>${esc(s.display ?? s.value)}</b>
      </div>`).join("");

    return `<div style="display:flex;align-items:center;gap:22px;flex-wrap:wrap">
      <svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" role="img" aria-label="${esc(centerTitle)}">
        ${arcs}
        <text x="${cx}" y="${cy - 2}" text-anchor="middle" font-size="16" font-weight="800" fill="var(--ink)">${esc(centerTitle)}</text>
        <text x="${cx}" y="${cy + 15}" text-anchor="middle" font-size="10.5" fill="var(--muted)">${esc(centerSub)}</text>
      </svg>
      <div style="flex:1;min-width:180px">${legend}</div>
    </div>`;
  }

  function svgDidChart(ev) {
    const w = 450, h = 172, padL = 46, padR = 36, padT = 22, padB = 30;
    const vals = [ev.baseline_value, ev.followup_value];
    if (ev.control_baseline_value != null && ev.control_followup_value != null) {
      vals.push(ev.control_baseline_value, ev.control_followup_value);
    }
    const maxV = Math.max(10, ...vals.map(Number)) * 1.18;
    const x0 = padL + 46, x1 = w - padR - 56;
    const yOf = (v) => padT + (1 - Number(v) / maxV) * (h - padT - padB);

    let controlSvg = "";
    if (ev.control_baseline_value != null && ev.control_followup_value != null) {
      const cy0 = yOf(ev.control_baseline_value), cy1 = yOf(ev.control_followup_value);
      controlSvg = `
        <line x1="${x0}" y1="${cy0}" x2="${x1}" y2="${cy1}" stroke="var(--muted)" stroke-width="2.5" stroke-dasharray="6,4" />
        <circle cx="${x0}" cy="${cy0}" r="5" fill="var(--muted)" />
        <circle cx="${x1}" cy="${cy1}" r="5" fill="var(--muted)" />
        <text x="${x1 + 9}" y="${cy1 + 4}" font-size="11" fill="var(--muted)">Comparison ${ev.control_followup_value}${esc(ev.unit)}</text>
      `;
    }
    const ty0 = yOf(ev.baseline_value), ty1 = yOf(ev.followup_value);

    return `<svg viewBox="0 0 ${w} ${h}" style="width:100%;max-width:460px;height:auto;display:block;background:var(--panel-alt);border:1px solid var(--line);border-radius:10px" role="img" aria-label="Before and after harvest loss chart">
      <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${h - padB}" stroke="var(--line-strong)" />
      <line x1="${padL}" y1="${h - padB}" x2="${w - padR}" y2="${h - padB}" stroke="var(--line-strong)" />
      <text x="${x0}" y="${h - 10}" text-anchor="middle" font-size="11" fill="var(--muted)">Before</text>
      <text x="${x1}" y="${h - 10}" text-anchor="middle" font-size="11" fill="var(--muted)">After</text>
      ${controlSvg}
      <line x1="${x0}" y1="${ty0}" x2="${x1}" y2="${ty1}" stroke="var(--green)" stroke-width="3.2" />
      <circle cx="${x0}" cy="${ty0}" r="5.5" fill="var(--green)" />
      <circle cx="${x1}" cy="${ty1}" r="5.5" fill="var(--green)" />
      <text x="${x0 - 8}" y="${ty0 - 8}" text-anchor="end" font-size="11" font-weight="700" fill="var(--green)">${ev.baseline_value}${esc(ev.unit)}</text>
      <text x="${x1 + 9}" y="${ty1 + 4}" font-size="11" font-weight="700" fill="var(--green)">Programme ${ev.followup_value}${esc(ev.unit)}</text>
    </svg>`;
  }

  function svgStageHeatmap(stageCoverage) {
    const entries = Object.entries(stageCoverage || {});
    if (!entries.length) return "";
    return `<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(135px,1fr));gap:8px">
      ${entries.map(([st, cnt]) => {
        return `<div style="background:${cnt === 0 ? "var(--amber-soft)" : "var(--green-soft)"};border:1px solid ${cnt === 0 ? "rgba(150,93,14,0.28)" : "rgba(22,101,63,0.28)"};border-radius:9px;padding:9px 11px;color:${cnt === 0 ? "var(--amber)" : "var(--green)"}">
          <div style="font-size:11.5px;font-weight:750">${esc(humanStage(st))}</div>
          <div style="font-size:11.5px;margin-top:2px;opacity:0.9">${cnt === 0 ? "Needs Research" : `${cnt} cited stud${cnt > 1 ? "ies" : "y"}`}</div>
        </div>`;
      }).join("")}
    </div>`;
  }

  function svgLotQrCard(lot) {
    const seedStr = lot.qr_payload || lot.code || "AGRIVERITY";
    let fingerprint = "";
    try {
      fingerprint = JSON.parse(lot.qr_payload || "{}").fingerprint || "";
    } catch (_) {}
    let h = 2166136261;
    for (let i = 0; i < seedStr.length; i++) {
      h ^= seedStr.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    const n = 21, cell = 7, pad = 14, size = n * cell + pad * 2;
    const isFinder = (r, c) =>
      (r < 7 && c < 7) || (r < 7 && c >= n - 7) || (r >= n - 7 && c < 7);
    const drawFinder = (r0, c0) => {
      const x = pad + c0 * cell, y = pad + r0 * cell;
      return `<rect x="${x}" y="${y}" width="${7 * cell}" height="${7 * cell}" fill="#11221a"/>
              <rect x="${x + cell}" y="${y + cell}" width="${5 * cell}" height="${5 * cell}" fill="#fff"/>
              <rect x="${x + 2 * cell}" y="${y + 2 * cell}" width="${3 * cell}" height="${3 * cell}" fill="#16653f"/>`;
    };
    let mods = drawFinder(0, 0) + drawFinder(0, n - 7) + drawFinder(n - 7, 0);
    let state = h >>> 0;
    for (let r = 0; r < n; r++) {
      for (let c = 0; c < n; c++) {
        if (isFinder(r, c)) continue;
        state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
        if ((state >>> 28) & 1) {
          mods += `<rect x="${pad + c * cell}" y="${pad + r * cell}" width="${cell}" height="${cell}" fill="#11221a"/>`;
        }
      }
    }
    return `<div style="display:flex;gap:18px;align-items:center;flex-wrap:wrap;border:1px solid var(--line);border-radius:12px;padding:18px;background:var(--panel-alt)">
      <svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" style="background:#fff;border:1px solid #d4dfd5;border-radius:9px;flex-shrink:0">${mods}</svg>
      <div style="flex:1;min-width:220px">
        <div class="pill" style="margin-bottom:8px">AgriVerity Harvest Batch Passport</div>
        <h3 style="margin:0 0 6px;font-size:18px">${esc(lot.code)}</h3>
        <div class="small"><b>Crop &amp; Variety:</b> ${esc(lot.commodity)} ${esc(lot.variety || "")} · <b>Grade:</b> ${esc(lot.quality_grade)}</div>
        <div class="small"><b>Current Weight:</b> ${Number(lot.current_quantity).toLocaleString()} / ${Number(lot.quantity).toLocaleString()} ${esc(lot.unit)}</div>
        <div class="small"><b>Origin Hub:</b> ${esc(lot.origin || "—")}</div>
        <div class="small"><b>Current Location:</b> ${esc(lot.current_location || "—")} (${esc(lot.owner || "—")})</div>
        ${fingerprint ? `<div class="small muted" style="margin-top:8px">Verification Tag: <span class="mono">${esc(fingerprint.toUpperCase())}</span></div>` : ""}
      </div>
    </div>`;
  }

  return { svgStageLossChart, svgDonutChart, svgDidChart, svgStageHeatmap, svgLotQrCard };
})();
