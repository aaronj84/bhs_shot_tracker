#!/usr/bin/env python3
"""Generate Ryan's 2027 Scheduling PDF Spec, Printable HTML (for PDF render), and Shot Tracker quadrants-data.js.

Single source of truth: reads E03 + E04 verified JSON artifacts and emits:
  1. maxprep/research/scheduling-2027/RYAN_2027_PDF_SPEC_AND_DATA.md  (Deliverable 1)
  2. maxprep/research/scheduling-2027/Brighton_2027_Scheduling_Guide_for_Ryan.html  (for Deliverable 2 PDF)
  3. quadrants-data.js  (data payload for Deliverable 3 Shot Tracker Prep -> Quadrants tab)
"""
from __future__ import annotations

import html
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
RES = REPO / "maxprep" / "research" / "scheduling-2027"
E03_PATH = RES / "results" / "e03-2026-12-11-multiyear-forecast.json"
E04_PATH = RES / "results" / "e04-2026-12-11-portfolios-and-2027-draft.json"

SPEC_OUT = RES / "RYAN_2027_PDF_SPEC_AND_DATA.md"
HTML_OUT = RES / "Brighton_2027_Scheduling_Guide_for_Ryan.html"
JS_DATA_OUT = REPO / "quadrants-data.js"


def rec_score(o: dict) -> float:
    tier_bonus = {
        1: 0.30,
        2: 0.24,
        3: 0.16,
        4: 0.14,
        5: 0.02,
        6: -0.05,
        7: -0.30,
        8: -0.40,
        9: -0.60,
    }.get(o["tier_2027"], -0.50)
    rms = o["yoy_rms"] if o["yoy_rms"] is not None else 7.5
    return o["ev_delta"] + tier_bonus - 0.014 * min(rms, 12.0) + 0.025 * o["robust_top3_count"]


def quadrant_of(o: dict) -> str:
    ev = o["ev_delta"]
    rms = o["yoy_rms"] if o["yoy_rms"] is not None else 9.0
    if ev >= 0.15 and rms <= 6.0:
        return "Leaders"
    if ev >= 0.15 and rms > 6.0:
        return "High-Variance Bets"
    if ev < 0.15 and rms <= 6.0:
        return "Steady Dev / Low Lift"
    return "Avoid / Volatile"


# ---------------------------------------------------------------------------
# Coach-facing rationale copy (no statistics jargon). Numbers live in the stat strip.
# ---------------------------------------------------------------------------
CONTEXT_NOTE = {
    "West Field": "Our most dependable 5A pick: a steady program that gives us a clean, winnable game while still adding rating.",
    "East": "Salt Lake 4A with real rating upside and a program we can count on. An easy trip for our families.",
    "Uintah": "A strong, steady 4A program. The Vernal drive makes this one far more attractive as a Brighton home game.",
    "Mountain View": "Nearby Utah County 4A power. A good way to sharpen our attack without facing 6A competition.",
    "Wasatch": "Heber 4A that has been consistently good for four years. A manageable trip for a non-region game.",
    "Sky View": "Cache Valley 4A with a consistently strong program. A high-return game with very little downside.",
    "Cedar": "Our Southern Utah anchor. Pairing this with Cedar City's other opponents makes a strong two-game trip.",
    "Timpanogos": "Nearby 5A (moved up from 4A) and a strong test. Expect a team that has been reliable across four years.",
    "Timpview": "Forgiving 5A option in Provo. It stays playable even in our tougher coaching downside scenario, so it's a good fallback.",
    "Salem Hills": "Steady Utah County 5A. A dependable, winnable game that still counts toward our rating.",
    "Bonneville": "Northern 4A (moved down from 5A). A strong, winnable test with a fairly steady program.",
    "Stansbury": "Tooele Valley 4A. A winnable game with a manageable drive and a program that's held steady.",
    "Ridgeline": "Steady 5A (moved up from 4A) with an excellent consistency record. A challenging but predictable game with no 6A overlap.",
    "Crimson Cliffs": "Our early-season lead. A strong Washington County test now that could become a top-tier target if they slip a little.",
    "Viewmont": "Davis County 5A. Very winnable and a good developmental game.",
    "Box Elder": "A strong 5A with a lot of rating upside. Their results have swung widely, so expect a different team than last year.",
    "Pleasant Grove": "Utah County 5A with strong upside. Their program bounces around from year to year, so scout the current roster.",
    "Springville": "Utah County 5A with real upside, but their results have been up and down for four years.",
    "Spanish Fork": "A good Utah County 5A win with a high chance of a lopsided result. Their program has big year-to-year swings.",
    "Desert Hills": "Our top St. George partner for the Cedar trip (5A, moved up from 4A). Big rating upside, but a volatile program.",
    "Snow Canyon": "Alternate St. George trip partner. A strong test, but their results have swung a lot.",
    "Mountain Crest": "Big rating upside in 4A, but their results have been the most erratic on our list: a breakout 2024, then a much quieter 2026.",
    "Manti": "A top 3A program with real rating upside. The Sanpete drive makes it a lower practical priority.",
    "Judge Memorial Catholic": "Salt Lake 3A (moved down from 4A). Convenient and a strong rating return, though their results have been uneven.",
    "Carbon": "A strong 3A program with a near-certain win. The trip to Price makes it most practical as a home or neutral-site game.",
    "Ogden": "Strong 3A with rating upside, but their results have been very erratic from one year to the next.",
    "Canyon View": "Cedar City 3A and a near-certain win. An easy second game if we're already building a Cedar City trip.",
    "Morgan": "4A (moved up from 3A) and a confidence builder. A familiar 2026 opponent, but their results have swung a lot.",
    "Waterford": "Local Sandy 2A. A close-to-home confidence game, though their results have been erratic.",
    "Maeser Prep Academy": "Utah County 3A (moved up from 2A). A steady, confidence-building win.",
    "Cyprus": "Not recommended. Cyprus has been a rating drag: even a win does little for our rating, and a loss would hurt it.",
    "Highland": "Local Salt Lake 4A. A near-certain win and a good confidence game, but it won't add much to our rating.",
    "Park City": "Region 5 game (two meetings). It counts toward our in-region schedule, not the non-region slots.",
    "Olympus": "Region 5 6A game (two meetings). Doubles as a postseason preview, so treat it as in-region prep.",
    "Hillcrest": "Region 5 game. It counts toward our in-region schedule.",
    "Alta": "Region 5 game. It counts toward our in-region schedule.",
    "Skyline": "Region 5 game. It counts toward our in-region schedule.",
    "Bountiful": "Only worth booking if you're confident they've slipped. If they're still strong, the rating math works against us.",
    "Lone Peak": "A top-ranked 6A program in the state. Avoid unless we want a playoff-level rehearsal.",
}

QUAD_SUMMARY = {
    "Leaders": "A priority booking: good rating upside and a program we can count on.",
    "High-Variance Bets": "A high-upside option, but hard to predict, so it could be a great game or a rough one.",
    "Steady Dev / Low Lift": "A predictable, low-risk game that suits confidence and development, though it won't move our rating much.",
    "Avoid / Volatile": "Usually a skip: the rating math works against us, and/or the program is unpredictable.",
}


def _win_words(pw: float) -> str:
    if pw >= 97:
        return "almost a sure win"
    if pw >= 90:
        return "a heavy favorite"
    if pw >= 80:
        return "a clear favorite"
    if pw >= 65:
        return "a likely win, but not a lock"
    if pw >= 50:
        return "a real test with a fair chance to lose"
    return "more likely to beat us"


def _growth_words(ev: float) -> str:
    if ev >= 0.30:
        return "winning would meaningfully lift our rating"
    if ev >= 0.15:
        return "winning would solidly lift our rating"
    if ev >= 0.05:
        return "winning would give our rating a small boost"
    if ev >= -0.05:
        return "the rating impact is roughly neutral"
    return "even a win could cost us rating"


