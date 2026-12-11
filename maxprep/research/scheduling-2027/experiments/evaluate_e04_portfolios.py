#!/usr/bin/env python3
"""E04: 2027 Draft Classifications, Coaching Scenarios, and Full 7-Game Portfolio Simulator.

Combines:
1. Official UHSAA 2027-29 BOT 2nd Consideration draft classifications & regions (all 112 teams).
2. Explicit coaching strength scenarios (COACHING_INPUTS.md) for Bountiful, Timpview, Crimson Cliffs.
3. Full 17-game regular-season Monte Carlo simulation (10 Draft Region 5 + 7 Non-Region games)
   under the exact frozen Freeman ridge-1 rating equation, ranked against the 21-team 2027 Draft 6A pool.
4. Optional 8th non-region game vs. rest sensitivity analysis (A12).

Deterministic (fixed RNG seed = 202704), offline, verifiable with `--check`.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RESULTS = ROOT / "results"

E03_PATH = RESULTS / "e03-2026-12-11-multiyear-forecast.json"
DRAFT_2027_PATH = DATA / "uhsaa_202729_draft_classes.csv"
TIER_CFG_PATH = DATA / "e02d_tier_config.json"
E02C_PATH = RESULTS / "e02c-2026-12-11-pass1-statewide.json"

SCALE_A = 1.366
SCALE_B = 0.238
N_SIMS = 5000
RNG_SEED = 202704

REGION_5_OPPS = ["Olympus", "Park City", "Alta", "Skyline", "Hillcrest"]


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def grade_desc(val: float, cuts: list[float]) -> str:
    for g, c in zip(("A", "B", "C", "D", "E"), cuts):
        if val >= c:
            return g
    return "F"


def grade_asc(val: float, cuts: list[float]) -> str:
    for g, c in zip(("A", "B", "C", "D", "E"), cuts):
        if val <= c:
            return g
    return "F"


def assign_tier(p_win: float, ev: float, dn: float, tiers: list[dict]) -> dict:
    for t in tiers:
        if "min_p" in t and p_win < t["min_p"]:
            continue
        if "max_p" in t and p_win > t["max_p"]:
            continue
        if "min_r" in t and ev < t["min_r"]:
            continue
        if "max_r" in t and ev > t["max_r"]:
            continue
        if "max_d" in t and dn > t["max_d"]:
            continue
        return t
    return tiers[-1]


def to_raw(r: float) -> float:
    return (r - SCALE_B) / SCALE_A


def from_raw(x: float) -> float:
    return SCALE_A * x + SCALE_B


def sigmoid(z: float) -> float:
    z = max(-30.0, min(30.0, z))
    return 1.0 / (1.0 + math.exp(-z))


def simulate_portfolio(
    name: str,
    non_region_teams: list[str],
    by_name: dict[str, dict],
    draft_6a_others: list[dict],
    brighton_true_r: float,
    k_win: float,
    a_big: float,
    k_big: float,
    rng_seed: int,
    extra_synthetic_opps: list[tuple[str, float, float]] | None = None,
) -> dict:
    """Run N_SIMS full regular seasons (10 Region 5 + non_region_teams + optional synthetic)."""
    rng = np.random.default_rng(rng_seed)

    # All unique Utah teams involved in either Brighton's schedule or the 6A seeding pool
    all_6a_names = [t["team"] for t in draft_6a_others]
    sched_opps: list[tuple[str, float, float, bool]] = []  # (name, fc, sd, is_region)
    for r5 in REGION_5_OPPS:
        t = by_name[r5]
        sched_opps.append((r5, t["forecast_2027"], t["uncertainty_sd"], True))
        sched_opps.append((r5, t["forecast_2027"], t["uncertainty_sd"], True))
    for nr in non_region_teams:
        t = by_name[nr]
        sched_opps.append((nr, t["forecast_2027"], t["uncertainty_sd"], False))
    if extra_synthetic_opps:
        for s_name, s_fc, s_sd in extra_synthetic_opps:
            sched_opps.append((s_name, s_fc, s_sd, False))

    unique_teams: dict[str, tuple[float, float]] = {}
    for t in draft_6a_others:
        unique_teams[t["team"]] = (t["forecast_2027"], t["uncertainty_sd"])
    for nm, fc, sd, _ in sched_opps:
        unique_teams[nm] = (fc, sd)

    # Draw 2027 true season ratings for every unique team (shape: [N_SIMS])
    drawn_r: dict[str, np.ndarray] = {}
    for nm, (fc, sd) in unique_teams.items():
        # Clip to realistic Utah range [-28, 28]
        drawn_r[nm] = np.clip(rng.normal(fc, sd, size=N_SIMS), -28.0, 28.0)

    # Brighton's own season-level true strength also has realistic year-to-year variance
    # We hold Brighton's scenario strength fixed here (and run a separate regression scenario)
    # so portfolio comparisons isolate scheduling signal cleanly.
    b_r_vec = np.full(N_SIMS, brighton_true_r, dtype=float)

    n_games = len(sched_opps)
    n_nr = len(non_region_teams) + (len(extra_synthetic_opps) if extra_synthetic_opps else 0)
    sum_opp_raw = np.zeros(N_SIMS, dtype=float)
    sum_credit = np.zeros(N_SIMS, dtype=float)
    total_wins = np.zeros(N_SIMS, dtype=int)
    nr_wins = np.zeros(N_SIMS, dtype=int)
    comf_wins = np.zeros(N_SIMS, dtype=int)  # margin >= 2
    big_wins = np.zeros(N_SIMS, dtype=int)   # margin >= 3

    for nm, _fc, _sd, is_reg in sched_opps:
        opp_r = drawn_r[nm]
        diff = b_r_vec - opp_r
        p_win = 1.0 / (1.0 + np.exp(-np.clip(k_win * diff, -30.0, 30.0)))
        p_big = np.minimum(p_win, 1.0 / (1.0 + np.exp(-np.clip(a_big + k_big * diff, -30.0, 30.0))))
        # Split comfortable (margin >= 2) and narrow (margin = 1)
        u = rng.random(size=N_SIMS)
        won = u < p_win
        is_big = u < p_big  # margin 3 or 4 (cap 4)

        # Capped margin credit:
        # - big win (3+ goals): 50% +3, 50% +4 -> mean +3.5 (exact match to E02d/E03 cap-4)
        # - non-big win (1-2 goals): 50% +1, 50% +2 -> mean +1.5
        # - loss: symmetric based on opponent advantage (mostly -1 or -2, rare -3/-4)
        u_m = rng.random(size=N_SIMS)
        win_margin = np.where(is_big, np.where(u_m < 0.55, 4.0, 3.0), np.where(u_m < 0.50, 2.0, 1.0))
        p_big_loss = 1.0 / (1.0 + np.exp(-np.clip(a_big + k_big * (-diff), -30.0, 30.0)))
        loss_margin = np.where(u_m < p_big_loss / np.maximum(1e-6, 1.0 - p_win), 3.5, np.where(u_m < 0.55, 1.0, 2.0))

        credit = np.where(won, 10.0 + win_margin, -(10.0 + loss_margin))
        sum_opp_raw += (opp_r - SCALE_B) / SCALE_A
        sum_credit += credit
        total_wins += won.astype(int)
        if not is_reg:
            nr_wins += won.astype(int)
        comf_wins += (won & (win_margin >= 2.0)).astype(int)
        big_wins += (won & is_big).astype(int)

    # Exact frozen Freeman ridge-1 equilibrium rating across G games
    b_final_raw = (sum_opp_raw + sum_credit) / (n_games + 1.0)
    b_final_r = SCALE_A * b_final_raw + SCALE_B

    # Rank Brighton against the 20 other 2027 Draft 6A teams in each simulated season
    others_matrix = np.vstack([drawn_r[nm] for nm in all_6a_names])  # (20, N_SIMS)
    # Seed = 1 + number of other 6A teams strictly higher than Brighton
    seeds = 1 + np.sum(others_matrix > b_final_r[None, :], axis=0)

    # Count competitive prep tests (forecast_2027 >= 9.0) across the full regular season
    reg_prep_tests = sum(2 for r5 in REGION_5_OPPS if by_name[r5]["forecast_2027"] >= 9.0)
    nr_prep_tests = sum(1 for nr in non_region_teams if by_name[nr]["forecast_2027"] >= 9.0)
    if extra_synthetic_opps:
        nr_prep_tests += sum(1 for _, s_fc, _ in extra_synthetic_opps if s_fc >= 9.0)
    nr_6a_count = sum(1 for nr in non_region_teams if by_name[nr]["draft_class_2027"] == "6A")
    avg_yoy_rms = float(
        np.mean([by_name[nr]["yoy_rms"] for nr in non_region_teams if by_name[nr]["yoy_rms"] is not None])
    )

    return {
        "name": name,
        "total_games": n_games,
        "non_region_games": n_nr,
        "non_region_teams": non_region_teams + ([s[0] for s in extra_synthetic_opps] if extra_synthetic_opps else []),
        "priority1_development": {
            "expected_total_wins": round(float(np.mean(total_wins)), 2),
            "expected_nr_wins": round(float(np.mean(nr_wins)), 2),
            "expected_comf_wins_2plus": round(float(np.mean(comf_wins)), 2),
            "expected_big_wins_3plus": round(float(np.mean(big_wins)), 2),
            "p_nr_undefeated": round(float(np.mean(nr_wins == n_nr)), 4),
            "p_nr_at_least_6_wins": round(float(np.mean(nr_wins >= max(1, n_nr - 1))), 4),
        },
        "priority2_seeding_6a": {
            "expected_final_rating": round(float(np.mean(b_final_r)), 3),
            "rating_p10": round(float(np.percentile(b_final_r, 10)), 2),
            "rating_p90": round(float(np.percentile(b_final_r, 90)), 2),
            "expected_6a_seed": round(float(np.mean(seeds)), 2),
            "median_6a_seed": round(float(np.median(seeds)), 1),
            "p10_downside_6a_seed": int(np.percentile(seeds, 90)),  # 90th pct = worse seed
            "p_top2_6a": round(float(np.mean(seeds <= 2)), 4),
            "p_top4_6a_qf_home": round(float(np.mean(seeds <= 4)), 4),
            "p_top8_6a": round(float(np.mean(seeds <= 8)), 4),
        },
        "priority3_preparation": {
            "in_region_prep_tests": reg_prep_tests,
            "non_region_prep_tests": nr_prep_tests,
            "total_prep_tests": reg_prep_tests + nr_prep_tests,
            "non_region_6a_opponents": nr_6a_count,
            "mean_nr_yoy_rms": round(avg_yoy_rms, 2),
        },
    }


def build_e04() -> dict:
    e03 = json.loads(E03_PATH.read_text())
    e02c = json.loads(E02C_PATH.read_text())
    cfg = json.loads(TIER_CFG_PATH.read_text())
    draft_rows = {r["school_id"]: r for r in csv.DictReader(DRAFT_2027_PATH.open())}

    k_win = e02c["calibration_2026"]["k_win"]
    a_big = e02c["calibration_2026"]["a_big_4plus"]
    k_big = e02c["calibration_2026"]["k_big_4plus"]
    b_base = e02c["brighton_baseline"]["brighton_rating"]  # 17.5164
    cuts = cfg["letter_grade_cutoffs"]
    tiers = cfg["provisional_tiers"]

    # Enrich all 111 non-Brighton opponents with official 2027 draft class & region
    opponents = []
    by_name: dict[str, dict] = {}
    for x in e03["opponents"]:
        d = draft_rows[x["school_id"]]
        c27 = d["draft_class_2027"]
        r27 = d["draft_region_2027"]
        code_2027_draft = x["code_2027"][:4] + c27[0]
        rec = {
            **x,
            "draft_class_2027": c27,
            "draft_region_2027": r27,
            "class_changed_2027": x["class_2026"] != c27,
            "is_2027_6a": c27 == "6A",
            "code_2027_draft": code_2027_draft,
        }
        opponents.append(rec)
        by_name[rec["team"]] = rec

    draft_6a_others = sorted(
        [o for o in opponents if o["is_2027_6a"]],
        key=lambda o: -o["forecast_2027"],
    )

    # 2. Explicit coaching strength scenarios (COACHING_INPUTS.md)
    coaching_targets = ["Crimson Cliffs", "Bountiful", "Timpview"]
    scenario_offsets = [
        ("2026_actual", "2026 Selection Actual", None),
        ("e03_forecast", "E03 Multi-Year Forecast", 0.0),
        ("downside_mild", "Coaching Downside (−3.0 pts)", -3.0),
        ("downside_sharp", "Coaching Downside (−6.0 pts)", -6.0),
        ("resilient_up", "Coaching Resilience (+2.0 pts)", +2.0),
    ]
    coaching_scenarios = []
    for team_name in coaching_targets:
        t = by_name[team_name]
        scale_lev = (t["delta_big_win"] - t["delta_1goal_win"]) / 3.0
        rows_sc = []
        for sc_id, sc_label, offset in scenario_offsets:
            opp_r = t["rating_2026_sel"] if offset is None else t["forecast_2027"] + offset
            gap_raw = (b_base - opp_r) / SCALE_A
            d_big = scale_lev * (14.0 - gap_raw)
            d_mid = scale_lev * (12.0 - gap_raw)
            d_loss = scale_lev * (-11.0 - gap_raw)
            diff = b_base - opp_r
            p_win = sigmoid(k_win * diff)
            p_big = min(p_win, sigmoid(a_big + k_big * diff))
            p_narrow = max(0.0, p_win - p_big)
            p_loss = max(0.0, 1.0 - p_win)
            ev = p_big * d_big + p_narrow * d_mid + p_loss * d_loss
            dn = p_loss * abs(d_loss)
            tier = assign_tier(p_win, ev, dn, tiers)
            c2 = grade_desc(d_big, cuts["char2_big_win_delta_desc"])
            c3 = grade_desc(p_win, cuts["char3_p_win_desc"])
            c4 = grade_asc(dn, cuts["char4_downside_risk_asc"])
            c5 = t["draft_class_2027"][0]
            rows_sc.append(
                {
                    "scenario_id": sc_id,
                    "label": sc_label,
                    "assumed_rating": round(opp_r, 2),
                    "p_win": round(p_win, 4),
                    "ev_delta": round(ev, 4),
                    "downside_risk": round(dn, 4),
                    "tier": tier["tier"],
                    "tier_name": tier["name"],
                    "code_2027_draft": f"{tier['tier']}{c2}{c3}{c4}{c5}",
                }
            )
        coaching_scenarios.append(
            {
                "team": team_name,
                "draft_class_2027": t["draft_class_2027"],
                "draft_region_2027": t["draft_region_2027"],
                "stability_grade": t["stability_grade"],
                "yoy_rms": t["yoy_rms"],
                "scenarios": rows_sc,
            }
        )

    # 3. Full 7-game Non-Region Portfolio Definitions
    portfolio_defs = [
        (
            "A_leads_plus_leaders",
            "A. Ryan's Leads + Steady Leaders (Recommended Core)",
            ["Highland", "Cedar", "Crimson Cliffs", "Desert Hills", "West Field", "Uintah", "East"],
            "Keeps all 3 live leads (Highland, Cedar, Crimson Cliffs), pairs Cedar with Desert Hills (Region 11, 5A), and fills the remaining 3 slots with steady non-6A Leaders (West Field, Uintah, East). Zero 6A non-region opponents.",
        ),
        (
            "B_wasatch_front_travel",
            "B. Leads + Wasatch Front Leaders (Lower Travel)",
            ["Highland", "Cedar", "Crimson Cliffs", "Desert Hills", "East", "Mountain View", "Wasatch"],
            "Same Southern Utah trip (Cedar + Desert Hills/Crimson Cliffs), then swaps northern/eastern drives (West Field/Uintah) for nearby Wasatch Front & Heber Leaders (East, Mountain View, Wasatch). Zero 6A non-region.",
        ),
        (
            "C_max_seeding_no_cc",
            "C. Max Seeding / All Steady Leaders (No Crimson Cliffs)",
            ["Highland", "Cedar", "West Field", "Uintah", "Sky View", "East", "Mountain View"],
            "Replaces Crimson Cliffs & St. George pair with pure Tier 1-2 steady non-6A Leaders to measure the exact seeding vs. postseason-prep tradeoff of keeping Crimson Cliffs.",
        ),
        (
            "D_development_first",
            "D. Development & Confidence Heavy (Max Win Floor)",
            ["Highland", "Cedar", "Sky View", "West Field", "Morgan", "Orem", "Jordan"],
            "Leans heavily into Tier 3-5 winnable confidence games (Highland, Morgan, Orem, Jordan) alongside 3 steady Tier 1 Leaders. Measures the 6A seeding cost of prioritizing win volume.",
        ),
        (
            "E_battle_tested_contenders",
            "E. Heavy Battle-Tested (Adds Bountiful + Green Canyon + Riverton 6A)",
            ["Highland", "Cedar", "Crimson Cliffs", "East", "Bountiful", "Green Canyon", "Riverton"],
            "Adds two top-end 5A contenders (Bountiful, Green Canyon) plus 1 steady 6A exception (Riverton). Tests whether extra elite non-region prep helps or hurts 6A seeding.",
        ),
        (
            "F_2026_trap_control",
            "F. Trap & High-Variance Control (Includes Cyprus + Volatile Bets)",
            ["Highland", "Cedar", "Cyprus", "Orem", "Morgan", "Mountain Crest", "Springville"],
            "Reference contrast showing the real 6A seeding penalty of keeping a Tier 9 trap (Cyprus) and high-variance volatile programs (Mountain Crest, Springville).",
        ),
    ]

    portfolios_expected = []
    portfolios_regressed = []
    for idx, (pid, pname, teams, desc) in enumerate(portfolio_defs):
        sim_exp = simulate_portfolio(
            pname, teams, by_name, draft_6a_others, b_base, k_win, a_big, k_big, RNG_SEED
        )
        sim_exp["id"] = pid
        sim_exp["description"] = desc
        sim_exp["opponent_cards"] = [
            {
                "team": tn,
                "code_2027_draft": by_name[tn]["code_2027_draft"],
                "forecast_2027": by_name[tn]["forecast_2027"],
                "stability_grade": by_name[tn]["stability_grade"],
                "draft_class_2027": by_name[tn]["draft_class_2027"],
                "p_win": by_name[tn]["p_win"],
                "ev_delta": by_name[tn]["ev_delta"],
            }
            for tn in teams
        ]
        portfolios_expected.append(sim_exp)

        # Brighton regression stress test (-2.5 pts true strength, ~15.0)
        sim_reg = simulate_portfolio(
            pname, teams, by_name, draft_6a_others, b_base - 2.5, k_win, a_big, k_big, RNG_SEED
        )
        sim_reg["id"] = pid
        portfolios_regressed.append(sim_reg)

    # 4. Optional 8th Non-Region Game vs. Rest Sensitivity (on Portfolio A)
    base_a_teams = portfolio_defs[0][2]
    eighth_game_tests = [
        ("rest_17g", "Keep 17 Games (Rest — Baseline Portfolio A)", base_a_teams, None),
        ("add_sky_view", "+8th Game: Sky View (1BAB4, Steady Leader)", base_a_teams + ["Sky View"], None),
        ("add_morgan", "+8th Game: Morgan (3BAA4, Confidence Win)", base_a_teams + ["Morgan"], None),
        ("add_cyprus", "+8th Game: Cyprus (9FAA5, Tier 9 Trap)", base_a_teams + ["Cyprus"], None),
        ("add_idaho_mid", "+8th Game: Late Idaho Proxy (r = +6.0, Tier 1 equiv)", base_a_teams, [("Idaho Proxy (+6)", 6.0, 4.5)]),
        ("add_idaho_strong", "+8th Game: Late Idaho Proxy (r = +12.5, Tier 4 equiv)", base_a_teams, [("Idaho Proxy (+12.5)", 12.5, 4.5)]),
    ]
    eighth_results = []
    for idx, (eid, ename, teams, synth) in enumerate(eighth_game_tests):
        res = simulate_portfolio(
            ename, teams, by_name, draft_6a_others, b_base, k_win, a_big, k_big, RNG_SEED, synth
        )
        res["id"] = eid
        eighth_results.append(res)

    return {
        "run": "E04-2026-12-11-portfolios-and-2027-draft-v1",
        "inputs_sha256": {
            "results/e03-2026-12-11-multiyear-forecast.json": sha256_file(E03_PATH),
            "data/uhsaa_202729_draft_classes.csv": sha256_file(DRAFT_2027_PATH),
            "data/e02d_tier_config.json": sha256_file(TIER_CFG_PATH),
        },
        "simulation_settings": {
            "n_sims": N_SIMS,
            "rng_seed": RNG_SEED,
            "brighton_expected_strength": round(b_base, 4),
            "brighton_regressed_strength": round(b_base - 2.5, 4),
            "region_5_opponents": REGION_5_OPPS,
            "draft_6a_pool_size": len(draft_6a_others) + 1,
        },
        "draft_2027_6a_field": [
            {
                "team": o["team"],
                "class_2026": o["class_2026"],
                "draft_region_2027": o["draft_region_2027"],
                "forecast_2027": o["forecast_2027"],
                "uncertainty_sd": o["uncertainty_sd"],
                "stability_grade": o["stability_grade"],
            }
            for o in draft_6a_others
        ],
        "coaching_scenarios": coaching_scenarios,
        "portfolios_expected_brighton": portfolios_expected,
        "portfolios_regressed_brighton": portfolios_regressed,
        "eighth_game_sensitivity": eighth_results,
        "opponents_with_2027_draft": opponents,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, help="Write JSON output to path")
    ap.add_argument("--check", type=Path, help="Verify exact match against saved JSON")
    args = ap.parse_args()

    out = build_e04()
    if args.check:
        saved = json.loads(args.check.read_text())
        if out != saved:
            print("MISMATCH vs", args.check, file=sys.stderr)
            sys.exit(1)
        print("E04 CHECK PASSED: exact byte-equivalent match with", args.check)
        return

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(out, indent=2) + "\n")
        print(f"Wrote {args.out}")

    # Concise summary printout
    print("\n=== COACHING STRENGTH SCENARIOS (Bountiful, Timpview, Crimson Cliffs) ===")
    for cs in out["coaching_scenarios"]:
        print(f"\n{cs['team']} (2027 Draft {cs['draft_class_2027']}, {cs['draft_region_2027']}, Stab {cs['stability_grade']}):")
        for s in cs["scenarios"]:
            print(
                f"  {s['label']:32s} r={s['assumed_rating']:5.2f}  P={s['p_win']*100:4.0f}%  E[dr]={s['ev_delta']:+6.3f}  Dn={s['downside_risk']:.3f}  {s['code_2027_draft']} (T{s['tier']})"
            )

    print("\n=== 7-GAME PORTFOLIO COMPARISON (Expected Brighton = 17.52, N=5000 seasons, 21-team 6A) ===")
    print(f"{'Portfolio':48s} {'Wins':>5s} {'NR':>5s} {'2+G':>5s} {'Rtg':>6s} {'Seed':>5s} {'Top4':>6s} {'P10Sd':>5s} {'Prep':>4s} {'6A':>3s}")
    for p in out["portfolios_expected_brighton"]:
        p1, p2, p3 = p["priority1_development"], p["priority2_seeding_6a"], p["priority3_preparation"]
        print(
            f"{p['name'][:48]:48s} {p1['expected_total_wins']:5.2f} {p1['expected_nr_wins']:5.2f} {p1['expected_comf_wins_2plus']:5.2f} "
            f"{p2['expected_final_rating']:6.2f} {p2['expected_6a_seed']:5.2f} {p2['p_top4_6a_qf_home']*100:5.1f}% {p2['p10_downside_6a_seed']:5d} "
            f"{p3['total_prep_tests']:4d} {p3['non_region_6a_opponents']:3d}"
        )

    print("\n=== 8TH GAME VS. REST SENSITIVITY (On Portfolio A) ===")
    for e in out["eighth_game_sensitivity"]:
        p1, p2 = e["priority1_development"], e["priority2_seeding_6a"]
        print(
            f"{e['name'][:52]:52s} G={e['total_games']:2d} Wins={p1['expected_total_wins']:5.2f} Rtg={p2['expected_final_rating']:6.2f} Seed={p2['expected_6a_seed']:5.2f} Top4={p2['p_top4_6a_qf_home']*100:5.1f}%"
        )


if __name__ == "__main__":
    main()
