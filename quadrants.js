/* Brighton Bengals Shot Tracker — 2027 Non-Region Quadrants (Prep -> Quadrants) */
(function (root) {
  "use strict";

  const st = {
    cls: "all",         // kept for compat; class filter is the Class dial (code char 5)
    quad: "all",        // "all" | "Leaders" | "High-Variance Bets" | "Steady Dev / Low Lift" | "Avoid / Volatile"
    preset: "all",      // "all" | "top30" | "leads"
    hideR5: true,
    search: "",
    sort: "top30",      // "top30" | "ev" | "rms" | "pw" | "fc" | "mi" | "name"
    // Code dials for all 5 chars (Tier/Impact/Win%/Risk/Class)
    codeDial: [[], [], [], [], []],
    codeDialOpen: null, // index of open dial panel, or null
    selected: null,     // school name when picked from chart/list
    panel: "chart",     // "chart" | "list" | "compare" | "slate" | "defs"
    compare: [],        // up to 4 school names
    slate: Array.from({ length: 7 }, () => ({ opp: "", margin: 2 })),
    slateBusy: false,
    slateError: "",
    slateResult: null,  // last Calc Impact payload
    toast: "",          // brief action feedback
    faqSearch: "",
    faqOpenAll: false,
  };

  const PANELS = [
    { id: "chart", label: "Chart" },
    { id: "list", label: "List" },
    { id: "compare", label: "Compare" },
    { id: "slate", label: "Slate" },
    { id: "y2026", label: "2026" },
    { id: "defs", label: "FAQ" },
  ];

  const SLATE_N = 7;
  const CODE_DIALS = [
    {
      key: "tier",
      label: "Tier",
      short: "Tier",
      opts: ["1", "2", "3", "4", "5", "6", "7", "8", "9"],
      blurb: "Overall fit for our 2027 schedule — 1 is a preferred booking, 9 means avoid.",
      grades: "1 Preferred · 2 Aggressive sweet spot · 3 Confidence/dev · 4 Productive test · 5 Neutral/dev · 6 Tough test · 7 Elite stretch · 8 Rating sacrifice · 9 Avoid",
    },
    {
      key: "big",
      label: "Rating Impact",
      short: "Impact",
      opts: ["A", "B", "C", "D", "E", "F"],
      blurb: "How much a win lifts (or hurts) our MaxPreps rating. Graded on a 4-goal win; tile also shows win-by-1 and loss.",
      grades: "A ≥ +0.55 · B ≥ +0.30 · C ≥ +0.10 · D ≥ −0.05 · E ≥ −0.25 · F worse",
    },
    {
      key: "win",
      label: "Winnability",
      short: "Win%",
      opts: ["A", "B", "C", "D", "E", "F"],
      blurb: "Our chance to beat them. A = almost sure win; F = underdog.",
      grades: "A ≥ 95% · B ≥ 85% · C ≥ 70% · D ≥ 55% · E ≥ 40% · F under 40%",
    },
    {
      key: "down",
      label: "Risk",
      short: "Risk",
      opts: ["A", "B", "C", "D", "E", "F"],
      blurb: "Upset cost: lose chance × rating points we'd drop if we lose. A = tiny risk; F = painful if we drop the game.",
      grades: "A ≤ 0.05 · B ≤ 0.15 · C ≤ 0.35 · D ≤ 0.65 · E ≤ 1.00 · F above 1.00",
    },
    {
      key: "cls",
      label: "Class",
      short: "Class",
      opts: ["6", "5", "4", "3", "2", "1"],
      blurb: "2027 UHSAA classification. Same as the old Non-6A / 5A / 4A chips — pick any set (empty = any).",
      grades: "6 = 6A · 5 = 5A · 4 = 4A · 3 = 3A · 2 = 2A · 1 = 1A",
    },
  ];

  const SORT_LABELS = {
    top30: "Top 30 rank",
    ev: "Expected lift",
    rms: "Steadiest first",
    pw: "Win %",
    fc: "2027 forecast",
    mi: "Closest first",
    name: "A–Z",
  };

  const TIER_NAMES = {
    1: "Preferred Scheduling Target",
    2: "Aggressive Sweet Spot",
    3: "Confidence & Development",
    4: "Productive Competitive Test",
    5: "Rating-Neutral Developmental",
    6: "Challenging Competitive Test",
    7: "Elite Stretch / Competitive Risk",
    8: "Moderate Rating Sacrifice",
    9: "Avoid Scheduling",
  };

  const CODE_KEY_HTML = `
    <p>Example: <strong>1BAB5</strong> = tier 1, big-win lift B, winnability A, downside B, draft class 5.</p>
    <div class="q-key-wrap">
      <table class="q-key-table">
        <thead><tr><th>Pos</th><th>What it measures</th><th>Grades (A best → F worst)</th></tr></thead>
        <tbody>
          <tr>
            <td><strong>1</strong></td>
            <td><strong>Fit tier</strong>: overall fit for our schedule (1 = best, 9 = avoid).</td>
            <td>1 Preferred Scheduling Target · 2 Aggressive Sweet Spot · 3 Confidence &amp; Development · 4 Productive Competitive Test · 5 Rating-Neutral Developmental · 6 Challenging Competitive Test · 7 Elite Stretch / Competitive Risk · 8 Moderate Rating Sacrifice · 9 Avoid Scheduling</td>
          </tr>
          <tr>
            <td><strong>2</strong></td>
            <td><strong>Big-win lift</strong>: the rating gain we'd get from a 4-goal win (margin capped at 4).</td>
            <td>A ≥ +0.55 · B ≥ +0.30 · C ≥ +0.10 · D ≥ −0.05 · E ≥ −0.25 · F below −0.25</td>
          </tr>
          <tr>
            <td><strong>3</strong></td>
            <td><strong>Winnability</strong>: our calibrated chance to win.</td>
            <td>A ≥ 95% · B ≥ 85% · C ≥ 70% · D ≥ 55% · E ≥ 40% · F below 40%</td>
          </tr>
          <tr>
            <td><strong>4</strong></td>
            <td><strong>Risk (upset cost)</strong>: lose chance × rating points we'd drop if we lose. Example: 5% lose × 1.75 hit ≈ 0.08. Lower is safer.</td>
            <td>A ≤ 0.05 · B ≤ 0.15 · C ≤ 0.35 · D ≤ 0.65 · E ≤ 1.00 · F above 1.00</td>
          </tr>
          <tr>
            <td><strong>5</strong></td>
            <td><strong>Class</strong>: 2027 classification (6A / 5A / 4A …). Filter tag only — not part of the score.</td>
            <td>Not graded</td>
          </tr>
        </tbody>
      </table>
    </div>`;

  const TIER_RULES_HTML = `
    <p>Tiers are checked from 1 to 9 and the first rule that fits wins. W = win odds, R = expected rating gain (E[Δr]), D = downside.</p>
    <ul class="q-faq-list-plain">
      <li><strong>1 Preferred:</strong> W ≥ 90%, R ≥ 0.25, D ≤ 0.15</li>
      <li><strong>2 Aggressive Sweet Spot:</strong> W ≥ 85%, R ≥ 0.25, D ≤ 0.25</li>
      <li><strong>3 Confidence &amp; Development:</strong> W ≥ 95%, R ≥ 0.10, D ≤ 0.05</li>
      <li><strong>4 Productive Test:</strong> W ≥ 70%, R ≥ 0.20, D ≤ 0.40</li>
      <li><strong>5 Rating-Neutral Developmental:</strong> W ≥ 95%, R ≥ 0</li>
      <li><strong>6 Challenging Test:</strong> W ≥ 40%, R ≥ 0</li>
      <li><strong>7 Elite Stretch / Competitive Risk:</strong> win odds under 85% that didn't fit 1–6</li>
      <li><strong>8 Moderate Rating Sacrifice:</strong> R ≥ −0.25</li>
      <li><strong>9 Avoid:</strong> everything else</li>
    </ul>`;

  const FAQ_ITEMS = [
    {
      q: "What do the 4 Quadrants mean?",
      tags: "quadrants leaders high-var steady dev avoid colors",
      a: "Left→right = how much booking this team helps Brighton's rating (right of the dashed line = useful lift). Bottom→top = how predictable that program has been (higher = steadier). Top-Right (Green · Leaders): high rating lift AND dependable — primary targets. Bottom-Right (Amber · High-Var): strong lift, but boom/bust year to year. Top-Left (Blue · Steady Dev): safe wins with little rating lift — good for 1–2 early confidence games. Bottom-Left (Red · Avoid): rating drag or high-downside stretch risks.",
    },
    {
      q: "How do I read the 5-Character Code (e.g. 1BAB5)?",
      tags: "code shorthand tier big win downside class winnability key breakdown dial filter",
      html: CODE_KEY_HTML,
    },
    {
      q: "How do the code dials work?",
      tags: "dial filter code tier win big downside class",
      a: "Tap a dial (Tier · Impact · Win% · Risk · Class) to open checkboxes for that code position. Pick any set — e.g. Tier 1+2+3, Class 5+4, or Win% A+B. Empty = allow any. Chart and school list both respect the dials. Tap Clear to reset.",
    },
    {
      q: "How are the fit tiers (1–9) assigned?",
      tags: "tier tiers rule rules win odds rating gain downside 1 2 3 4 5 6 7 8 9",
      html: TIER_RULES_HTML,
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
      q: "How far is each school from Brighton?",
      tags: "distance miles travel drive straight line brighton high school location map",
      a: [
        "Distance is the straight-line (great-circle) distance in miles from Brighton High School in Cottonwood Heights to each school's location.",
        "School locations come from OpenStreetMap through the Photon geocoder. A ≈ means we couldn't find the school's own record, so the distance uses the town center (typically within a few miles). 'n/a' means no reliable location yet.",
        "Drive distances are longer than straight-line miles, sometimes a lot longer through the mountains. Check drive times before you book a long trip.",
      ],
    },
    {
      q: "How do I compare schools?",
      tags: "compare comparison side by side select checkbox",
      a: [
        "Tap the Compare chip to turn compare mode on. Checkboxes appear on each row — pick up to 4 schools (or use + Compare on a school's card). Turn Compare off to hide the boxes; your picks stay until you Clear.",
        "In each row, the best value is highlighted: highest win odds, E[Δr], big-win lift, forecast, and robustness; lowest downside, RMS (steadiest), and distance (closest). Top 30 rank: lower is better.",
      ],
    },
    {
      q: "What is the 7-Game Slate / Calc Impact?",
      tags: "slate preseason non-region margin calc impact score rating seed",
      a: [
        "Fill all 7 non-region slots with an opponent and a predicted margin of victory (+2 = we win by 2, −2 = we lose by 2; default +2). Tap Calc Impact to score the whole slate against the live MaxPreps season graph.",
        "Impact is the change in Brighton's rating and class seed after adding those 7 results. The Freeman scorer caps margin at 4 goals, so 8–0 and 4–0 look almost the same. This does not replace our region games — it adds the slate on top of the current season data.",
      ],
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

  function faqText(it) {
    return Array.isArray(it.a) ? it.a.join(" ") : it.a || "";
  }

  function faqBody(it) {
    if (it.html) return it.html;
    return (Array.isArray(it.a) ? it.a : [it.a]).map((p) => `<p>${esc(p)}</p>`).join("");
  }

  function miLabel(t) {
    if (t.mi == null) return "distance n/a";
    return `${t.loc === "approx" ? "≈ " : ""}${Math.round(t.mi)} mi`;
  }

  function ensureCodeDial() {
    const n = CODE_DIALS.length;
    if (!Array.isArray(st.codeDial) || st.codeDial.length !== n) {
      st.codeDial = Array.from({ length: n }, () => []);
    }
    for (let i = 0; i < n; i++) {
      if (!Array.isArray(st.codeDial[i])) st.codeDial[i] = [];
    }
  }

  function codeDialActive() {
    ensureCodeDial();
    return st.codeDial.some((arr) => arr.length > 0);
  }

  function matchesCodeDial(code) {
    ensureCodeDial();
    const chars = String(code || "");
    for (let i = 0; i < CODE_DIALS.length; i++) {
      const sel = st.codeDial[i];
      if (sel.length && !sel.includes(chars[i])) return false;
    }
    return true;
  }

  function dialSummary(selected, opts) {
    if (!selected.length) return "·";
    // Compact consecutive ranges for numeric/letter sequences that match opts order
    const idx = selected.map((v) => opts.indexOf(v)).filter((n) => n >= 0).sort((a, b) => a - b);
    if (!idx.length) return selected.join("");
    const parts = [];
    let start = idx[0];
    let prev = idx[0];
    for (let k = 1; k <= idx.length; k++) {
      const cur = idx[k];
      if (cur === prev + 1) {
        prev = cur;
        continue;
      }
      parts.push(start === prev ? opts[start] : `${opts[start]}–${opts[prev]}`);
      start = cur;
      prev = cur;
    }
    const s = parts.join(",");
    return s.length > 6 ? `${selected.length}✓` : s;
  }

  function renderCodeDials() {
    ensureCodeDial();
    const dials = CODE_DIALS.map((d, i) => {
      const cur = st.codeDial[i];
      const open = st.codeDialOpen === i;
      const summary = dialSummary(cur, d.opts);
      return `
        <button type="button" class="q-dial ${cur.length ? "is-on" : ""} ${open ? "is-open" : ""}" data-q-dial-open="${i}" aria-expanded="${open ? "true" : "false"}" aria-label="Filter ${esc(d.label)}">
          <span class="q-dial-label">${esc(d.short || d.label)}</span>
          <span class="q-dial-value">${esc(summary)}</span>
        </button>`;
    }).join("");

    let panel = "";
    if (st.codeDialOpen != null && CODE_DIALS[st.codeDialOpen]) {
      const i = st.codeDialOpen;
      const d = CODE_DIALS[i];
      const cur = st.codeDial[i];
      const boxes = d.opts
        .map(
          (o) => `
          <label class="q-dial-check">
            <input type="checkbox" data-q-dial-check="${i}" value="${esc(o)}" ${cur.includes(o) ? "checked" : ""} />
            <span>${esc(o)}</span>
          </label>`
        )
        .join("");
      panel = `
        <div class="q-dial-panel" role="group" aria-label="${esc(d.label)} values">
          <div class="q-dial-panel-head">
            <strong>${esc(d.label)}</strong>
            <div class="q-dial-panel-actions">
              <button type="button" class="q-chip" data-q-dial-all="${i}">All</button>
              <button type="button" class="q-chip" data-q-dial-none="${i}">None</button>
              <button type="button" class="q-chip" data-q-dial-done>Done</button>
            </div>
          </div>
          <div class="q-dial-checks">${boxes}</div>
          <p class="q-dial-blurb">${esc(d.blurb || "")}</p>
          ${d.grades ? `<p class="q-dial-grades">${esc(d.grades)}</p>` : ""}
        </div>`;
    }

    return `
      <div class="q-dial-block">
        <div class="q-dial-row" role="group" aria-label="Filter by code">
          ${dials}
          <button type="button" class="q-chip q-dial-clear ${codeDialActive() ? "" : "is-disabled"}" data-q-dial-clear ${codeDialActive() ? "" : "disabled"}>Clear</button>
        </div>
        ${panel}
      </div>`;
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
      if (!matchesCodeDial(x.code)) return false;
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
      if (st.sort === "mi") return (a.mi ?? 1e9) - (b.mi ?? 1e9);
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

  function paddedRange(vals, minSpan, padFrac) {
    const nums = vals.filter((v) => Number.isFinite(v));
    if (!nums.length) return null;
    let lo = Math.min(...nums);
    let hi = Math.max(...nums);
    if (hi - lo < minSpan) {
      const mid = (lo + hi) / 2;
      lo = mid - minSpan / 2;
      hi = mid + minSpan / 2;
    }
    const pad = (hi - lo) * padFrac;
    return [lo - pad, hi + pad];
  }

  function niceTicks(min, max, target) {
    if (!(max > min)) return [min];
    const span = max - min;
    const raw = span / Math.max(1, target - 1);
    const pow = Math.pow(10, Math.floor(Math.log10(Math.max(raw, 1e-9))));
    const norm = raw / pow;
    const step = (norm >= 7.5 ? 10 : norm >= 3.5 ? 5 : norm >= 1.5 ? 2 : 1) * pow;
    const start = Math.ceil((min - step * 1e-9) / step) * step;
    const ticks = [];
    for (let v = start; v <= max + step * 1e-6; v += step) {
      ticks.push(Number(v.toPrecision(12)));
      if (ticks.length > 12) break;
    }
    return ticks.length ? ticks : [min, max];
  }

  function fmtAxisX(v) {
    if (Math.abs(v) < 1e-9) return "0";
    const a = Math.abs(v);
    const dig = a >= 1 ? 1 : a >= 0.1 ? 2 : 3;
    return `${v > 0 ? "+" : ""}${v.toFixed(dig)}`;
  }

  function fmtAxisY(v) {
    return Number.isInteger(v) || Math.abs(v - Math.round(v)) < 1e-6 ? String(Math.round(v)) : v.toFixed(1);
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

    const xCut = Number(data.xCut) || 0.15;
    const yCut = Number(data.yCut) || 6.0;
    const plotRows = rows;
    const fitRows = plotRows.length ? plotRows : rows;

    const xDom =
      paddedRange(
        fitRows.map((r) => r.ev),
        0.12,
        0.1
      ) || [-0.45, 0.43];
    const yDom =
      paddedRange(
        fitRows.map((r) => r.rms),
        1.5,
        0.1
      ) || [0.4, 12.5];
    // RMS: lower (more predictable) at top of chart
    let xMin = xDom[0];
    let xMax = xDom[1];
    let yMinRms = yDom[0]; // top
    let yMaxRms = yDom[1]; // bottom
    if (yMinRms < 0) yMinRms = 0;

    const sx = (ev) => padL + ((ev - xMin) / (xMax - xMin || 1)) * iw;
    const sy = (rms) => padT + ((rms - yMinRms) / (yMaxRms - yMinRms || 1)) * ih;
    const clampX = (ev) => Math.max(padL, Math.min(padL + iw, sx(ev)));
    const clampY = (rms) => Math.max(padT, Math.min(padT + ih, sy(rms)));

    const xCutPx = clampX(xCut);
    const yCutPx = clampY(yCut);
    const cutInX = xCut >= xMin && xCut <= xMax;
    const cutInY = yCut >= yMinRms && yCut <= yMaxRms;

    let bg = "";
    {
      const left = padL;
      const right = padL + iw;
      const top = padT;
      const bottom = padT + ih;
      const cx = cutInX ? xCutPx : xCut < xMin ? left : right;
      const cy = cutInY ? yCutPx : yCut < yMinRms ? top : bottom;
      bg = `
        <rect x="${left}" y="${top}" width="${Math.max(0, cx - left)}" height="${Math.max(0, cy - top)}" fill="#f8fafc"/>
        <rect x="${cx}" y="${top}" width="${Math.max(0, right - cx)}" height="${Math.max(0, cy - top)}" fill="#ecfdf5"/>
        <rect x="${left}" y="${cy}" width="${Math.max(0, cx - left)}" height="${Math.max(0, bottom - cy)}" fill="#fef2f2"/>
        <rect x="${cx}" y="${cy}" width="${Math.max(0, right - cx)}" height="${Math.max(0, bottom - cy)}" fill="#fffbeb"/>
        ${cutInX ? `<line x1="${xCutPx.toFixed(1)}" y1="${top}" x2="${xCutPx.toFixed(1)}" y2="${bottom}" stroke="#64748b" stroke-dasharray="4 3" stroke-width="1"/>` : ""}
        ${cutInY ? `<line x1="${left}" y1="${yCutPx.toFixed(1)}" x2="${right}" y2="${yCutPx.toFixed(1)}" stroke="#64748b" stroke-dasharray="4 3" stroke-width="1"/>` : ""}
        ${right - cx > 36 && cy - top > 16 ? `<text x="${right - 4}" y="${top + 12}" text-anchor="end" font-size="8.5" font-weight="700" fill="#065f46">LEADERS</text>` : ""}
        ${right - cx > 40 && bottom - cy > 16 ? `<text x="${right - 4}" y="${bottom - 5}" text-anchor="end" font-size="8.5" font-weight="700" fill="#92400e">HIGH-VAR</text>` : ""}
        ${cx - left > 48 && cy - top > 16 ? `<text x="${left + 4}" y="${top + 12}" font-size="8.5" font-weight="700" fill="#475569">STEADY DEV</text>` : ""}
        ${cx - left > 28 && bottom - cy > 16 ? `<text x="${left + 4}" y="${bottom - 5}" font-size="8.5" font-weight="700" fill="#991b1b">AVOID</text>` : ""}
      `;
    }

    const xTicks = niceTicks(xMin, xMax, 5).filter((v) => v >= xMin - 1e-9 && v <= xMax + 1e-9);
    const yTicks = niceTicks(yMinRms, yMaxRms, 5).filter((v) => v >= yMinRms - 1e-9 && v <= yMaxRms + 1e-9);
    const grid =
      xTicks
        .map((v) => {
          const xx = sx(v);
          if (xx < padL - 0.5 || xx > padL + iw + 0.5) return "";
          return `<text x="${xx.toFixed(1)}" y="${padT + ih + 12}" text-anchor="middle" font-size="8.5" fill="#64748b">${fmtAxisX(v)}</text>`;
        })
        .join("") +
      yTicks
        .map((v) => {
          const yy = sy(v);
          if (yy < padT - 0.5 || yy > padT + ih + 0.5) return "";
          return `<text x="${padL - 5}" y="${(yy + 3).toFixed(1)}" text-anchor="end" font-size="8.5" fill="#64748b">${fmtAxisY(v)}</text>`;
        })
        .join("");
    const dots = plotRows
      .map((r) => {
        const cx = sx(r.ev);
        const cy = sy(r.rms);
        const isSel = r.t === st.selected;
        const inCmp = st.compare.includes(r.t);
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
        const ring = inCmp && !isSel
          ? `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${(sz + 3.2).toFixed(1)}" fill="none" stroke="#0b1f33" stroke-width="1.2" stroke-dasharray="2 2"/>`
          : "";
        const showLabel = isSel || inCmp || plotRows.length <= 12;
        const anchor = cx > W - 95 ? "end" : "start";
        const lx = anchor === "end" ? cx - 8 : cx + 8;
        return `
          <g class="q-dot-g" data-q-pick="${esc(r.t)}" tabindex="0" role="button" aria-label="${esc(r.t)} ${esc(r.code)}">
            ${ring}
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
        <text x="${padL + iw / 2}" y="${H - 4}" text-anchor="middle" font-size="9" font-weight="700" fill="#334155">Rating help if we book them →</text>
        <text x="10" y="${padT + ih / 2}" text-anchor="middle" font-size="9" font-weight="700" fill="#334155" transform="rotate(-90 10 ${padT + ih / 2})">More predictable ↑</text>
      </svg>`;
  }

  function fmtDelta(v) {
    if (v == null || !Number.isFinite(Number(v))) return "—";
    const n = Number(v);
    return `${n >= 0 ? "+" : ""}${n.toFixed(2)}`;
  }

  function classLabel(team, digit) {
    const fromMeta = String(team.c27 || team.c26 || "").match(/\b([1-6]A)\b/);
    if (fromMeta) return fromMeta[1];
    if (digit && /^[1-6]$/.test(digit)) return `${digit}A`;
    return "class";
  }

  function codeTiles(team, opts) {
    if (!team) return "";
    const showHint = !opts || opts.hint !== false;
    const [c1, c2, c3, c4, c5] = String(team.code || "").split("");
    const tierName = TIER_NAMES[Number(c1)] || "";
    const impactLines =
      team.bw == null
        ? ""
        : `&gt;4: ${fmtDelta(team.bw)}<br>W: ${fmtDelta(team.w1)}<br>L: ${fmtDelta(team.loss)}`;
    const riskLine = `upset cost ${Number(team.dn).toFixed(2)}`;
    return `
      <div class="q-code-tiles" aria-label="How to read ${esc(team.code)}">
        <div class="q-tile"><b>${esc(c1)}</b><span>Tier</span><small>${esc(tierName)}</small></div>
        <div class="q-tile q-tile-impact"><b>${esc(c2)}</b><span>Rating Impact</span><small>${impactLines}</small></div>
        <div class="q-tile"><b>${esc(c3)}</b><span>Winnability</span><small>${team.pw}% win odds</small></div>
        <div class="q-tile"><b>${esc(c4)}</b><span>Risk</span><small>${esc(riskLine)}</small></div>
        <div class="q-tile"><b>${esc(c5)}</b><span>Class</span><small>${esc(classLabel(team, c5))}</small></div>
      </div>
      ${showHint ? `<p class="q-code-hint">Full key and tier rules are in the <strong>FAQ</strong> panel.</p>` : ""}`;
  }

  function toggleCompare(name) {
    const i = st.compare.indexOf(name);
    if (i >= 0) {
      st.compare.splice(i, 1);
      st.toast = `Removed ${name} from compare`;
      return "removed";
    }
    st.compare.push(name);
    if (st.compare.length > 4) {
      const dropped = st.compare.shift();
      st.toast = `Added ${name} · dropped ${dropped}`;
    } else {
      st.toast = `Added ${name} to compare (${st.compare.length}/4)`;
    }
    return "added";
  }

  function slateFilledCount() {
    ensureSlate();
    return st.slate.filter((s) => s.opp).length;
  }

  function tryAddToSlate(name) {
    const ok = addToSlate(name);
    if (ok) {
      st.toast = `Added ${name} to slate (${slateFilledCount()}/${SLATE_N})`;
    } else if (st.slate.some((s) => s.opp === name)) {
      st.toast = `${name} is already on the slate`;
    } else {
      st.toast = "Slate is full (7) — clear a slot first";
      st.panel = "slate";
    }
    return ok;
  }

  function renderDetailCard(team) {
    if (!team) {
      return `
      <section class="q-detail q-detail-empty" aria-label="Selected opponent">
        <div class="q-detail-empty-inner">
          <p class="q-detail-placeholder-title">No school selected</p>
          <p class="q-detail-placeholder">Tap a point on the chart to open the team card here.</p>
        </div>
      </section>`;
    }
    const inCmp = st.compare.includes(team.t);
    const miText = team.mi == null ? "distance n/a" : `${team.loc === "approx" ? "≈ " : ""}${Math.round(team.mi)} mi from Brighton`;
    return `
      <section class="q-detail" aria-label="Selected opponent">
        <div class="q-detail-top">
          <div>
            <h3 class="q-detail-name">${esc(team.t)}</h3>
            <p class="q-detail-meta">
              ${esc(team.c27)} (${esc(team.r27)})${team.c26 !== team.c27 ? ` · was ${esc(team.c26)}` : ""}
              ${team.top30 ? ` · <strong>Top #${team.top30}</strong>` : ""}
              · ${esc(miText)}
              ${team.tag ? ` · <span class="q-tag-pill">${esc(team.tag)}</span>` : ""}
            </p>
          </div>
          <div class="q-detail-badges">
            <code class="q-code ${quadBadgeClass(team.q)}">${esc(team.code)}</code>
            <span class="q-badge ${quadBadgeClass(team.q)}">${esc(quadShort(team.q))}</span>
          </div>
        </div>
        <div class="q-stat-strip" aria-label="Key numbers">
          <div><span>Forecast</span><strong>${team.fc.toFixed(1)}</strong></div>
          <div><span>Win %</span><strong>${team.pw}%</strong></div>
          <div><span>Lift</span><strong class="${team.ev >= 0 ? "is-pos" : "is-neg"}">${team.ev >= 0 ? "+" : ""}${team.ev.toFixed(2)}</strong></div>
          <div><span>Steady</span><strong>${esc(team.stab)} <span class="q-stat-sub">${team.rms.toFixed(1)}</span></strong></div>
        </div>
        ${codeTiles(team)}
        <p class="q-detail-why">${esc(team.why)}</p>
        <p class="q-detail-hist">23–26 ratings: ${esc(team.hist)} · Robust: ${team.rob}/4</p>
        <div class="q-detail-actions">
          <button type="button" class="q-chip ${inCmp ? "is-on" : ""}" data-q-cmp-add="${esc(team.t)}">${inCmp ? "✓ Compare" : "+ Compare"}</button>
          <button type="button" class="q-chip" data-q-slate-add="${esc(team.t)}">+ Slate</button>
        </div>
      </section>`;
  }

  function emptySlateSlot() {
    return { opp: "", margin: 2 };
  }

  function ensureSlate() {
    if (!Array.isArray(st.slate) || st.slate.length !== SLATE_N) {
      st.slate = Array.from({ length: SLATE_N }, emptySlateSlot);
    }
  }

  function addToSlate(name) {
    ensureSlate();
    if (st.slate.some((s) => s.opp === name)) return false;
    const i = st.slate.findIndex((s) => !s.opp);
    if (i < 0) return false;
    st.slate[i] = { opp: name, margin: st.slate[i].margin ?? 2 };
    st.slateResult = null;
    st.slateError = "";
    return true;
  }

  function fillSlateFromTop30(all) {
    ensureSlate();
    const tops = all
      .filter((t) => t.top30 > 0 && !t.is6a && !t.r5)
      .sort((a, b) => a.top30 - b.top30)
      .slice(0, SLATE_N);
    st.slate = Array.from({ length: SLATE_N }, (_, i) => ({
      opp: tops[i] ? tops[i].t : "",
      margin: 2,
    }));
    st.slateResult = null;
    st.slateError = "";
  }

  function slateHeadline(r) {
    const d = Number(r.rating_delta) || 0;
    const lift =
      d >= 1.5 ? "Big rating lift" : d >= 0.5 ? "Solid rating lift" : d >= 0.1 ? "Small rating lift" : d > -0.1 ? "Basically flat" : d > -0.5 ? "Small rating hit" : "Rating hit";
    return `${lift} (${d >= 0 ? "+" : ""}${d.toFixed(2)}) from this preseason slate.`;
  }

  function priorPreseasonBlock(prior) {
    if (!prior || prior.rating_delta == null) return "";
    const d = Number(prior.rating_delta);
    const per = Number(prior.rating_delta_per_game);
    const vs = Number(prior.vs_proposed_delta);
    const vsPer = Number(prior.vs_proposed_per_game);
    const vsLine = Number.isFinite(vs)
      ? vs > 0.05
        ? `This slate is <strong>${vs.toFixed(2)} better</strong> total${Number.isFinite(vsPer) ? ` (${vsPer >= 0 ? "+" : ""}${vsPer.toFixed(2)}/game)` : ""} than 2026 preseason.`
        : vs < -0.05
          ? `This slate is <strong>${Math.abs(vs).toFixed(2)} behind</strong> total${Number.isFinite(vsPer) ? ` (${vsPer >= 0 ? "+" : ""}${vsPer.toFixed(2)}/game)` : ""} 2026 preseason.`
          : `About even with 2026 preseason.`
      : "";
    const games = (prior.games || [])
      .map((g) => {
        const m = g.margin > 0 ? `+${g.margin}` : g.margin;
        const gd = g.game_delta != null ? ` Δ${Number(g.game_delta) >= 0 ? "+" : ""}${Number(g.game_delta).toFixed(2)}` : "";
        return `${esc(g.opponent)} ${m}${gd}`;
      })
      .join(" · ");
    return `
      <div class="q-slate-prior">
        <p class="q-slate-prior-head"><strong>2026 preseason on same spine</strong> · ${prior.record?.wins ?? "—"}–${prior.record?.losses ?? "—"} · Δ <strong class="${d >= 0 ? "is-pos" : "is-neg"}">${d >= 0 ? "+" : ""}${d.toFixed(2)}</strong>${Number.isFinite(per) ? ` <span class="muted">(${per >= 0 ? "+" : ""}${per.toFixed(2)}/game)</span>` : ""}</p>
        <p class="q-slate-prior-games muted">${games || "Orem · Cedar · Hillcrest · Cyprus · Morgan"}</p>
        ${vsLine ? `<p class="q-slate-prior-vs">${vsLine} See the <button type="button" class="q-text-link" data-q-panel="y2026">2026</button> tab for codes.</p>` : ""}
      </div>`;
  }

  function renderPreseason2026(allTeams) {
    const pack = root.PRESEASON_2026;
    if (!pack || !Array.isArray(pack.games)) {
      return `<section class="q-y2026"><p class="muted">2026 preseason data not loaded.</p></section>`;
    }
    const byName = new Map((allTeams || []).map((t) => [t.t, t]));
    const imp = pack.impact || {};
    const d = Number(imp.rating_delta);
    const rows = pack.games
      .map((g, i) => {
        const team = byName.get(g.opponent);
        const mLabel = g.margin > 0 ? `+${g.margin}` : String(g.margin);
        const tiles = team ? codeTiles(team, { hint: false }) : `<p class="muted">No 2027 code for ${esc(g.opponent)}.</p>`;
        return `
          <article class="q-y2026-game">
            <div class="q-y2026-game-top">
              <div>
                <h4 class="q-y2026-opp">${i + 1}. ${esc(g.opponent)}${team?.code ? ` <code class="q-code-sm ${quadBadgeClass(team.q)}">${esc(team.code)}</code>` : ""}</h4>
                <p class="q-y2026-meta">${esc(g.date)} · ${esc(g.venue || "")} · ${esc(g.score)} <span class="q-num ${g.margin > 0 ? "is-pos" : ""}">(${esc(mLabel)})</span>${team ? ` · ${esc(quadShort(team.q))}` : ""}</p>
              </div>
            </div>
            ${tiles}
            ${g.coach_note ? `<p class="q-y2026-note">${esc(g.coach_note)}</p>` : ""}
          </article>`;
      })
      .join("");

    return `
      <section class="q-y2026" aria-label="2026 preseason">
        <div class="q-y2026-head">
          <h3>2026 Preseason</h3>
          <p class="muted">${esc(pack.note || "")}</p>
        </div>
        <div class="q-stat-strip" aria-label="2026 preseason rating impact">
          <div><span>Record</span><strong>${imp.record?.wins ?? 5}–${imp.record?.losses ?? 0}</strong></div>
          <div><span>Rating w/ slate</span><strong>${Number(imp.rating_with).toFixed(2)}</strong></div>
          <div><span>Without those 5</span><strong>${Number(imp.rating_without).toFixed(2)}</strong></div>
          <div><span>Δ Rating</span><strong class="${d >= 0 ? "is-pos" : "is-neg"}">${d >= 0 ? "+" : ""}${d.toFixed(2)}</strong></div>
        </div>
        <p class="q-y2026-codes-lead">Today’s <strong>2027 codes</strong> for those same opponents — how the slate would grade now:</p>
        ${rows}
      </section>`;
  }

  function slateNeighborLine(r) {
    const after = Array.isArray(r.standings_after) ? r.standings_after : [];
    const me = after.find((row) => row.team === "Brighton") || after.find((row) => row.rank === r.rank_after);
    if (!me) return "";
    const above = after.find((row) => row.rank === me.rank - 1);
    const below = after.find((row) => row.rank === me.rank + 1);
    const parts = [];
    if (above) {
      const gap = (above.rating ?? 0) - (me.rating ?? 0);
      parts.push(`#${above.rank} ${above.team} is ${gap.toFixed(2)} pts ahead`);
    }
    if (below) {
      const gap = (me.rating ?? 0) - (below.rating ?? 0);
      parts.push(`#${below.rank} ${below.team} is ${gap.toFixed(2)} pts behind`);
    }
    return parts.length ? parts.join(" · ") : "";
  }

  function renderSlateImpact(r) {
    const dClass = r.rating_delta > 0.05 ? "is-pos" : r.rating_delta < -0.05 ? "is-neg" : "";
    const wins = r.record?.wins ?? (r.games || []).filter((g) => g.margin > 0 || String(g.score || "").includes("won on PKs")).length;
    const losses = r.record?.losses ?? Math.max(0, (r.games || []).length - wins);
    const cappedN = r.record?.capped_margins ?? (r.games || []).filter((g) => Math.abs(g.margin) > 4).length;
    const prior = r.prior_preseason || null;
    const perGame = Number(r.rating_delta_per_game);
    const spineLabel = r.spine?.label || "2027 Region 5 (8–2)";
    const byName = new Map(((root.QUADRANTS_DATA && root.QUADRANTS_DATA.teams) || []).map((t) => [t.t, t]));
    const gameRows = (r.games || [])
      .map((g, i) => {
        const m = Number(g.margin);
        const mLabel = Number.isFinite(m) ? (m > 0 ? `+${m}` : String(m)) : "—";
        const mClass = m > 0 ? "is-pos" : m < 0 ? "is-neg" : "";
        const capped = Number.isFinite(m) && Math.abs(m) > 4;
        const gd = Number(g.game_delta);
        const gdLabel = Number.isFinite(gd) ? `${gd >= 0 ? "+" : ""}${gd.toFixed(2)}` : "—";
        const gdClass = Number.isFinite(gd) ? (gd > 0.02 ? "is-pos" : gd < -0.02 ? "is-neg" : "") : "";
        const team = byName.get(g.opponent);
        const tiles = team ? codeTiles(team, { hint: false }) : "";
        return `
          <tr class="q-slate-game">
            <td class="q-slate-n">${i + 1}</td>
            <td>
              <div class="q-td-team">${esc(g.opponent)}${team?.code ? ` <code class="q-code-sm">${esc(team.code)}</code>` : ""}</div>
              <div class="q-td-sub">${esc(g.score || "")}${capped ? " · capped at 4" : ""}</div>
              ${tiles}
            </td>
            <td class="q-num ${mClass}">${esc(mLabel)}</td>
            <td class="q-num ${gdClass}">${esc(gdLabel)}</td>
          </tr>`;
      })
      .join("");

    const priorDelta = prior && prior.rating_delta != null ? Number(prior.rating_delta) : null;
    const priorPer = prior && prior.rating_delta_per_game != null ? Number(prior.rating_delta_per_game) : null;

    return `
      <div class="q-slate-result" aria-live="polite">
        <p class="q-slate-headline">${esc(slateHeadline(r))}</p>
        <div class="q-stat-strip">
          <div><span>Slate W–L</span><strong>${wins}–${losses}</strong></div>
          <div><span>On ${esc(spineLabel)}</span><strong>${r.rating_before.toFixed(2)} → ${r.rating_after.toFixed(2)}</strong></div>
          <div><span>Δ This slate</span><strong class="${dClass}">${r.rating_delta >= 0 ? "+" : ""}${r.rating_delta.toFixed(2)}</strong>${Number.isFinite(perGame) ? `<small class="q-stat-sub">${perGame >= 0 ? "+" : ""}${perGame.toFixed(2)}/game</small>` : ""}</div>
          <div><span>Δ 2026 pre</span><strong class="${priorDelta == null ? "" : priorDelta >= 0 ? "is-pos" : "is-neg"}">${priorDelta == null ? "—" : `${priorDelta >= 0 ? "+" : ""}${priorDelta.toFixed(2)}`}</strong>${priorPer != null ? `<small class="q-stat-sub">${priorPer >= 0 ? "+" : ""}${priorPer.toFixed(2)}/game</small>` : ""}</div>
        </div>
        ${priorPreseasonBlock(prior)}
        <h4 class="q-slate-breakdown-h">Game-by-game impact</h4>
        <div class="q-slate-wrap">
          <table class="q-slate-table q-slate-breakdown">
            <thead><tr><th>#</th><th>Result</th><th class="q-num">Marg</th><th class="q-num">Δ</th></tr></thead>
            <tbody>${gameRows}</tbody>
          </table>
        </div>
        <p class="muted q-slate-note">Spine = <strong>${esc(spineLabel)}</strong> (Brighton’s real games replaced). Δ per game = leave-one-out on that spine + this slate. 2026 preseason uses the same spine so 5 vs 7 compares on total and /game. Scorer caps margin at 4${cappedN ? ` (${cappedN} above cap)` : ""}.</p>
      </div>`;
  }

  function renderSlate(all) {
    ensureSlate();
    const names = all
      .slice()
      .sort((a, b) => a.t.localeCompare(b.t))
      .map((t) => t.t);
    const filled = st.slate.filter((s) => s.opp).length;
    const rows = st.slate
      .map((slot, i) => {
        const opts = [
          `<option value="">— pick school —</option>`,
          ...names.map(
            (n) =>
              `<option value="${esc(n)}" ${slot.opp === n ? "selected" : ""}>${esc(n)}</option>`
          ),
        ].join("");
        return `
          <tr>
            <td class="q-slate-n">${i + 1}</td>
            <td>
              <select class="q-slate-opp" data-q-slate-opp="${i}" aria-label="Slate opponent ${i + 1}">
                ${opts}
              </select>
            </td>
            <td>
              <input type="number" class="q-slate-margin" data-q-slate-margin="${i}" value="${Number(slot.margin)}" step="1" inputmode="numeric" aria-label="Margin vs opponent ${i + 1}" />
            </td>
          </tr>`;
      })
      .join("");

    let resultHtml = "";
    if (st.slateBusy) {
      resultHtml = `<p class="muted q-slate-status">Calculating impact…</p>`;
    } else if (st.slateError) {
      resultHtml = `<p class="q-slate-error">${esc(st.slateError)}</p>`;
    } else if (st.slateResult) {
      resultHtml = renderSlateImpact(st.slateResult);
    }

    return `
      <section class="q-slate" id="q-slate" aria-label="7-game non-region slate">
        <div class="q-slate-head">
          <h3>7-Game Slate <span class="q-slate-count">${filled}/${SLATE_N}</span></h3>
          <div class="q-slate-head-actions">
            <button type="button" class="q-chip" data-q-slate-fill-top>Fill Top 7</button>
            <button type="button" class="q-chip" data-q-slate-clear>Clear</button>
          </div>
        </div>
        <p class="muted q-slate-lead">Predicted margin only (+2 = win by 2, −2 = lose by 2). Then tap Calc Impact.</p>
        <div class="q-slate-wrap">
          <table class="q-slate-table">
            <thead><tr><th>#</th><th>Opponent</th><th>Margin</th></tr></thead>
            <tbody>${rows}</tbody>
          </table>
        </div>
        <div class="q-slate-actions">
          <button type="button" class="btn btn-primary q-slate-calc" data-q-slate-calc ${st.slateBusy || filled < SLATE_N ? "disabled" : ""}>${st.slateBusy ? "Calculating…" : "Calc Impact"}</button>
        </div>
        ${resultHtml}
      </section>`;
  }

  function renderCompare(all) {
    const picks = st.compare.map((n) => all.find((x) => x.t === n)).filter(Boolean);
    if (!picks.length) return "";

    // [label, cell renderer, best-value key (or null), direction]
    const defs = [
      ["Class · Region", (t) => `${esc(t.c27)} · ${esc(t.r27)}`, null],
      ["Distance from Brighton", (t) => (t.mi == null ? "n/a" : `${t.loc === "approx" ? "≈ " : ""}${Math.round(t.mi)} mi`), "mi", "low"],
      ["Code", (t) => `<code class="q-code-sm ${quadBadgeClass(t.q)}">${esc(t.code)}</code>`, null],
      ["Quadrant", (t) => esc(quadShort(t.q)), null],
      ["2027 Forecast", (t) => t.fc.toFixed(1), "fc", "high"],
      ["Win odds", (t) => `${t.pw}%`, "pw", "high"],
      ["Expected lift", (t) => `${t.ev >= 0 ? "+" : ""}${t.ev.toFixed(3)}`, "ev", "high"],
      ["Rating impact (win by 4)", (t) => (t.bw == null ? "n/a" : `${t.bw >= 0 ? "+" : ""}${Number(t.bw).toFixed(2)}`), "bw", "high"],
      ["Upset cost (lower = safer)", (t) => Number(t.dn).toFixed(3), "dn", "low"],
      ["Steady (grade · RMS)", (t) => `${esc(t.stab)} · ${t.rms.toFixed(1)}`, "rms", "low"],
      ["Robust (of 4)", (t) => `${t.rob}/4`, "rob", "high"],
      ["Top 30 rank", (t) => (t.top30 ? `#${t.top30}` : "—"), "top30", "low"],
      ["Ratings 23–26", (t) => esc(t.hist), null],
    ];

    const bestFor = (key, dir) => {
      const vals = picks
        .map((t) => (key === "top30" && !t[key] ? null : t[key]))
        .filter((v) => typeof v === "number");
      if (vals.length < 2) return null;
      const best = dir === "high" ? Math.max(...vals) : Math.min(...vals);
      if (vals.every((v) => v === best)) return null;
      return best;
    };

    const headers = picks
      .map(
        (t) => `<th scope="col"><span>${esc(t.t)}</span>
          <button type="button" class="q-cmp-remove" data-q-cmp-remove="${esc(t.t)}" aria-label="Remove ${esc(t.t)} from compare">×</button></th>`
      )
      .join("");

    const body = defs
      .map(([label, render, key, dir]) => {
        const best = key ? bestFor(key, dir) : null;
        const cells = picks
          .map((t) => {
            const raw = key === "top30" && !t[key] ? null : t[key];
            const isBest = best !== null && raw === best;
            return `<td class="${isBest ? "is-best" : ""}">${render(t)}</td>`;
          })
          .join("");
        return `<tr><th scope="row">${esc(label)}</th>${cells}</tr>`;
      })
      .join("");

    const hint =
      picks.length < 2
        ? `<p class="muted q-compare-note">Add at least one more school from the List (+ Compare on each row).</p>`
        : `<p class="muted q-compare-note">Best value per row is highlighted. Distance is straight-line from Brighton High School (≈ = approximate location).</p>`;

    return `
      <section class="q-compare" aria-label="Compare schools">
        <div class="q-compare-head">
          <h3>Compare (${picks.length} of 4)</h3>
          <div class="q-compare-head-actions">
            <button type="button" class="q-chip" data-q-panel="list">Add from List</button>
            <button type="button" class="q-chip" data-q-cmp-clear>Clear</button>
          </div>
        </div>
        <div class="q-compare-wrap">
          <table class="q-compare-table">
            <thead><tr><th scope="col"></th>${headers}</tr></thead>
            <tbody>${body}</tbody>
          </table>
        </div>
        ${hint}
      </section>`;
  }

  function renderCompareEmpty() {
    return `
      <section class="q-compare q-compare-empty" aria-label="Compare schools">
        <div class="q-compare-head">
          <h3>Compare</h3>
          <button type="button" class="q-chip" data-q-panel="list">Open List</button>
        </div>
        <p class="muted q-compare-hint">Tap <strong>+ Compare</strong> on schools in the List (up to 4). Then come back here for the side-by-side.</p>
      </section>`;
  }

  function renderPanelNav() {
    const cmpN = st.compare.length;
    const slateN = slateFilledCount();
    return `
      <nav class="q-jump" aria-label="Panels">
        ${PANELS.map((p) => {
          const on = st.panel === p.id ? "is-on" : "";
          let badge = "";
          if (p.id === "compare" && cmpN) badge = `<span class="q-nav-badge">${cmpN}</span>`;
          if (p.id === "slate" && slateN) badge = `<span class="q-nav-badge">${slateN}</span>`;
          return `<button type="button" class="${on}" data-q-panel="${p.id}" aria-current="${st.panel === p.id ? "page" : "false"}">${esc(p.label)}${badge}</button>`;
        }).join("")}
      </nav>`;
  }

  function render(rootEl, tabsHtml) {
    if (!rootEl) return;
    const data = root.QUADRANTS_DATA;
    if (!data || !Array.isArray(data.teams)) {
      rootEl.innerHTML = `<div class="shots-admin shots-prep">${tabsHtml || ""}<p class="empty-state">Quadrant data not loaded.</p></div>`;
      return;
    }

    const rows = filteredTeams(data.teams);
    const selObj = st.selected ? data.teams.find((x) => x.t === st.selected) || null : null;

    const quadBtns = [
      ["all", "All"],
      ["Leaders", "Leaders"],
      ["High-Variance Bets", "High-Var"],
      ["Steady Dev / Low Lift", "Steady"],
      ["Avoid / Volatile", "Avoid"],
    ]
      .map(
        ([k, lbl]) =>
          `<button type="button" class="q-chip ${st.quad === k ? "is-on" : ""}" data-q-quad="${esc(k)}">${lbl}</button>`
      )
      .join("");
    const shortcutBtns = [
      `<button type="button" class="q-chip ${st.preset === "top30" ? "is-on" : ""}" data-q-preset="top30">Top 30</button>`,
      `<button type="button" class="q-chip ${st.preset === "leads" ? "is-on" : ""}" data-q-preset="leads">Leads</button>`,
      `<button type="button" class="q-chip ${!st.hideR5 ? "is-on" : ""}" data-q-toggle="hideR5" aria-pressed="${!st.hideR5 ? "true" : "false"}">${st.hideR5 ? "+ Reg 5" : "Reg 5"}</button>`,
    ].join("");

    const listRows = rows
      .map((r) => {
        const inCmp = st.compare.includes(r.t);
        const onSlate = st.slate.some((s) => s.opp === r.t);
        const lift = `${r.ev >= 0 ? "+" : ""}${r.ev.toFixed(2)}`;
        return `
          <li class="q-school ${r.t === st.selected ? "is-selected" : ""}">
            <button type="button" class="q-school-main" data-q-pick="${esc(r.t)}">
              <div class="q-school-top">
                <div class="q-school-name">${r.top30 ? `<span class="q-rank">#${r.top30}</span> ` : ""}${esc(r.t)}</div>
                <code class="q-code-sm ${quadBadgeClass(r.q)}">${esc(r.code)}</code>
              </div>
              <div class="q-school-meta">${esc(r.c27)} · ${esc(r.r27)} · ${esc(miLabel(r))}${r.tag ? ` · ${esc(r.tag)}` : ""}</div>
              <div class="q-school-metrics" aria-label="Win percent, expected lift, steadiness, risk">
                <div class="q-metric"><span>Win %</span><strong>${r.pw}%</strong></div>
                <div class="q-metric"><span>Lift</span><strong class="${r.ev >= 0 ? "is-pos" : "is-neg"}">${lift}</strong></div>
                <div class="q-metric"><span>Steady</span><strong>${esc(r.stab)} <span class="q-metric-sub">${r.rms.toFixed(1)}</span></strong></div>
                <div class="q-metric"><span>Risk</span><strong>${esc(String(r.code || "").charAt(3) || "—")} <span class="q-metric-sub">${Number(r.dn).toFixed(2)}</span></strong></div>
              </div>
            </button>
            <div class="q-school-actions">
              <button type="button" class="q-chip ${inCmp ? "is-on" : ""}" data-q-cmp-add="${esc(r.t)}">${inCmp ? "✓ Compare" : "+ Compare"}</button>
              <button type="button" class="q-chip ${onSlate ? "is-on" : ""}" data-q-slate-add="${esc(r.t)}">${onSlate ? "✓ Slate" : "+ Slate"}</button>
            </div>
          </li>`;
      })
      .join("");

    const sortLabel = SORT_LABELS[st.sort] || SORT_LABELS.top30;
    if (!PANELS.some((p) => p.id === st.panel)) st.panel = "chart";

    const filtersHtml = `
      <div class="q-filters">
        ${renderCodeDials()}
        <div class="q-chip-row q-chip-row-scroll" role="group" aria-label="Quadrant and shortcuts">
          ${quadBtns}
          <span class="q-chip-sep" aria-hidden="true"></span>
          ${shortcutBtns}
        </div>
      </div>`;

    const faqHtml = `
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
              (it) => !fq || `${it.q} ${faqText(it)} ${it.tags}`.toLowerCase().includes(fq)
            );
            if (!items.length) {
              return `<p class="muted" style="font-size:0.82rem;padding:0.5rem 0;">No matching definitions.</p>`;
            }
            return items
              .map(
                (it) => `
              <details class="q-faq-item" ${st.faqOpenAll || fq ? "open" : ""}>
                <summary>${esc(it.q)}</summary>
                <div class="q-faq-body">${faqBody(it)}</div>
              </details>`
              )
              .join("");
          })()}
        </div>
      </section>`;

    let panelHtml = "";
    if (st.panel === "chart") {
      panelHtml = `
        <section class="q-plot-card" aria-label="Quadrant chart">
          ${buildPlotSvg(rows, data)}
          <p class="q-plot-caption">${rows.length} school${rows.length === 1 ? "" : "s"} · ▲ 6A · ■ 5A · ● 4A/other · ◇ Region 5${st.compare.length ? " · dashed ring = in compare" : ""}</p>
        </section>
        ${renderDetailCard(selObj)}`;
    } else if (st.panel === "list") {
      panelHtml = `
        <section class="q-school-list-block" aria-label="Schools">
          <div class="q-list-head">
            <div>
              <h3 class="q-list-title">${rows.length} school${rows.length === 1 ? "" : "s"}</h3>
              <p class="q-list-sort">Sorted by ${esc(sortLabel)}</p>
            </div>
          </div>
          <div class="q-search-row">
            <input type="search" id="q-search" class="q-search" placeholder="Search school, region, code…" value="${esc(st.search)}" aria-label="Search schools" />
            <select id="q-sort" class="q-sort" aria-label="Sort by">
              <option value="top30" ${st.sort === "top30" ? "selected" : ""}>Top 30 rank</option>
              <option value="ev" ${st.sort === "ev" ? "selected" : ""}>Expected lift</option>
              <option value="rms" ${st.sort === "rms" ? "selected" : ""}>Steadiest first</option>
              <option value="pw" ${st.sort === "pw" ? "selected" : ""}>Win %</option>
              <option value="fc" ${st.sort === "fc" ? "selected" : ""}>2027 forecast</option>
              <option value="mi" ${st.sort === "mi" ? "selected" : ""}>Closest first</option>
              <option value="name" ${st.sort === "name" ? "selected" : ""}>A–Z</option>
            </select>
          </div>
          ${
            listRows
              ? `<ul class="q-school-list">${listRows}</ul>`
              : `<p class="muted q-list-empty">No schools match these filters.</p>`
          }
        </section>
        ${renderDetailCard(selObj)}`;
    } else if (st.panel === "compare") {
      panelHtml = st.compare.length ? renderCompare(data.teams) : renderCompareEmpty();
    } else if (st.panel === "slate") {
      panelHtml = renderSlate(data.teams);
    } else if (st.panel === "y2026") {
      panelHtml = renderPreseason2026(data.teams);
    } else {
      panelHtml = faqHtml;
    }

    rootEl.innerHTML = `
      <div class="shots-admin shots-prep quadrants-page">
        ${tabsHtml || ""}
        <div class="q-head">
          <h2>2027 Opponent Quadrants</h2>
          <p class="muted q-sub">${esc(data.note)}</p>
        </div>
        ${st.panel === "y2026" || st.panel === "defs" ? "" : filtersHtml}
        ${st.toast ? `<p class="q-toast" role="status">${esc(st.toast)}</p>` : ""}
        <div class="q-panel" data-panel="${esc(st.panel)}">${panelHtml}</div>
        ${renderPanelNav()}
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
        if (key === "hideR5") st.hideR5 = !st.hideR5;
        st.toast = "";
        render(rootEl, tabsHtml);
      });
    });
    rootEl.querySelectorAll("[data-q-panel]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.getAttribute("data-q-panel");
        if (!id || !PANELS.some((p) => p.id === id)) return;
        st.panel = id;
        st.toast = "";
        st.codeDialOpen = null;
        render(rootEl, tabsHtml);
        window.scrollTo({ top: 0, behavior: "smooth" });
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
    rootEl.querySelectorAll("[data-q-dial-open]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const i = Number(btn.getAttribute("data-q-dial-open"));
        if (!Number.isFinite(i)) return;
        st.codeDialOpen = st.codeDialOpen === i ? null : i;
        render(rootEl, tabsHtml);
      });
    });
    rootEl.querySelectorAll("[data-q-dial-check]").forEach((box) => {
      box.addEventListener("change", (e) => {
        e.stopPropagation();
        ensureCodeDial();
        const i = Number(box.getAttribute("data-q-dial-check"));
        const val = box.value;
        if (!Number.isFinite(i) || i < 0 || i > 4) return;
        const set = new Set(st.codeDial[i]);
        if (box.checked) set.add(val);
        else set.delete(val);
        // Keep option order
        st.codeDial[i] = CODE_DIALS[i].opts.filter((o) => set.has(o));
        render(rootEl, tabsHtml);
      });
    });
    rootEl.querySelectorAll("[data-q-dial-all]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const i = Number(btn.getAttribute("data-q-dial-all"));
        ensureCodeDial();
        if (!Number.isFinite(i) || !CODE_DIALS[i]) return;
        st.codeDial[i] = CODE_DIALS[i].opts.slice();
        render(rootEl, tabsHtml);
      });
    });
    rootEl.querySelectorAll("[data-q-dial-none]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const i = Number(btn.getAttribute("data-q-dial-none"));
        ensureCodeDial();
        if (!Number.isFinite(i)) return;
        st.codeDial[i] = [];
        render(rootEl, tabsHtml);
      });
    });
    rootEl.querySelector("[data-q-dial-done]")?.addEventListener("click", () => {
      st.codeDialOpen = null;
      render(rootEl, tabsHtml);
    });
    rootEl.querySelector("[data-q-dial-clear]")?.addEventListener("click", () => {
      st.codeDial = Array.from({ length: CODE_DIALS.length }, () => []);
      st.codeDialOpen = null;
      render(rootEl, tabsHtml);
    });
    rootEl.querySelectorAll("[data-q-cmp-add]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        toggleCompare(btn.getAttribute("data-q-cmp-add"));
        render(rootEl, tabsHtml);
      });
    });
    rootEl.querySelectorAll("[data-q-cmp-remove]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const name = btn.getAttribute("data-q-cmp-remove");
        st.compare = st.compare.filter((n) => n !== name);
        render(rootEl, tabsHtml);
      });
    });
    rootEl.querySelector("[data-q-cmp-clear]")?.addEventListener("click", () => {
      st.compare = [];
      render(rootEl, tabsHtml);
    });

    // 7-game slate
    rootEl.querySelectorAll("[data-q-slate-opp]").forEach((sel) => {
      sel.addEventListener("change", (e) => {
        const i = Number(sel.getAttribute("data-q-slate-opp"));
        if (!Number.isFinite(i) || !st.slate[i]) return;
        st.slate[i].opp = e.target.value || "";
        st.slateResult = null;
        st.slateError = "";
        render(rootEl, tabsHtml);
      });
    });
    rootEl.querySelectorAll("[data-q-slate-margin]").forEach((inp) => {
      inp.addEventListener("change", (e) => {
        const i = Number(inp.getAttribute("data-q-slate-margin"));
        if (!Number.isFinite(i) || !st.slate[i]) return;
        const v = Number(e.target.value);
        st.slate[i].margin = Number.isFinite(v) ? Math.round(v) : 2;
        st.slateResult = null;
        st.slateError = "";
        // Don't re-render on every margin tweak — keeps focus; just clear stale result display
        const status = rootEl.querySelector(".q-slate-result, .q-slate-error");
        if (status) status.remove();
        const calc = rootEl.querySelector("[data-q-slate-calc]");
        const filled = st.slate.filter((s) => s.opp).length;
        if (calc) calc.disabled = st.slateBusy || filled < SLATE_N;
      });
    });
    rootEl.querySelectorAll("[data-q-slate-add]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        tryAddToSlate(btn.getAttribute("data-q-slate-add"));
        render(rootEl, tabsHtml);
      });
    });
    rootEl.querySelector("[data-q-slate-fill-top]")?.addEventListener("click", () => {
      fillSlateFromTop30(data.teams);
      render(rootEl, tabsHtml);
    });
    rootEl.querySelector("[data-q-slate-clear]")?.addEventListener("click", () => {
      st.slate = Array.from({ length: SLATE_N }, emptySlateSlot);
      st.slateResult = null;
      st.slateError = "";
      render(rootEl, tabsHtml);
    });
    rootEl.querySelector("[data-q-slate-calc]")?.addEventListener("click", async () => {
      ensureSlate();
      // Pull latest margin values from the DOM (change events may not have flushed)
      rootEl.querySelectorAll("[data-q-slate-margin]").forEach((inp) => {
        const i = Number(inp.getAttribute("data-q-slate-margin"));
        if (!Number.isFinite(i) || !st.slate[i]) return;
        const v = Number(inp.value);
        st.slate[i].margin = Number.isFinite(v) ? Math.round(v) : 2;
      });
      const games = st.slate.map((s) => ({ opponent: s.opp, margin: s.margin }));
      if (games.some((g) => !g.opponent) || games.length !== SLATE_N) {
        st.slateError = "Fill all 7 opponent slots before calculating.";
        render(rootEl, tabsHtml);
        return;
      }
      const uniq = new Set(games.map((g) => g.opponent));
      if (uniq.size !== SLATE_N) {
        st.slateError = "Each of the 7 opponents must be different.";
        render(rootEl, tabsHtml);
        return;
      }
      const api = root.ShotAPI;
      if (!api || typeof api.mpWhatIf !== "function") {
        st.slateError = "Scenarios API is not loaded. Sign in with the staff PIN and reload.";
        render(rootEl, tabsHtml);
        return;
      }
      st.slateBusy = true;
      st.slateError = "";
      st.slateResult = null;
      render(rootEl, tabsHtml);
      try {
        const res = await api.mpWhatIf({ mode: "slate", games });
        if (!res.ok) {
          st.slateError = res.error || "Calc Impact failed.";
        } else {
          const body = res.data || {};
          const r = body.result || {};
          const baseline = body.baseline || {};
          st.slateResult = {
            rating_before: Number(r.rating_before) || 0,
            rating_after: Number(r.rating_after) || 0,
            rating_delta: Number(r.rating_delta) || 0,
            rating_delta_per_game: Number(r.rating_delta_per_game),
            rank_before: Number(r.rank_before) || 0,
            rank_after: Number(r.rank_after) || 0,
            rank_delta: Number(r.rank_delta) || 0,
            as_of: body.as_of || null,
            classification: baseline.classification || null,
            record: r.record || null,
            games: r.games || [],
            standings_before: r.standings_before || baseline.standings || [],
            standings_after: r.standings_after || [],
            prior_preseason: body.prior_preseason || null,
            spine: body.spine || baseline.spine || null,
          };
        }
      } catch (err) {
        st.slateError = err && err.message ? err.message : "Calc Impact failed.";
      }
      st.slateBusy = false;
      render(rootEl, tabsHtml);
      rootEl.querySelector(".q-slate")?.scrollIntoView({ block: "nearest" });
    });
    rootEl.querySelectorAll("[data-q-pick]").forEach((el) => {
      el.addEventListener("click", () => {
        st.selected = el.getAttribute("data-q-pick") || st.selected;
        st.toast = "";
        render(rootEl, tabsHtml);
        if (st.panel === "chart") {
          rootEl.querySelector(".q-detail")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
        }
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