def _program_words(grade: str) -> str:
    return {
        "A": "steady, about the same level from year to year",
        "B": "steady, with only small changes from year to year",
        "C": "fairly steady, with occasional dips",
        "D": "up and down some from year to year",
        "E": "volatile, so their 2027 team could look quite different from 2026",
        "F": "very volatile, with big swings from one season to the next",
    }.get(grade, "hard to predict")


def _robust_words(rob: int) -> str:
    if rob >= 4:
        return "hold up as a good opponent in all four of our 2027 scenarios, so this is a safe booking whether we improve or slip"
    if rob == 3:
        return "hold up as a good opponent in most of our 2027 scenarios"
    if rob == 2:
        return "are a good fit mainly if we play near our expected level"
    return "could become a much harder game than planned if we slip"


def travel_sentence(o: dict) -> str:
    mi = o.get("miles")
    if mi is None:
        return "We don't have a reliable location for this school yet, so travel isn't estimated."
    basis = o.get("loc_status")
    approx = " (approximate location)" if basis == "approx" else ""
    return f"It's about {mi:.0f} miles from Brighton in a straight line{approx}."


def why_for(o: dict) -> str:
    team = o["team"]
    if o.get("in_draft_region_5"):
        opener = ""  # the Region 5 context note already explains the slot
    else:
        opener = QUAD_SUMMARY.get(quadrant_of(o), "")
    if o.get("is_2027_6a") and not o.get("in_draft_region_5"):
        opener += " They're a 6A team, so a game here doubles as a look at a possible playoff opponent."
    s2 = (f"On paper, they're {_win_words(o['p_win'] * 100)}, and {_growth_words(o['ev_delta'])}.")
    s3 = (f"Their program has been {_program_words(o['stability_grade'])}, and they "
          f"{_robust_words(o['robust_top3_count'])}.")
    parts = [opener]
    if team in CONTEXT_NOTE:
        parts.append(CONTEXT_NOTE[team])
    parts.append(s2)
    parts.append(s3)
    if not o.get("in_draft_region_5"):
        parts.append(travel_sentence(o))
    return " ".join(p for p in parts if p)


LOC_PATH = RES / "data" / "school_locations.csv"
BRIGHTON_LATLON = None  # filled from the locations file (Brighton anchor row)


def load_locations() -> dict:
    import csv

    out = {}
    with LOC_PATH.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            lat = float(row["lat"]) if row["lat"] else None
            lon = float(row["lon"]) if row["lon"] else None
            out[row["team"]] = {"lat": lat, "lon": lon, "status": row["status"], "city": row["city"]}
    return out


def haversine_mi(a: tuple, b: tuple) -> float:
    import math

    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 3958.8 * 2 * math.asin(math.sqrt(h))


def attach_distances(opps: list[dict]) -> None:
    locs = load_locations()
    anchor = locs["Brighton"]
    brighton = (anchor["lat"], anchor["lon"])
    for o in opps:
        loc = locs.get(o["team"], {})
        o["loc_status"] = loc.get("status", "missing")
        if loc.get("lat") is not None:
            o["miles"] = haversine_mi(brighton, (loc["lat"], loc["lon"]))
        else:
            o["miles"] = None


def fmt_hist(h: dict) -> str:
    return " / ".join(f"{yr[2:]}:{v:+.1f}" for yr, v in sorted(h.items()))


def svg_conceptual_quadrant() -> str:
    return """<svg viewBox="0 0 680 310" xmlns="http://www.w3.org/2000/svg" class="chart-svg">
  <rect x="0" y="0" width="680" height="310" fill="#ffffff"/>
  <!-- Quadrant fills -->
  <rect x="70" y="24" width="280" height="122" fill="#f8fafc" stroke="#cbd5e1"/>
  <rect x="350" y="24" width="306" height="122" fill="#ecfdf5" stroke="#10b981" stroke-width="1.5"/>
  <rect x="70" y="146" width="280" height="122" fill="#fef2f2" stroke="#fca5a5"/>
  <rect x="350" y="146" width="306" height="122" fill="#fffbeb" stroke="#f59e0b"/>
  <!-- Center dividers -->
  <line x1="350" y1="24" x2="350" y2="268" stroke="#334155" stroke-width="1.5" stroke-dasharray="5 4"/>
  <line x1="70" y1="146" x2="656" y2="146" stroke="#334155" stroke-width="1.5" stroke-dasharray="5 4"/>
  <!-- Quadrant labels -->
  <text x="86" y="48" font-size="13" font-weight="700" fill="#475569">TOP-LEFT: STEADY DEV / LOW LIFT</text>
  <text x="86" y="66" font-size="10.5" fill="#64748b">Predictable, safe wins (97–99%) with near-zero</text>
  <text x="86" y="81" font-size="10.5" fill="#64748b">rating lift. Good for 1–2 early confidence games.</text>
  <text x="86" y="102" font-size="10" font-weight="600" fill="#334155">Examples: Highland, Dixie, Orem, Weber</text>

  <text x="366" y="48" font-size="13" font-weight="700" fill="#065f46">TOP-RIGHT: LEADERS (PRIMARY TARGETS)</text>
  <text x="366" y="66" font-size="10.5" fill="#047857">High expected rating return (+0.15 to +0.39)</text>
  <text x="366" y="81" font-size="10.5" fill="#047857">AND historically steady program (RMS &lt;= 6.0).</text>
  <text x="366" y="102" font-size="10" font-weight="600" fill="#064e3b">5A: West Field, Ridgeline, Timpanogos, Crimson Cliffs</text>
  <text x="366" y="117" font-size="10" font-weight="600" fill="#064e3b">4A: East, Mountain View, Wasatch, Uintah, Cedar, Sky View</text>

  <text x="86" y="170" font-size="13" font-weight="700" fill="#991b1b">BOTTOM-LEFT: AVOID / TRAPS</text>
  <text x="86" y="188" font-size="10.5" fill="#b91c1c">Negative or flat rating return AND volatile</text>
  <text x="86" y="203" font-size="10.5" fill="#b91c1c">program history — or coin-flip 6A stretch risks.</text>
  <text x="86" y="224" font-size="10" font-weight="600" fill="#7f1d1d">Examples: Cyprus (-0.29 EV), Kearns, Lone Peak (6A)</text>

  <text x="366" y="170" font-size="13" font-weight="700" fill="#92400e">BOTTOM-RIGHT: HIGH-VARIANCE BETS</text>
  <text x="366" y="188" font-size="10.5" fill="#b45309">Strong projected rating return (+0.20 to +0.40),</text>
  <text x="366" y="203" font-size="10.5" fill="#b45309">but wide year-to-year swings (RMS &gt; 6.0).</text>
  <text x="366" y="224" font-size="10" font-weight="600" fill="#78350f">Examples: Desert Hills, Box Elder, Pleasant Grove,</text>
  <text x="366" y="239" font-size="10" font-weight="600" fill="#78350f">Springville, Mountain Crest, Snow Canyon</text>

  <!-- Axis titles -->
  <text x="363" y="294" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">Expected 2027 Rating Return E[Δr]  (Cutoff: +0.15 pts) →</text>
  <text x="20" y="146" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a" transform="rotate(-90 20 146)">Program Stability (Lower YoY RMS = Higher) →</text>
  <text x="350" y="280" text-anchor="middle" font-size="9.5" fill="#475569">+0.15</text>
  <text x="64" y="149" text-anchor="end" font-size="9.5" fill="#475569">6.0 RMS</text>
</svg>"""


