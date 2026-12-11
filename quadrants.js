/* Brighton Bengals Shot Tracker — 2027 Non-Region Quadrants (Prep -> Quadrants) */
(function (root) {
  "use strict";

  const st = {
    cls: "non6a",       // "non6a" | "5A" | "4A" | "3A2A" | "6A" | "all"
    quad: "all",        // "all" | "Leaders" | "High-Variance Bets" | "Steady Dev / Low Lift" | "Avoid / Volatile"
    preset: "all",      // "all" | "top30" | "leads"
    hideR5: true,
    zoomTR: false,
    search: "",
    sort: "top30",      // "top30" | "ev" | "rms" | "pw" | "fc" | "name"
    selected: "West Field",
    faqSearch: "",
    faqOpenAll: false,
  };

  const FAQ_ITEMS = [
    {
      q: "What do the 4 Quadrants mean?",
      tags: "quadrants leaders high-var steady dev avoid colors",
      a: "The chart plots Expected 2027 Rating Return (X-axis, cutoff +0.15 pts) against 2023–2026 Program Stability (Y-axis, cutoff 6.0 YoY RMS). Top-Right (Green · Leaders): high rating lift AND dependable program — primary outreach targets. Bottom-Right (Amber · High-Var): strong projected return, but wide year-to-year swings. Top-Left (Blue · Steady Dev): safe 97–99% wins with near-zero rating lift — good for 1–2 early confidence games. Bottom-Left (Red · Avoid): rating drag (e.g. Cyprus) or high-downside stretch risks.",
    },
    {
      q: "How do I read the 5-Character Code (e.g. 1BAB4)?",
      tags: "code shorthand tier big win downside class",
      a: "Char 1 (1–9): Overall fit tier (1 Preferred, 2 Aggressive Sweet Spot, 3 Confidence & Dev, 4 Productive Test, 5 Rating-Neutral Dev, 6 Challenging Test, 7 Elite Stretch, 8 Moderate Sacrifice, 9 Avoid). Char 2 (A–F): Big-win (+4 goal cap) rating lift. Char 3 (A–F): Calibrated win probability (A ≥ 95%, B ≥ 85%, C ≥ 70%, D ≥ 55%, E ≥ 40%, F < 40%). Char 4 (A–F): Downside loss protection (A = lowest risk). Char 5 (6–2): 2027 Draft Classification — zero weight in the score, purely a filter tag to avoid 6A playoff opponents.",
    },
    {
      q: "What is E[Δr] (Expected Rating Return)?",
      tags: "ev delta r rating return points seeding",
      a: "The probability-weighted change in Brighton's regular-season MaxPreps/Freeman rating from booking this single opponent, combining the upside of a big win (+3/+4), a narrow win (+1/+2), and the downside of an upset loss. Positive numbers (+0.25 to +0.39) actively lift Brighton's 6A seed; negative numbers (like Cyprus at -0.29) drag Brighton's rating down even when Brighton wins 8–0.",
    },
    {
      q: "What is Stability (A–F) and YoY RMS?",
      tags: "stability volatility rms consistency",
      a: "Year-over-year Root Mean Square (RMS) measures how much a school's rating bounced up and down across 2023–2026 (in rating points). Lower RMS = steadier program = higher on the chart. Grade A (≤ 2.2 RMS, 3+ yrs) is rock-solid; Grade F (> 7.5 RMS) is a roller-coaster. Note: historical stability modestly improves forecast reliability (r = +0.12), though graduation swings (±4.5–6.0 pts) can still happen in high school soccer.",
    },
    {
      q: "What do the marker shapes mean on the chart?",
      tags: "shapes triangle square circle diamond icon legend 6a 5a 4a region 5",
      a: "▲ Triangle = 2027 Draft 6A (likely playoff pool). ■ Square = 2027 Draft 5A. ● Circle = 2027 Draft 4A (and 3A/2A). ◇ Hollow Diamond (no fill) = Already in Brighton's Draft Region 5 (Alta, Hillcrest, Olympus, Park City, Skyline — 2 mandatory games each).",
    },
    {
      q: "What is 2027 Fcst and how was it built (Methodology)?",
      tags: "methodology forecast shrinkage backtest freeman maxpreps",
      a: "We archived 2023–2026 Utah statewide MaxPreps rankings (112 UHSAA schools joined by exact school UUID) and aligned prior final ratings onto the pre-playoff UHSAA selection scale (stripping post-playoff inflation). Each team's 2027 forecast is a recency-weighted multi-year blend (50/25/15/10%) shrunk toward the statewide mean. In out-of-sample backtests, this beat 1-year persistence on every holdout (2026 pre-playoff selection MAE 4.38 vs 5.27). Ratings are scored with the frozen October Freeman ridge-1 engine, which reproduced 18/18 exact 2026 6A selection seeds (0.078 MAE).",
    },
    {
      q: "What is Robust (e.g. 4/4)?",
      tags: "robust stress test brighton 9-1 8-2 7-3 6-4",
      a: "How many of 4 Brighton season-strength scenarios (9–1 breakout, 8–2 expected, 7–3 modest regression, 6–4 tough year) the opponent stays a Tier 1–3 target. A 4/4 school is a great booking whether Brighton reloads or takes a step back.",
    },
    {
      q: "How is Top 30 ranked?",
      tags: "top 30 ranking recommended",
      a: "Ranks all non-6A, non-Region-5 schools by combining fit tier (Tiers 1–4 prioritized), expected rating return E[Δr], 4-year stability (penalizing high RMS volatility), and Brighton stress-test robustness.",
    },
    {
      q: "Why 17 games (10 Region + 7 Non-Region) instead of 18?",
      tags: "17 18 games rest idaho portfolio",
      a: "Across 5,000 simulated 2027 seasons, once Brighton has 7 solid non-region games, adding an 8th game yields only +0.03 to +0.05 rating points even against a Tier 1 Leader or solid Idaho team, while adding a weak 8th game like Cyprus drops rating by -0.43 pts (-4.4% Top-4 6A odds). Keeping 17 games protects rest unless a late Idaho game serves team experience.",
    },
    {
      q: "Are 2027 classifications final?",
      tags: "uhsaa dec 17 realignment draft 6a 5a 4a",
      a: "Classifications and regions come from the official UHSAA Dec. 9 BOT Second-Consideration alignment (112/112 soccer schools matched; Brighton, Olympus, Skyline, and Maple Mountain move up to a 21-team 6A). Re-check after UHSAA's Dec. 17 finalization.",
    },
  ];

  function esc(s) {
    return String(s ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function filteredTeams(all) {
    const q = st.search.trim().toLowerCase();
    const out = all.filter((x) => {
      if (st.hideR5 && x.r5) return false;
      if (st.cls === "non6a" && x.is6a) return false;
      if (st.cls === "5A" && x.c27 !== "5A") return false;
      if (st.cls === "4A" && x.c27 !== "4A") return false;
      if (st.cls === "3A2A" && x.c27 !== "3A" && x.c27 !== "2A" && x.c27 !== "1A") return false;
      if (st.cls === "6A" && !x.is6a) return false;
      if (st.quad !== "all" && x.q !== st.quad) return false;
      if (st.preset === "top30" && !x.top30) return false;
      if (st.preset === "leads" && !x.tag) return false;
      if (q) {
        const hay = `${x.t} ${x.code} ${x.c27} ${x.r27} ${x.q} ${x.tag}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    out.sort((a, b) => {
      if (st.sort === "top30") {
        const ra = a.top30 || 999;
        const rb = b.top30 || 999;
        if (ra !== rb) return ra - rb;
        return b.ev - a.ev;
      }
      if (st.sort === "ev") return b.ev - a.ev;
      if (st.sort === "rms") return a.rms - b.rms;
      if (st.sort === "pw") return b.pw - a.pw;
      if (st.sort === "fc") return b.fc - a.fc;
      return a.t.localeCompare(b.t);
    });
    return out;
  }

  function quadColor(q) {
    if (q === "Leaders") return "#059669";
    if (q === "High-Variance Bets") return "#d97706";
    if (q === "Steady Dev / Low Lift") return "#2563eb";
    return "#b91c1c";
  }

  function quadBadgeClass(q) {
    if (q === "Leaders") return "q-badge-lead";
    if (q === "High-Variance Bets") return "q-badge-hv";
    if (q === "Steady Dev / Low Lift") return "q-badge-dev";
    return "q-badge-avoid";
  }

  function quadShort(q) {
    if (q === "Leaders") return "Leader";
    if (q === "High-Variance Bets") return "High-Var";
    if (q === "Steady Dev / Low Lift") return "Steady Dev";
    return "Avoid";
  }

  function buildPlotSvg(rows, data) {
    const W = 358;
    const H = 250;
    const padL = 34;
    const padR = 12;
    const padT = 16;
    const padB = 30;
    const iw = W - padL - padR;
    const ih = H - padT - padB;

    const xMin = st.zoomTR ? 0.14 : -0.45;
    const xMax = 0.43;
    const yMinRms = 0.4; // top
    const yMaxRms = st.zoomTR ? 6.2 : 12.5; // bottom

    const sx = (ev) => padL + (Math.max(0, Math.min(1, (ev - xMin) / (xMax - xMin)))) * iw;
    const sy = (rms) => padT + (Math.max(0, Math.min(1, (rms - yMinRms) / (yMaxRms - yMinRms)))) * ih;

    const xCutPx = sx(data.xCut);
    const yCutPx = sy(data.yCut);

    let bg = "";
    if (st.zoomTR) {
      bg = `<rect x="${padL}" y="${padT}" width="${iw}" height="${ih}" fill="#ecfdf5" stroke="#86efac"/>`;
    } else {
      bg = `
        <rect x="${padL}" y="${padT}" width="${Math.max(0, xCutPx - padL)}" height="${Math.max(0, yCutPx - padT)}" fill="#f8fafc"/>
        <rect x="${xCutPx}" y="${padT}" width="${Math.max(0, padL + iw - xCutPx)}" height="${Math.max(0, yCutPx - padT)}" fill="#ecfdf5"/>
        <rect x="${padL}" y="${yCutPx}" width="${Math.max(0, xCutPx - padL)}" height="${Math.max(0, padT + ih - yCutPx)}" fill="#fef2f2"/>
        <rect x="${xCutPx}" y="${yCutPx}" width="${Math.max(0, padL + iw - xCutPx)}" height="${Math.max(0, padT + ih - yCutPx)}" fill="#fffbeb"/>
        <line x1="${xCutPx.toFixed(1)}" y1="${padT}" x2="${xCutPx.toFixed(1)}" y2="${padT + ih}" stroke="#64748b" stroke-dasharray="4 3" stroke-width="1"/>
        <line x1="${padL}" y1="${yCutPx.toFixed(1)}" x2="${padL + iw}" y2="${yCutPx.toFixed(1)}" stroke="#64748b" stroke-dasharray="4 3" stroke-width="1"/>
        <text x="${padL + iw - 4}" y="${padT + 12}" text-anchor="end" font-size="8.5" font-weight="700" fill="#065f46">LEADERS</text>
        <text x="${padL + iw - 4}" y="${padT + ih - 5}" text-anchor="end" font-size="8.5" font-weight="700" fill="#92400e">HIGH-VAR</text>
        <text x="${padL + 4}" y="${padT + 12}" font-size="8.5" font-weight="700" fill="#475569">STEADY DEV</text>
        <text x="${padL + 4}" y="${padT + ih - 5}" font-size="8.5" font-weight="700" fill="#991b1b">AVOID</text>
      `;
    }

    const xTicks = st.zoomTR ? [0.15, 0.25, 0.35, 0.4] : [-0.4, -0.2, 0.0, 0.15, 0.3, 0.4];
    const yTicks = st.zoomTR ? [1, 2, 3, 4, 5, 6] : [1, 3, 6, 9, 12];
    const grid =
      xTicks
        .map((v) => {
          const xx = sx(v);
          return `<text x="${xx.toFixed(1)}" y="${padT + ih + 12}" text-anchor="middle" font-size="8.5" fill="#64748b">${v >= 0 ? "+" : ""}${v.toFixed(2)}</text>`;
        })
        .join("") +
      yTicks
        .map((v) => {
          const yy = sy(v);
          return `<text x="${padL - 5}" y="${(yy + 3).toFixed(1)}" text-anchor="end" font-size="8.5" fill="#64748b">${v}</text>`;
        })
        .join("");

    const plotRows = st.zoomTR ? rows.filter((r) => r.ev >= 0.14 && r.rms <= 6.2) : rows;
    const dots = plotRows
      .map((r) => {
        const cx = sx(r.ev);
        const cy = sy(r.rms);
        const isSel = r.t === st.selected;
        const sz = isSel ? 6.8 : r.top30 > 0 && r.top30 <= 12 ? 5.0 : 4.2;
        const col = quadColor(r.q);
        const strokeCol = isSel ? "#0b1f33" : "#ffffff";
        const strokeW = isSel ? 2.2 : 1.1;
        const op = isSel ? 1 : 0.85;
        let shape = "";
        if (r.r5) {
          // In our region (Region 5): hollow diamond
          const d = sz + 1.2;
          shape = `<polygon points="${cx.toFixed(1)},${(cy - d).toFixed(1)} ${(cx + d).toFixed(1)},${cy.toFixed(1)} ${cx.toFixed(1)},${(cy + d).toFixed(1)} ${(cx - d).toFixed(1)},${cy.toFixed(1)}" fill="none" stroke="${isSel ? "#0b1f33" : col}" stroke-width="${isSel ? 2.4 : 1.8}"/>`;
        } else if (r.c27 === "6A") {
          // 6A: triangle
          const h = sz * 1.25;
          const w = sz * 1.15;
          shape = `<polygon points="${cx.toFixed(1)},${(cy - h).toFixed(1)} ${(cx + w).toFixed(1)},${(cy + h * 0.8).toFixed(1)} ${(cx - w).toFixed(1)},${(cy + h * 0.8).toFixed(1)}" fill="${col}" fill-opacity="${op}" stroke="${strokeCol}" stroke-width="${strokeW}"/>`;
        } else if (r.c27 === "5A") {
          // 5A: square
          const s = sz * 1.65;
          shape = `<rect x="${(cx - s / 2).toFixed(1)}" y="${(cy - s / 2).toFixed(1)}" width="${s.toFixed(1)}" height="${s.toFixed(1)}" rx="1" fill="${col}" fill-opacity="${op}" stroke="${strokeCol}" stroke-width="${strokeW}"/>`;
        } else {
          // 4A (and 3A/2A/1A): circle
          shape = `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${sz}" fill="${col}" fill-opacity="${op}" stroke="${strokeCol}" stroke-width="${strokeW}"/>`;
        }
        const showLabel = isSel || (st.zoomTR && plotRows.length <= 14);
        const anchor = cx > W - 95 ? "end" : "start";
        const lx = anchor === "end" ? cx - 8 : cx + 8;
        return `
          <g class="q-dot-g" data-q-pick="${esc(r.t)}" tabindex="0" role="button" aria-label="${esc(r.t)} ${esc(r.code)}">
            ${shape}
            ${
              showLabel
                ? `<text x="${lx.toFixed(1)}" y="${(cy + 3).toFixed(1)}" text-anchor="${anchor}" font-size="${isSel ? 9.5 : 8.2}" font-weight="${isSel ? 700 : 600}" fill="#0b1f33" stroke="#ffffff" stroke-width="2.5" paint-order="stroke" pointer-events="none">${esc(r.t)}</text>`
                : ""
            }
          </g>`;
      })
      .join("");

    return `
      <svg class="q-plot-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="2027 Opponent Quadrants scatter plot">
        <rect x="0" y="0" width="${W}" height="${H}" fill="#ffffff" rx="8"/>
        ${bg}
        <rect x="${padL}" y="${padT}" width="${iw}" height="${ih}" fill="none" stroke="#cbd5e1"/>
        ${grid}
        ${dots}
        <text x="${padL + iw / 2}" y="${H - 4}" text-anchor="middle" font-size="9" font-weight="700" fill="#334155">Expected 2027 Return E[Δr] →</text>
        <text x="10" y="${padT + ih / 2}" text-anchor="middle" font-size="9" font-weight="700" fill="#334155" transform="rotate(-90 10 ${padT + ih / 2})">YoY RMS (↑ Steadier)</text>
      </svg>`;
  }

  function renderDetailCard(team) {
    if (!team) return "";
    return `
      <section class="q-detail" aria-label="Selected opponent">
        <div class="q-detail-top">
          <div>
            <h3 class="q-detail-name">${esc(team.t)}</h3>
            <p class="q-detail-meta">
              ${esc(team.c27)} (${esc(team.r27)})${team.c26 !== team.c27 ? ` · was ${esc(team.c26)}` : ""}
              ${team.top30 ? ` · <strong>Top #${team.top30}</strong>` : ""}
              ${team.tag ? ` · <span class="q-tag-pill">${esc(team.tag)}</span>` : ""}
            </p>
          </div>
          <div class="q-detail-badges">
            <code class="q-code ${quadBadgeClass(team.q)}">${esc(team.code)}</code>
            <span class="q-badge ${quadBadgeClass(team.q)}">${esc(quadShort(team.q))}</span>
          </div>
        </div>
        <div class="q-stat-strip">
          <div><span>2027 Fcst</span><strong>${team.fc.toFixed(1)}</strong></div>
          <div><span>Win %</span><strong>${team.pw}%</strong></div>
          <div><span>E[Δr]</span><strong class="${team.ev >= 0 ? "is-pos" : "is-neg"}">${team.ev >= 0 ? "+" : ""}${team.ev.toFixed(3)}</strong></div>
          <div><span>Stability</span><strong>${esc(team.stab)} (${team.rms.toFixed(1)})</strong></div>
        </div>
        <p class="q-detail-why">${esc(team.why)}</p>
        <p class="q-detail-hist">23–26 ratings: ${esc(team.hist)} · Robust: ${team.rob}/4</p>
      </section>`;
  }

  function render(rootEl, tabsHtml) {
    if (!rootEl) return;
    const data = root.QUADRANTS_DATA;
    if (!data || !Array.isArray(data.teams)) {
      rootEl.innerHTML = `<div class="shots-admin shots-prep">${tabsHtml || ""}<p class="empty-state">Quadrant data not loaded.</p></div>`;
      return;
    }

    const rows = filteredTeams(data.teams);
    const selObj =
      data.teams.find((x) => x.t === st.selected) ||
      rows[0] ||
      data.teams[0];
    if (selObj && selObj.t !== st.selected) st.selected = selObj.t;

    const clsBtns = [
      ["non6a", "Non-6A"],
      ["5A", "5A"],
      ["4A", "4A"],
      ["3A2A", "3A/2A"],
      ["6A", "6A"],
      ["all", "All"],
    ]
      .map(
        ([k, lbl]) =>
          `<button type="button" class="q-chip ${st.cls === k ? "is-on" : ""}" data-q-cls="${k}">${lbl}</button>`
      )
      .join("");

    const quadBtns = [
      ["all", "All Quads"],
      ["Leaders", "Leaders"],
      ["High-Variance Bets", "High-Var"],
      ["Steady Dev / Low Lift", "Steady Dev"],
      ["Avoid / Volatile", "Avoid"],
    ]
      .map(
        ([k, lbl]) =>
          `<button type="button" class="q-chip ${st.quad === k ? "is-on" : ""}" data-q-quad="${esc(k)}">${lbl}</button>`
      )
      .join("");

    const tableRows = rows
      .map(
        (r) => `
          <tr class="q-row ${r.t === st.selected ? "is-selected" : ""}" data-q-pick="${esc(r.t)}">
            <td>
              <div class="q-td-team">${r.top30 ? `<span class="q-rank">#${r.top30}</span> ` : ""}${esc(r.t)}</div>
              <div class="q-td-sub">${esc(r.c27)} · ${esc(r.r27)}${r.tag ? ` · ${esc(r.tag)}` : ""}</div>
            </td>
            <td><code class="q-code-sm ${quadBadgeClass(r.q)}">${esc(r.code)}</code></td>
            <td class="q-num">${r.pw}%</td>
            <td class="q-num ${r.ev >= 0 ? "is-pos" : "is-neg"}">${r.ev >= 0 ? "+" : ""}${r.ev.toFixed(2)}</td>
            <td class="q-num">${esc(r.stab)}<span class="q-td-sub"> ${r.rms.toFixed(1)}</span></td>
          </tr>`
      )
      .join("");

    rootEl.innerHTML = `
      <div class="shots-admin shots-prep quadrants-page">
        ${tabsHtml || ""}
        <div class="q-head">
          <h2>2027 Opponent Quadrants</h2>
          <p class="muted q-sub">${esc(data.note)}</p>
        </div>

        <div class="q-controls">
          <div class="q-chip-row" role="group" aria-label="Classification filter">${clsBtns}</div>
          <div class="q-chip-row" role="group" aria-label="Quadrant filter">${quadBtns}</div>
          <div class="q-chip-row" role="group" aria-label="Quick presets">
            <button type="button" class="q-chip ${st.preset === "top30" ? "is-on" : ""}" data-q-preset="top30">Top 30</button>
            <button type="button" class="q-chip ${st.preset === "leads" ? "is-on" : ""}" data-q-preset="leads">Ryan's Leads</button>
            <button type="button" class="q-chip ${st.zoomTR ? "is-on" : ""}" data-q-toggle="zoomTR">Zoom Leaders</button>
            <button type="button" class="q-chip ${st.hideR5 ? "is-on" : ""}" data-q-toggle="hideR5">Hide Reg 5</button>
          </div>
          <div class="q-search-row">
            <input type="search" id="q-search" class="q-search" placeholder="Search school, region, code…" value="${esc(st.search)}" aria-label="Search schools" />
            <select id="q-sort" class="q-sort" aria-label="Sort by">
              <option value="top30" ${st.sort === "top30" ? "selected" : ""}>Sort: Top 30</option>
              <option value="ev" ${st.sort === "ev" ? "selected" : ""}>Sort: E[Δr]</option>
              <option value="rms" ${st.sort === "rms" ? "selected" : ""}>Sort: Stability</option>
              <option value="pw" ${st.sort === "pw" ? "selected" : ""}>Sort: Win %</option>
              <option value="fc" ${st.sort === "fc" ? "selected" : ""}>Sort: 2027 Fcst</option>
              <option value="name" ${st.sort === "name" ? "selected" : ""}>Sort: A–Z</option>
            </select>
          </div>
        </div>

        <div class="q-plot-card">
          ${buildPlotSvg(rows, data)}
          <p class="q-plot-caption">${rows.length} school${rows.length === 1 ? "" : "s"} · ▲ 6A · ■ 5A · ● 4A/other · ◇ Region 5</p>
        </div>

        ${renderDetailCard(selObj)}

        <div class="q-table-wrap">
          <table class="q-table">
            <thead>
              <tr>
                <th>School</th>
                <th>Code</th>
                <th class="q-num">Win</th>
                <th class="q-num">E[Δr]</th>
                <th class="q-num">Stability</th>
              </tr>
            </thead>
            <tbody>
              ${tableRows || `<tr><td colspan="5" class="muted" style="text-align:center;padding:1rem;">No schools match these filters.</td></tr>`}
            </tbody>
          </table>
        </div>

        <section class="q-faq" aria-label="Definitions and methodology">
          <div class="q-faq-head">
            <h3>Definitions &amp; Methodology</h3>
            <button type="button" class="q-chip" id="q-faq-toggle-all">${st.faqOpenAll ? "Collapse all" : "Expand all"}</button>
          </div>
          <input type="search" id="q-faq-search" class="q-search q-faq-search" placeholder="Search definitions, codes, methodology…" value="${esc(st.faqSearch)}" aria-label="Search definitions and methodology" />
          <div class="q-faq-list">
            ${(() => {
              const fq = st.faqSearch.trim().toLowerCase();
              const items = FAQ_ITEMS.filter(
                (it) => !fq || `${it.q} ${it.a} ${it.tags}`.toLowerCase().includes(fq)
              );
              if (!items.length) {
                return `<p class="muted" style="font-size:0.82rem;padding:0.5rem 0;">No matching definitions.</p>`;
              }
              return items
                .map(
                  (it) => `
                <details class="q-faq-item" ${st.faqOpenAll || fq ? "open" : ""}>
                  <summary>${esc(it.q)}</summary>
                  <p>${esc(it.a)}</p>
                </details>`
                )
                .join("");
            })()}
          </div>
        </section>
      </div>`;

    // Bind events
    rootEl.querySelectorAll("[data-q-cls]").forEach((btn) => {
      btn.addEventListener("click", () => {
        st.cls = btn.getAttribute("data-q-cls") || "non6a";
        render(rootEl, tabsHtml);
      });
    });
    rootEl.querySelectorAll("[data-q-quad]").forEach((btn) => {
      btn.addEventListener("click", () => {
        st.quad = btn.getAttribute("data-q-quad") || "all";
        render(rootEl, tabsHtml);
      });
    });
    rootEl.querySelectorAll("[data-q-preset]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const p = btn.getAttribute("data-q-preset") || "all";
        st.preset = st.preset === p ? "all" : p;
        if (st.preset === "leads") st.hideR5 = false;
        render(rootEl, tabsHtml);
      });
    });
    rootEl.querySelectorAll("[data-q-toggle]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const key = btn.getAttribute("data-q-toggle");
        if (key === "zoomTR") st.zoomTR = !st.zoomTR;
        if (key === "hideR5") st.hideR5 = !st.hideR5;
        render(rootEl, tabsHtml);
      });
    });
    rootEl.querySelector("#q-search")?.addEventListener("input", (e) => {
      st.search = e.target.value || "";
      render(rootEl, tabsHtml);
      const inp = rootEl.querySelector("#q-search");
      if (inp) {
        inp.focus();
        inp.setSelectionRange(inp.value.length, inp.value.length);
      }
    });
    rootEl.querySelector("#q-sort")?.addEventListener("change", (e) => {
      st.sort = e.target.value || "top30";
      render(rootEl, tabsHtml);
    });
    rootEl.querySelectorAll("[data-q-pick]").forEach((el) => {
      el.addEventListener("click", () => {
        st.selected = el.getAttribute("data-q-pick") || st.selected;
        render(rootEl, tabsHtml);
      });
    });
    rootEl.querySelector("#q-faq-search")?.addEventListener("input", (e) => {
      st.faqSearch = e.target.value || "";
      render(rootEl, tabsHtml);
      const inp = rootEl.querySelector("#q-faq-search");
      if (inp) {
        inp.focus();
        inp.setSelectionRange(inp.value.length, inp.value.length);
      }
    });
    rootEl.querySelector("#q-faq-toggle-all")?.addEventListener("click", () => {
      st.faqOpenAll = !st.faqOpenAll;
      render(rootEl, tabsHtml);
    });
  }

  root.QuadrantsView = { render };
})(typeof globalThis !== "undefined" ? globalThis : window);