def svg_class_top_right(cls_name: str, teams: list[dict], region5_refs: list[dict]) -> str:
    """Plot zoomed Top-Right Quadrant (EV 0.15..0.42 on X, Stability RMS 6.0..0.5 on Y) with zero-overlap labels."""
    w, h = 680, 320
    pad_l, pad_r, pad_t, pad_b = 64, 34, 24, 46
    iw, ih = w - pad_l - pad_r, h - pad_t - pad_b
    x_min, x_max = 0.14, 0.42
    y_rms_max, y_rms_min = 6.2, 0.4  # lower RMS = higher on chart!

    def sx(ev: float) -> float:
        return pad_l + ((ev - x_min) / (x_max - x_min)) * iw

    def sy(rms: float) -> float:
        return pad_t + ((rms - y_rms_min) / (y_rms_max - y_rms_min)) * ih

    # Greedy vertical nudge for label collision avoidance
    pts = []
    for t in teams:
        cx = sx(t["ev_delta"])
        cy = sy(t["yoy_rms"])
        pts.append({"t": t, "cx": cx, "cy": cy, "lx": cx + 10, "ly": cy + 4, "anchor": "start"})

    # Keep labels inside right edge
    for p in pts:
        if p["cx"] > w - pad_r - 135:
            p["lx"] = p["cx"] - 10
            p["anchor"] = "end"

    # Resolve overlaps cleanly
    pts.sort(key=lambda p: p["ly"])
    for _ in range(8):
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                if abs(pts[i]["lx"] - pts[j]["lx"]) < 140 and abs(pts[i]["ly"] - pts[j]["ly"]) < 18:
                    pts[i]["ly"] -= 7
                    pts[j]["ly"] += 7

    lines = [
        f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" class="chart-svg">',
        f'  <rect x="0" y="0" width="{w}" height="{h}" fill="#ffffff"/>',
        f'  <rect x="{pad_l}" y="{pad_t}" width="{iw}" height="{ih}" fill="#f0fdf4" stroke="#86efac" stroke-width="1.2"/>',
    ]
    # Grid lines
    for xv in (0.15, 0.20, 0.25, 0.30, 0.35, 0.40):
        xx = sx(xv)
        lines.append(f'  <line x1="{xx:.1f}" y1="{pad_t}" x2="{xx:.1f}" y2="{pad_t+ih}" stroke="#dcfce7" stroke-width="1"/>')
        lines.append(f'  <text x="{xx:.1f}" y="{pad_t+ih+15}" text-anchor="middle" font-size="10" fill="#475569">+{xv:.2f}</text>')
    for rv in (1.0, 2.0, 3.0, 4.0, 5.0, 6.0):
        yy = sy(rv)
        lines.append(f'  <line x1="{pad_l}" y1="{yy:.1f}" x2="{pad_l+iw}" y2="{yy:.1f}" stroke="#dcfce7" stroke-width="1"/>')
        lines.append(f'  <text x="{pad_l-8}" y="{yy+3.5:.1f}" text-anchor="end" font-size="10" fill="#475569">{rv:.0f}</text>')

    # Stability grade band annotations on right margin
    lines.append(f'  <text x="{pad_l+6}" y="{sy(1.2):.1f}" font-size="9" font-weight="600" fill="#059669">Rock-Solid (Stab A)</text>')
    lines.append(f'  <text x="{pad_l+6}" y="{sy(2.8):.1f}" font-size="9" font-weight="600" fill="#0d9488">Steady (Stab B)</text>')
    lines.append(f'  <text x="{pad_l+6}" y="{sy(5.4):.1f}" font-size="9" font-weight="600" fill="#64748b">Moderate (Stab C–D)</text>')

    # Optional Region 5 benchmarks (hollow gray diamonds)
    for r5 in region5_refs:
        if r5["ev_delta"] >= x_min and r5["yoy_rms"] <= y_rms_max:
            cx, cy = sx(r5["ev_delta"]), sy(r5["yoy_rms"])
            lines.append(f'  <polygon points="{cx:.1f},{cy-6:.1f} {cx+6:.1f},{cy:.1f} {cx:.1f},{cy+6:.1f} {cx-6:.1f},{cy:.1f}" fill="#ffffff" stroke="#64748b" stroke-width="1.5"/>')
            lines.append(f'  <text x="{cx+8:.1f}" y="{cy+3.5:.1f}" font-size="9.5" fill="#64748b" font-style="italic">{html.escape(r5["team"])} (Reg 5)</text>')

    # Plot each non-Region-5 team in Top-Right quadrant
    tier_colors = {1: "#059669", 2: "#0284c7", 3: "#2563eb", 4: "#d97706", 6: "#7c3aed"}
    for p in pts:
        t = p["t"]
        col = tier_colors.get(t["tier_2027"], "#0f766e")
        r_dot = 6.5 if t["tier_2027"] in (1, 2) else 5.5
        if abs(p["ly"] - p["cy"]) > 8:
            lines.append(f'  <line x1="{p["cx"]:.1f}" y1="{p["cy"]:.1f}" x2="{p["lx"]:.1f}" y2="{p["ly"]-3:.1f}" stroke="#94a3b8" stroke-width="0.8"/>')
        lines.append(f'  <circle cx="{p["cx"]:.1f}" cy="{p["cy"]:.1f}" r="{r_dot}" fill="{col}" stroke="#ffffff" stroke-width="1.5"/>')
        lbl = f'{t["team"]} ({t["code_2027_draft"]}, {t["p_win"]*100:.0f}%)'
        lines.append(f'  <text x="{p["lx"]:.1f}" y="{p["ly"]:.1f}" text-anchor="{p["anchor"]}" font-size="10.5" font-weight="600" fill="#0f172a">{html.escape(lbl)}</text>')

    lines.append(f'  <text x="{pad_l+iw/2:.1f}" y="{h-8}" text-anchor="middle" font-size="11" font-weight="700" fill="#0f172a">Expected 2027 Rating Return E[Δr] (rating pts per game)</text>')
    lines.append(f'  <text x="16" y="{pad_t+ih/2:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="#0f172a" transform="rotate(-90 16 {pad_t+ih/2:.1f})">YoY Volatility RMS (lower = steadier)</text>')
    lines.append("</svg>")
    return "\n".join(lines)


def main() -> None:
    e03 = json.loads(E03_PATH.read_text())
    e04 = json.loads(E04_PATH.read_text())
    opps = e04["opponents_with_2027_draft"]
    by_name = {o["team"]: o for o in opps}
    attach_distances(opps)

    elig = [o for o in opps if not o["is_2027_6a"] and not o["in_draft_region_5"]]
    top30 = sorted(elig, key=rec_score, reverse=True)[:30]

    tr_5a = sorted(
        [o for o in elig if o["draft_class_2027"] == "5A" and o["ev_delta"] >= 0.15 and (o["yoy_rms"] or 99) <= 6.0],
        key=lambda x: (-x["ev_delta"], x["yoy_rms"]),
    )
    br_5a = sorted(
        [o for o in elig if o["draft_class_2027"] == "5A" and o["ev_delta"] >= 0.15 and (o["yoy_rms"] or 99) > 6.0],
        key=lambda x: (-x["ev_delta"], x["yoy_rms"]),
    )
    r5_5a = [o for o in opps if o["in_draft_region_5"] and o["draft_class_2027"] == "5A"]

    tr_4a = sorted(
        [o for o in elig if o["draft_class_2027"] == "4A" and o["ev_delta"] >= 0.15 and (o["yoy_rms"] or 99) <= 6.0],
        key=lambda x: (-x["ev_delta"], x["yoy_rms"]),
    )
    br_4a = sorted(
        [o for o in elig if o["draft_class_2027"] == "4A" and o["ev_delta"] >= 0.15 and (o["yoy_rms"] or 99) > 6.0],
        key=lambda x: (-x["ev_delta"], x["yoy_rms"]),
    )

    mentioned = [
        ("Cedar", "Lead — Cedar City trip anchor", "Top-Right Leaders (4A)", "1BAB4 (Stab B): 96% win, +0.274 EV, 4/4 robust. Anchor of the Southern Utah trip."),
        ("Crimson Cliffs", "Lead — Early-season test", "Top-Right Leaders (5A)", "4ACC5 (Stab D): Multi-year shrinkage pulls 16.8 -> 12.7 (79% win, +0.347 EV). If Ryan's downside read (-3 to -6 pts) hits, jumps to Tier 1-2 (+0.34 to +0.39 EV, 89-95% win)."),
        ("Highland", "Lead — Intends to pursue", "Top-Left Steady Dev (4A)", "5CAA4 (Stab C): 99% win, +0.082 EV. Clean developmental/confidence game; keep 1-2 like this, not 4."),
        ("Desert Hills", "Lead — St. George Cedar-trip pair", "Bottom-Right High-Variance (5A)", "2ABC5 (Stab F): +0.389 EV, 89% win. Huge return for a Region 11 trip partner, with higher YoY swing."),
        ("Snow Canyon", "Alt — St. George Cedar-trip pair", "Bottom-Right High-Variance (4A)", "4ACC4 (Stab F): +0.341 EV, 78% win. Tougher Southern Utah test if Desert Hills isn't available."),
        ("Timpview", "Coaching downside scenario", "Top-Right Leaders (5A)", "2ABC5 (Stab D): Stays Tier 1-3 (+0.21 to +0.38 EV, 84-98% win) across the entire -6 to +2 pt range. Forgiving backup."),
        ("Bountiful", "Coaching downside scenario", "Top-Right Leaders (5A, edge)", "6ADD5 (Stab D): 62% win (+0.174 EV) at baseline; drops to 49% (+0.038 EV) if they reload. Only book if confident they drop 3-6 pts."),
        ("Cyprus", "2026 example / Realignment test", "Bottom-Left Avoid (5A)", "9FAA5 (Stab F): Even after moving to Region 9, forecasts -6.2 (-0.289 EV). Costs -0.43 pts as an 8th game."),
        ("Hillcrest", "2026 example -> Draft Region 5", "Locked In-Region (5A)", "8DAA5 (Stab D): Moves into Brighton's Region 5 (2 mandatory games), supplying built-in confidence/rotation minutes."),
        ("Olympus & Park City", "In-region postseason prep", "Locked In-Region (6A / 5A)", "Olympus (6ADC6, 15.3) & Park City (4ACC5, 13.5) give Brighton 4 guaranteed high-level region prep tests."),
    ]

    # =========================================================================
    # DELIVERABLE 1: Detailed Technical Overview & Complete Data Pack (Markdown)
    # =========================================================================
    md = []
    md.append("# Brighton Girls Soccer — 2027 Non-Region Scheduling Technical Spec & PDF Data Pack")
    md.append("")
    md.append("*Use this document directly with ChatGPT or Cursor to design/render any custom PDF or presentation for Coach Ryan. Every number is verified against offline reproducible replays (`E01–E04`) as of Dec. 11, 2026.*")
    md.append("")
    md.append("## 1. Methodology Summary (Technical Overview)")
    md.append("")
    md.append("- **Coaching Priorities (Confirmed by Ryan, Dec. 10):** (1) **Development & winning culture** (winnable games, attacking reps, meaningful minutes, no chasing inflated margins) > (2) **Regular-season 6A seeding** at the UHSAA selection cutoff (zero state playoff games) > (3) **Postseason preparation** across the full season (counting Olympus ×2 and Park City ×2 in Region 5; prefer avoiding likely 6A playoff opponents in non-region, not a hard ban).")
    md.append("- **Schedule Budget:** 17 total games with rest built in = **10 Draft Region 5 games** (Alta, Hillcrest, Olympus, Park City, Skyline ×2) + **7 non-region games** (optional 8th only if clearly justified without sacrificing rest).")
    md.append("- **Rating Scorer (Frozen October Freeman, commit `51254fd`):** Ridge-regularized least squares (`ridge = 1.0`, margin cap `4.0`, win/loss bonus `±10.0`, PK margin `1.0`, direct home advantage `0.0`, affine scale `1.366 * raw + 0.238`). Validated on the recovered **2026 UHSAA selection-day tables (`112/112` records matched, `945` rated regular-season games, `0` playoffs)**: `0.078` MAE in 6A (`18/18` exact 6A seed order reproduced), `0.122` MAE in 5A.")
    md.append("- **Multi-Year Panel & Out-of-Sample Backtest (E03):** Archived 2023 (`107` teams), 2024 (`108`), 2025 (`112`), and 2026 (`113` final + `112` UHSAA selection) statewide MaxPreps rankings joined by exact `school_id` UUID. Aligned 2023–2025 final ratings onto the pre-playoff selection scale (`slope = 0.8125`, `intercept = 0.0773`) to strip post-playoff inflation. Recency-weighted multi-year shrinkage (`50/25/15/10%` across 4 yrs, shrunk toward statewide mean) beat 1-year persistence on every holdout:")
    md.append("  - **2025 Final OOS (`n=107`):** MAE `5.392` vs. `5.885` persistence (RMSE `6.793` vs. `7.321`).")
    md.append("  - **2026 Final OOS (`n=106`):** MAE `4.481` vs. `4.903` persistence (RMSE `5.477` vs. `6.089`).")
    md.append("  - **2026 Pre-Playoff Selection OOS (`n=106`, actual target):** MAE **`4.382`** vs. `5.270` persistence (RMSE **`5.433`** vs. `6.595`).")
    md.append("- **Honest Note on Program Stability:** 3-year YoY RMS volatility modestly correlates with next-year error (`r = +0.12`, low-vol MAE `4.34` vs. high-vol `4.43`). Stability is a genuine booking-confidence differentiator, not a guarantee against graduation swings (`±4.5–6.0` rating pts remains realistic in high school soccer).")
    md.append("- **2027 Draft Classifications (E04):** Parsed directly from the official UHSAA Dec. 9 BOT Second-Consideration alignment PDF (`112/112` soccer teams matched; pending Dec. 17 finalization). **21 teams in 2027 Draft 6A** — Brighton, Olympus, Skyline (Region 5), and **Maple Mountain** (Region 3) move UP from 5A to 6A; Salt Lake Academy drops 6A to 2A. Crimson Cliffs, Desert Hills, Green Canyon, Park City, Ridgeline, and Timpanogos move UP 4A to 5A.")
    md.append("- **5-Character Opponent Shorthand Code (`[Tier][Big-Win][Win%][Downside][Class]`):**")
    md.append("  - **Example:** `1BAB5` = tier 1 (Preferred), big-win lift `B`, winnability `A`, downside `B`, draft class 5.")
    md.append("  - **Position 1 - Fit tier (1-9):** 1 Preferred Scheduling Target; 2 Aggressive Sweet Spot; 3 Confidence & Development; 4 Productive Competitive Test; 5 Rating-Neutral Developmental; 6 Challenging Competitive Test; 7 Elite Stretch / Competitive Risk; 8 Moderate Rating Sacrifice; 9 Avoid Scheduling.")
    md.append("  - **Position 2 - Big-win lift:** rating gain from a 4-goal win (margin capped at 4). `A >= +0.55`, `B >= +0.30`, `C >= +0.10`, `D >= -0.05`, `E >= -0.25`, `F` below.")
    md.append("  - **Position 3 - Winnability:** calibrated chance to win. `A >= 95%`, `B >= 85%`, `C >= 70%`, `D >= 55%`, `E >= 40%`, `F` below 40%.")
    md.append("  - **Position 4 - Downside:** chance of losing x rating points lost in that loss. Lower is safer. `A <= 0.05`, `B <= 0.15`, `C <= 0.35`, `D <= 0.65`, `E <= 1.00`, `F` above 1.00.")
    md.append("  - **Position 5 - Draft class:** 2027 class digit (`6` = 6A, `5` = 5A, ...). Filter tag only; zero weight in the score.")
    md.append("  - **Tier rules** (W = win odds, R = expected rating gain, D = downside; first match wins): 1 `W>=90%, R>=0.25, D<=0.15`; 2 `W>=85%, R>=0.25, D<=0.25`; 3 `W>=95%, R>=0.10, D<=0.05`; 4 `W>=70%, R>=0.20, D<=0.40`; 5 `W>=95%, R>=0`; 6 `W>=40%, R>=0`; 7 win odds under 85% not caught above; 8 `R>=-0.25`; 9 everything else.")
    md.append("- **Full-Schedule Portfolio Simulation (`N = 5,000` frozen-Freeman seasons, Common Random Numbers):** Portfolios A & B (`Highland, Cedar, Crimson Cliffs, Desert Hills` + 3 steady Leaders) tie at **`18.18–18.21` rating, `#3.43–#3.44` expected 6A seed, `76.8%` Top-4 QF Home odds, `14.3–14.5` wins, zero non-region 6A opponents** — beating the Cyprus/Trap control by **`+1.01` pts (`+11.1%` Top-4 odds)** and beating the heavy battle-tested slate (`Bountiful + Green Canyon + Riverton`) on **both** wins (`+0.53`) and seeding (`+0.27` pts). Adding an 8th game yields only `+0.03 to +0.05` pts even for a Tier 1/Idaho opponent while Cyprus costs `−0.43` pts (`−4.4%` Top-4 odds), proving Ryan's **17-game rest target is optimal**.")
    md.append("")
    md.append("## 2. Conceptual 2D Quadrants (Magic Quadrant Framework)")
    md.append("")
    md.append("- **X-Axis:** Expected 2027 Rating Return `E[Δr]` (rating points added to Brighton per game; vertical divider at **`+0.15` pts**).")
    md.append("- **Y-Axis:** Program Stability = 2023–2026 Year-over-Year Rating Volatility RMS (inverted so **steadier / lower RMS is higher**; horizontal divider at **`6.0` RMS**).")
    md.append("")
    md.append("| Quadrant | X (`E[Δr]`) | Y (YoY RMS) | Coaching Role | Examples |")
    md.append("|---|---|---|---|---|")
    md.append("| **Top-Right: Leaders** | `>= +0.15` | `<= 6.0` (Steady) | **Primary outreach targets.** Strong seeding return + dependable program. | West Field, East, Uintah, Mountain View, Wasatch, Sky View, Cedar, Ridgeline, Crimson Cliffs, Timpanogos, Timpview |")
    md.append("| **Bottom-Right: High-Variance Bets** | `>= +0.15` | `> 6.0` (Volatile) | **Secondary / selective.** High upside, wide YoY swings. | Desert Hills, Box Elder, Pleasant Grove, Springville, Spanish Fork, Mountain Crest, Snow Canyon |")
    md.append("| **Top-Left: Steady Dev / Low Lift** | `< +0.15` | `<= 6.0` (Steady) | **Confidence & minutes (max 1–2).** Near-certain wins, near-zero rating lift. | Highland, Dixie, Orem |")
    md.append("| **Bottom-Left: Avoid / Traps** | `< +0.15` | `> 6.0` (Volatile) | **Avoid.** Rating drag (e.g., Cyprus) or high-downside 6A stretch. | Cyprus (`-0.289`), Kearns, Lone Peak (6A) |")
    md.append("")
    md.append("## 3. Top 30 Recommended Non-Region Opponents (Non-6A, Non-Region 5)")
    md.append("")
    md.append("| # | Team | 2027 Class & Region | Code | Quadrant | 2027 Fcst | 23–26 History (Sel Scale) | Stab (RMS) | Win% | E[Δr] | Rob | Why |")
    md.append("|---:|---|---|---|---|---:|---|---|---:|---:|---:|---|")
    for idx, o in enumerate(top30, 1):
        md.append(
            f"| {idx} | **{o['team']}** | {o['draft_class_2027']} ({o['draft_region_2027']}) | `{o['code_2027_draft']}` | {quadrant_of(o)} | {o['forecast_2027']:.2f} | {fmt_hist(o['history_sel_scale'])} | {o['stability_grade']} ({o['yoy_rms']:.2f}) | {o['p_win']*100:.0f}% | {o['ev_delta']:+.3f} | {o['robust_top3_count']}/4 | {why_for(o)} |"
        )
    md.append("")
    md.append("## 4. Teams Ryan Mentioned — Where They Fit & Why")
    md.append("")
    md.append("| Team | Role / Mention | Quadrant & Class | 2027 Code & Fit Summary |")
    md.append("|---|---|---|---|")
    for tm, role, q_txt, summ in mentioned:
        md.append(f"| **{tm}** | {role} | {q_txt} | {summ} |")
    md.append("")
    md.append("## 5. Detailed Top-Right Quadrant ('Leaders') — 2027 Draft 5A (Non-Region 5)")
    md.append("")
    md.append("Plot axes for 5A Zoomed Top-Right chart: `X = E[Δr]` (`+0.14` to `+0.42`), `Y = YoY RMS` (`6.2` bottom to `0.4` top). Region 5 5A benchmarks (`Park City`: `EV=+0.281, RMS=5.28`; `Alta`: `EV=+0.215, RMS=3.05`) can be shown as hollow diamonds.")
    md.append("")
    md.append("| Team | 2027 Region | Code | X (`E[Δr]`) | Y (`RMS`) | Stab | 2027 Fcst | Win% | Notes |")
    md.append("|---|---|---|---:|---:|---|---:|---:|---|")
    for o in tr_5a:
        md.append(f"| **{o['team']}** | {o['draft_region_2027']} | `{o['code_2027_draft']}` | {o['ev_delta']:+.3f} | {o['yoy_rms']:.2f} | {o['stability_grade']} | {o['forecast_2027']:.2f} | {o['p_win']*100:.0f}% | {why_for(o)} |")
    md.append("")
    md.append("*5A Bottom-Right ('High-Variance Bets' just below the `6.0` RMS line):* " + ", ".join(f"{o['team']} (`{o['code_2027_draft']}`, EV {o['ev_delta']:+.3f}, RMS {o['yoy_rms']:.2f})" for o in br_5a) + ".")
    md.append("")
    md.append("## 6. Detailed Top-Right Quadrant ('Leaders') — 2027 Draft 4A")
    md.append("")
    md.append("Plot axes for 4A Zoomed Top-Right chart: `X = E[Δr]` (`+0.14` to `+0.42`), `Y = YoY RMS` (`6.2` bottom to `0.4` top).")
    md.append("")
    md.append("| Team | 2027 Region | Code | X (`E[Δr]`) | Y (`RMS`) | Stab | 2027 Fcst | Win% | Notes |")
    md.append("|---|---|---|---:|---:|---|---:|---:|---|")
    for o in tr_4a:
        md.append(f"| **{o['team']}** | {o['draft_region_2027']} | `{o['code_2027_draft']}` | {o['ev_delta']:+.3f} | {o['yoy_rms']:.2f} | {o['stability_grade']} | {o['forecast_2027']:.2f} | {o['p_win']*100:.0f}% | {why_for(o)} |")
    md.append("")
    md.append("*4A Bottom-Right ('High-Variance Bets' just below the `6.0` RMS line):* " + ", ".join(f"{o['team']} (`{o['code_2027_draft']}`, EV {o['ev_delta']:+.3f}, RMS {o['yoy_rms']:.2f})" for o in br_4a) + ".")
    md.append("")
    md.append("## 7. Recommended 7-Game Blueprints & 8th-Game Rule (Quick Reference)")
    md.append("")
    md.append("- **Option A (Leads + Steady Leaders):** `Highland, Cedar, Crimson Cliffs, Desert Hills, West Field, Uintah, East` -> `14.5 wins / 17`, Rating `18.18`, Expected 6A Seed `#3.43`, **`76.8%` Top-4 QF Home**, `0` non-region 6A.")
    md.append("- **Option B (Lower-Travel Wasatch Front):** `Highland, Cedar, Crimson Cliffs, Desert Hills, East, Mountain View, Wasatch` -> `14.3 wins / 17`, Rating `18.21`, Expected 6A Seed `#3.44`, **`76.8%` Top-4 QF Home**, `0` non-region 6A.")
    md.append("- **8th Game Rule:** Keep 17 games for rest by default (`+0.03 to +0.05` pts max lift for an 18th game vs. `−0.43` pts penalty if Cyprus).")
    md.append("")
    md.append("## 8. Suggested PDF Page Layout (If Rendering in ChatGPT / Cursor)")
    md.append("")
    md.append("- **Page 1:** Executive Summary + Summarized Methodology + Conceptual 2×2 Quadrant Graphic + 5-Char Code Legend.")
    md.append("- **Page 2:** Teams Ryan Mentioned (Where They Fit & Why) + Coaching Sensitivity (Crimson Cliffs / Timpview / Bountiful) + Two Recommended 7-Game Blueprints.")
    md.append("- **Page 3:** Detailed Top-Right Quadrant Zoomed Scatter Plots + Tables for **2027 Draft 5A** (top half) and **2027 Draft 4A** (bottom half), with every team dot labeled.")
    md.append("- **Pages 4–5:** Top 30 Recommended Non-Region Opponents (1–15 on Page 4, 16–30 on Page 5) with tailored 'Why' notes.")

    SPEC_OUT.write_text("\n".join(md) + "\n")
    print(f"Wrote {SPEC_OUT}")

    # =========================================================================
    # DELIVERABLE 2: Publication-grade Multi-Page HTML (rendered to PDF via Playwright)
    # =========================================================================
    def render_top30_rows(chunk: list[dict], start_idx: int) -> str:
        out = []
        for i, o in enumerate(chunk, start_idx):
            q = quadrant_of(o)
            badge_cls = "b-lead" if q == "Leaders" else ("b-hv" if "Variance" in q else "b-dev")
            out.append(
                f"<tr>"
                f"<td class='num'>{i}</td>"
                f"<td><strong>{html.escape(o['team'])}</strong><br><span class='sub'>{o['draft_class_2027']} · {o['draft_region_2027']}</span></td>"
                f"<td><code>{o['code_2027_draft']}</code></td>"
                f"<td><span class='badge {badge_cls}'>{html.escape(q.replace('High-Variance Bets','High-Var'))}</span></td>"
                f"<td class='num'>{o['forecast_2027']:.1f}</td>"
                f"<td class='num'>{o['stability_grade']} <span class='sub'>({o['yoy_rms']:.1f})</span></td>"
                f"<td class='num'>{o['p_win']*100:.0f}%</td>"
                f"<td class='num pos'>{o['ev_delta']:+.3f}</td>"
                f"<td class='why'>{html.escape(why_for(o))}</td>"
                f"</tr>"
            )
        return "\n".join(out)

    def render_tr_table(rows: list[dict]) -> str:
        out = []
        for o in rows:
            out.append(
                f"<tr>"
                f"<td><strong>{html.escape(o['team'])}</strong></td>"
                f"<td>{o['draft_region_2027']}</td>"
                f"<td><code>{o['code_2027_draft']}</code></td>"
                f"<td class='num'>{o['forecast_2027']:.1f}</td>"
                f"<td class='num'>{o['stability_grade']} ({o['yoy_rms']:.2f})</td>"
                f"<td class='num'>{o['p_win']*100:.0f}%</td>"
                f"<td class='num pos'>{o['ev_delta']:+.3f}</td>"
                f"</tr>"
            )
        return "\n".join(out)

    mentioned_rows = "\n".join(
        f"<tr><td><strong>{html.escape(tm)}</strong></td><td>{html.escape(role)}</td><td><span class='badge b-neu'>{html.escape(q_txt)}</span></td><td class='why'>{html.escape(summ)}</td></tr>"
        for tm, role, q_txt, summ in mentioned
    )

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>Brighton Girls Soccer — 2027 Non-Region Scheduling Guide</title>
<style>
  @page {{ size: letter portrait; margin: 0.48in 0.52in; }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    color: #0f172a;
    font-size: 9.5pt;
    line-height: 1.38;
    margin: 0;
  }}
  .page-break {{ page-break-before: always; }}
  header.doc-head {{
    border-bottom: 2.5px solid #0b3b68;
    padding-bottom: 8px;
    margin-bottom: 12px;
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
  }}
  header.doc-head h1 {{ font-size: 17pt; margin: 0; color: #0b3b68; letter-spacing: -0.02em; }}
  header.doc-head .meta {{ font-size: 8.2pt; color: #475569; text-align: right; }}
  h2 {{
    font-size: 11.8pt;
    color: #0b3b68;
    margin: 12px 0 6px;
    border-bottom: 1px solid #cbd5e1;
    padding-bottom: 3px;
  }}
  p {{ margin: 0 0 6px; }}
  .kpi-row {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin: 8px 0 10px; }}
  .kpi {{ background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; padding: 7px 9px; }}
  .kpi .k-lbl {{ font-size: 7.5pt; text-transform: uppercase; color: #475569; font-weight: 600; }}
  .kpi .k-val {{ font-size: 13pt; font-weight: 800; color: #0b3b68; margin-top: 2px; }}
  .kpi .k-sub {{ font-size: 7.6pt; color: #64748b; }}
  .callout {{
    background: #eff6ff;
    border-left: 3.5px solid #1d4ed8;
    padding: 8px 10px;
    border-radius: 4px;
    margin: 8px 0 10px;
    font-size: 8.8pt;
  }}
  .chart-svg {{ width: 100%; height: auto; display: block; margin: 4px 0 6px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 8.2pt; margin: 4px 0 8px; }}
  th {{
    background: #0b3b68;
    color: #ffffff;
    text-align: left;
    padding: 4.5px 5.5px;
    font-weight: 600;
    font-size: 7.8pt;
  }}
  td {{ padding: 4px 5.5px; border-bottom: 1px solid #e2e8f0; vertical-align: top; }}
  tr:nth-child(even) td {{ background: #f8fafc; }}
  td.num, th.num {{ text-align: right; white-space: nowrap; }}
  td.pos {{ color: #047857; font-weight: 700; }}
  td.why {{ font-size: 7.8pt; color: #334155; }}
  .sub {{ font-size: 7.3pt; color: #64748b; }}
  code {{
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    background: #f1f5f9;
    padding: 1px 4px;
    border-radius: 3px;
    font-size: 7.8pt;
    font-weight: 700;
    color: #0f172a;
  }}
  .badge {{
    display: inline-block;
    padding: 1px 5px;
    border-radius: 99px;
    font-size: 7.2pt;
    font-weight: 700;
    white-space: nowrap;
  }}
  .b-lead {{ background: #d1fae5; color: #065f46; }}
  .b-hv {{ background: #fef3c7; color: #92400e; }}
  .b-dev {{ background: #e2e8f0; color: #334155; }}
  .b-neu {{ background: #eff6ff; color: #1e40af; }}
  .two-col {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }}
  .box {{ border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px 10px; background: #ffffff; }}
  .box h3 {{ margin: 0 0 4px; font-size: 9.5pt; color: #0b3b68; }}
  .foot {{ font-size: 7.4pt; color: #64748b; margin-top: 6px; }}
</style>
</head>
<body>

<!-- PAGE 1: METHODOLOGY & CONCEPTUAL QUADRANTS -->
<header class="doc-head">
  <div>
    <h1>Brighton Girls Soccer — 2027 Non-Region Scheduling Guide</h1>
    <div style="font-size:9pt; color:#475569; margin-top:2px;">Data-Driven Opponent Quadrants, Top 30 Targets &amp; 7-Game Blueprints for Coach Ryan</div>
  </div>
  <div class="meta">
    Prepared Dec. 11, 2026<br/>
    2027 Draft 6A (21 Teams · Pre-Dec. 17 BOT)
  </div>
</header>

<div class="kpi-row">
  <div class="kpi"><div class="k-lbl">Optimal Schedule</div><div class="k-val">17 Games</div><div class="k-sub">10 Reg 5 + 7 Non-Region (protect rest)</div></div>
  <div class="kpi"><div class="k-lbl">Projected 6A Seed</div><div class="k-val">#3.4 / 21</div><div class="k-sub">76.8% odds of Top-4 QF Home</div></div>
  <div class="kpi"><div class="k-lbl">Backtest Gain</div><div class="k-val">4.38 MAE</div><div class="k-sub">Multi-yr shrinkage vs 5.27 1-yr</div></div>
  <div class="kpi"><div class="k-lbl">Trap Avoidance</div><div class="k-val">+1.01 pts</div><div class="k-sub">+11.1% Top-4 odds vs Cyprus slate</div></div>
</div>

<h2>1. Methodology Summarized</h2>
<p><strong>Priorities (Ryan's Confirmed Order):</strong> (1) <em>Development &amp; winning culture</em> (winnable games, attacking reps, meaningful minutes), (2) <em>Regular-season 6A seeding</em> at the UHSAA cutoff (no state playoff games enter the calculation), and (3) <em>Postseason preparation</em> across the full season (counting Olympus &times;2 and Park City &times;2 in Region 5; preferring to avoid likely 6A playoff opponents in non-region).</p>
<p><strong>Rating Engine &amp; 4-Year Backtest:</strong> We use the frozen October Freeman scorer (validated against the official 2026 UHSAA selection tables: <code>0.078</code> MAE and <strong>18/18 exact 6A seed order</strong>). To project 2027, we archived 2023–2026 statewide MaxPreps rankings (112 UHSAA schools joined by UUID), aligned prior years to the pre-playoff selection scale, and applied recency-weighted shrinkage — beating 1-year persistence on every holdout (2026 selection MAE <code>4.38</code> vs <code>5.27</code>). Classifications come from the official UHSAA Dec. 9 Second-Consideration alignment (Brighton, Olympus, Skyline, and Maple Mountain move up to 6A; 21 teams total).</p>
<p><strong>5-Character Code</strong> (example <code>1BAB5</code> = tier 1, big-win B, winnability A, downside B, draft class 5). Fit tiers are assigned top-down; the first rule that fits wins.</p>
<table class="key">
<tr><th>Pos</th><th>Measures</th><th>Grades (A best, F worst)</th></tr>
<tr><td>1</td><td><strong>Fit tier</strong> 1-9: 1 Preferred Target, 2 Aggressive Sweet Spot, 3 Confidence &amp; Development, 4 Productive Competitive Test, 5 Rating-Neutral Developmental, 6 Challenging Competitive Test, 7 Elite Stretch, 8 Moderate Rating Sacrifice, 9 Avoid</td><td>Tier 1 needs win odds &ge; 90%, rating gain &ge; 0.25, downside &le; 0.15</td></tr>
<tr><td>2</td><td><strong>Big-win lift</strong>: rating gain from a 4-goal win (capped at 4)</td><td>A &ge; +0.55 &middot; B &ge; +0.30 &middot; C &ge; +0.10 &middot; D &ge; &minus;0.05 &middot; E &ge; &minus;0.25 &middot; F below</td></tr>
<tr><td>3</td><td><strong>Winnability</strong>: calibrated chance to win</td><td>A &ge; 95% &middot; B &ge; 85% &middot; C &ge; 70% &middot; D &ge; 55% &middot; E &ge; 40% &middot; F below 40%</td></tr>
<tr><td>4</td><td><strong>Downside</strong>: chance of losing &times; rating points lost in that loss (lower is safer)</td><td>A &le; 0.05 &middot; B &le; 0.15 &middot; C &le; 0.35 &middot; D &le; 0.65 &middot; E &le; 1.00 &middot; F above 1.00</td></tr>
<tr><td>5</td><td><strong>Draft class</strong> (6 = 6A, 5 = 5A, ...): filter tag only, no weight in the score</td><td>Not graded</td></tr>
</table>

<h2>2. Conceptual 2D Quadrants (Expected Return vs. Program Stability)</h2>
{svg_conceptual_quadrant()}
<p class="foot">Note on stability: 3-year YoY RMS volatility modestly improves forecast reliability (r = +0.12) and separates dependable December bookings from roller-coaster programs, though high school graduation swings (+/- 4.5 to 6.0 pts) always remain possible.</p>

<!-- PAGE 2: RYAN'S MENTIONED TEAMS & 7-GAME BLUEPRINTS -->
<div class="page-break"></div>
<h2>3. Teams You Mentioned — Where They Fit &amp; Why</h2>
<table>
  <thead><tr><th style="width:17%">Program</th><th style="width:20%">Mention / Role</th><th style="width:20%">Quadrant &amp; 2027 Class</th><th>Where They Fit &amp; Why</th></tr></thead>
  <tbody>{mentioned_rows}</tbody>
</table>

<h2>4. Recommended 7-Game Non-Region Blueprints (5,000 Frozen-Freeman Seasons)</h2>
<div class="two-col">
  <div class="box">
    <h3>Option A — Leads + Steady Leaders (Recommended)</h3>
    <p><strong>7 Games:</strong> Highland, Cedar, Crimson Cliffs, Desert Hills, West Field, Uintah, East (<strong>0 non-region 6A</strong>)</p>
    <p><strong>Expected:</strong> <strong>14.48 wins / 17</strong> (6.17/7 NR, 10.8 wins by 2+) · Rating <strong>18.18</strong> · Seed <strong>#3.43</strong> · <strong>76.8% Top-4 QF Home</strong> · 7 prep tests.</p>
  </div>
  <div class="box">
    <h3>Option B — Leads + Wasatch Front (Lower Travel)</h3>
    <p><strong>7 Games:</strong> Highland, Cedar, Crimson Cliffs, Desert Hills, East, Mountain View, Wasatch (<strong>0 non-region 6A</strong>)</p>
    <p><strong>Expected:</strong> <strong>14.26 wins / 17</strong> (5.96/7 NR, 10.5 wins by 2+) · Rating <strong>18.21</strong> · Seed <strong>#3.44</strong> · <strong>76.8% Top-4 QF Home</strong> · 9 prep tests.</p>
  </div>
</div>

<div class="callout" style="margin-top:10px;">
  <strong>Why 17 Games Beats 18 (Rest Rule) &amp; Why Not to Overload Contenders:</strong><br/>
  &bull; <strong>Optional 8th Game:</strong> On top of Option A, adding even a Tier 1 Leader (Sky View) or solid Idaho opponent adds only <strong>+0.03 to +0.05 rating pts</strong> (+0.2–0.3% Top-4 odds). Adding Cyprus as an 18th game <em>drops</em> rating <strong>-0.43 pts (-4.4% Top-4)</strong>. Keep 17 games for rest unless a late Idaho game serves team experience.<br/>
  &bull; <strong>Overloading Coin-Flips Hurts:</strong> Adding Bountiful + Green Canyon + Riverton drops wins by <strong>-0.53</strong> AND lowers 6A Top-4 odds from <strong>76.8% &rarr; 72.8%</strong>. Olympus &times;2 and Park City &times;2 already anchor postseason prep in Region 5.
</div>

<!-- PAGE 3: DETAILED TOP-RIGHT QUADRANT FOR 5A -->
<div class="page-break"></div>
<h2>5. Detailed Top-Right Quadrant ("Leaders") — 2027 Draft 5A (Non-Region 5)</h2>
<p>Every non-Region-5 2027 Draft 5A school with Expected Return <code>E[&Delta;r] &ge; +0.15</code> and Program Stability <code>RMS &le; 6.0</code> (<strong>{len(tr_5a)} teams</strong>). Hollow diamonds mark locked Region 5 5A benchmarks (Park City, Alta).</p>
{svg_class_top_right("5A", tr_5a, r5_5a)}
<table>
  <thead><tr><th>5A Leader</th><th>2027 Region</th><th>Code</th><th class="num">2027 Fcst</th><th class="num">Stab (RMS)</th><th class="num">Win%</th><th class="num">E[&Delta;r]</th></tr></thead>
  <tbody>{render_tr_table(tr_5a)}</tbody>
</table>
<p class="foot"><strong>5A High-Variance Bets (EV &ge; +0.15, RMS &gt; 6.0 — just below the Top-Right box):</strong> {", ".join(f"{o['team']} ({o['code_2027_draft']}, {o['ev_delta']:+.3f}, RMS {o['yoy_rms']:.1f})" for o in br_5a)}.</p>

<!-- PAGE 4: DETAILED TOP-RIGHT QUADRANT FOR 4A -->
<div class="page-break"></div>
<h2>6. Detailed Top-Right Quadrant ("Leaders") — 2027 Draft 4A</h2>
<p>Every 2027 Draft 4A school with Expected Return <code>E[&Delta;r] &ge; +0.15</code> and Program Stability <code>RMS &le; 6.0</code> (<strong>{len(tr_4a)} teams</strong>). 4A offers Brighton's richest cluster of rock-solid, zero-6A-overlap outreach targets.</p>
{svg_class_top_right("4A", tr_4a, [])}
<table>
  <thead><tr><th>4A Leader</th><th>2027 Region</th><th>Code</th><th class="num">2027 Fcst</th><th class="num">Stab (RMS)</th><th class="num">Win%</th><th class="num">E[&Delta;r]</th></tr></thead>
  <tbody>{render_tr_table(tr_4a)}</tbody>
</table>
<p class="foot"><strong>4A High-Variance Bets (EV &ge; +0.15, RMS &gt; 6.0 — just below the Top-Right box):</strong> {", ".join(f"{o['team']} ({o['code_2027_draft']}, {o['ev_delta']:+.3f}, RMS {o['yoy_rms']:.1f})" for o in br_4a)}.</p>

<!-- PAGE 5: TOP 30 RECOMMENDED (1-15) -->
<div class="page-break"></div>
<h2>7. Top 30 Recommended Non-Region Opponents (1–15 · Non-6A, Non-Region 5)</h2>
<table>
  <thead>
    <tr><th class="num">#</th><th>Team</th><th>Code</th><th>Quadrant</th><th class="num">Fcst</th><th class="num">Stab</th><th class="num">Win%</th><th class="num">E[&Delta;r]</th><th>Why</th></tr>
  </thead>
  <tbody>{render_top30_rows(top30[:15], 1)}</tbody>
</table>

<!-- PAGE 6: TOP 30 RECOMMENDED (16-30) -->
<div class="page-break"></div>
<h2>8. Top 30 Recommended Non-Region Opponents (16–30 · Non-6A, Non-Region 5)</h2>
<table>
  <thead>
    <tr><th class="num">#</th><th>Team</th><th>Code</th><th>Quadrant</th><th class="num">Fcst</th><th class="num">Stab</th><th class="num">Win%</th><th class="num">E[&Delta;r]</th><th>Why</th></tr>
  </thead>
  <tbody>{render_top30_rows(top30[15:30], 16)}</tbody>
</table>
<p class="foot">Pending Dec. 17 UHSAA BOT finalization: re-check 6A/5A/4A tags once official 2027–29 alignment is locked. Interactive version live in Shot Tracker &rarr; Prep &rarr; Quadrants.</p>

</body>
</html>
"""
    HTML_OUT.write_text(html_doc)
    print(f"Wrote {HTML_OUT}")

    # =========================================================================
    # DELIVERABLE 3 DATA PAYLOAD: quadrants-data.js for Shot Tracker Prep -> Quadrants
    # =========================================================================
    top30_rank = {o["team"]: i for i, o in enumerate(top30, 1)}
    ryan_tags = {
        "Cedar": "Lead (Cedar trip)",
        "Crimson Cliffs": "Lead (Early test)",
        "Highland": "Lead (Pursuing)",
        "Desert Hills": "Cedar trip pair",
        "Snow Canyon": "Cedar trip alt",
        "Timpview": "Coach scenario",
        "Bountiful": "Coach scenario",
        "Cyprus": "2026 trap ref",
        "Hillcrest": "Region 5",
        "Olympus": "Region 5 (6A)",
        "Park City": "Region 5 (5A)",
    }
    web_rows = []
    for o in opps:
        web_rows.append(
            {
                "t": o["team"],
                "c27": o["draft_class_2027"],
                "c26": o["class_2026"],
                "r27": o["draft_region_2027"],
                "r5": bool(o["in_draft_region_5"]),
                "is6a": bool(o["is_2027_6a"]),
                "code": o["code_2027_draft"],
                "tier": o["tier_2027"],
                "q": quadrant_of(o),
                "fc": round(o["forecast_2027"], 2),
                "r26": round(o["rating_2026_sel"], 2),
                "rms": round(o["yoy_rms"], 2) if o["yoy_rms"] is not None else 9.0,
                "stab": o["stability_grade"],
                "pw": round(o["p_win"] * 100),
                "ev": round(o["ev_delta"], 3),
                "dn": round(o["downside_risk"], 3),
                "rob": o["robust_top3_count"],
                "top30": top30_rank.get(o["team"], 0),
                "tag": ryan_tags.get(o["team"], ""),
                "hist": fmt_hist(o["history_sel_scale"]),
                "mi": round(o["miles"], 1) if o["miles"] is not None else None,
                "loc": o["loc_status"],
                "bw": round(o["delta_big_win"], 3),
                "w1": round(o["delta_1goal_win"], 3),
                "loss": round(o["delta_1goal_loss"], 3),
                "why": why_for(o),
            }
        )
    js_payload = (
        "/* Auto-generated from E04 verified data (2026-12-11) — Brighton 2027 Non-Region Quadrants */\n"
        "(function (root) {\n"
        '  "use strict";\n'
        "  root.QUADRANTS_DATA = "
        + json.dumps(
            {
                "generated": "2026-12-11",
                "note": "2023-2026 MaxPreps shrunk forecast · UHSAA Dec. 9 draft alignment (pending Dec. 17)",
                "xCut": 0.15,
                "yCut": 6.0,
                "teams": web_rows,
            },
            separators=(",", ":"),
        )
        + ";\n"
        "})(typeof globalThis !== 'undefined' ? globalThis : window);\n"
    )
    JS_DATA_OUT.write_text(js_payload)
    print(f"Wrote {JS_DATA_OUT} ({len(js_payload)} bytes, {len(web_rows)} teams)")


if __name__ == "__main__":
    main()
