#!/usr/bin/env python3
"""E02c (Pass 1): score all 111 non-Brighton UHSAA schools on the 2026 selection baseline."""

import argparse
import json
import math
from pathlib import Path

import numpy as np

from replay_brighton_region_baseline import (
    INPUT as E02B_INPUT,
    contest,
    drop,
    reserve_slots,
    set_brighton_margin,
    team_games,
)
from validate_freeman_2026 import (
    DATA, MANIFEST_FILE, MATCH_FILE, MAXPREP, PARAMS, SCALE, TEAM_FILE,
    match_key, rate_graph, reconstructed_inputs, records, sha256,
)
from validate_freeman_selection_2026 import SELECTION, published_tables

PARITY_TOL = 1e-7


def fit_logistic_1d(x, y, fit_intercept=False):
    """Simple Newton-Raphson logistic regression on 1D feature x."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    X = np.column_stack([np.ones_like(x), x]) if fit_intercept else x[:, None]
    beta = np.zeros(X.shape[1])
    for _ in range(30):
        eta = np.clip(X @ beta, -30.0, 30.0)
        p = 1.0 / (1.0 + np.exp(-eta))
        w = np.maximum(p * (1.0 - p), 1e-9)
        grad = X.T @ (y - p)
        hess = (X.T * w) @ X
        step = np.linalg.solve(hess + 1e-9 * np.eye(X.shape[1]), grad)
        beta += step
        if np.max(np.abs(step)) < 1e-10:
            break
    return beta


def grade_desc(val, cuts):
    """Map higher-is-better value to A..F given 5 descending thresholds."""
    for letter, cut in zip("ABCDE", cuts):
        if val >= cut:
            return letter
    return "F"


def grade_asc(val, cuts):
    """Map lower-is-better value to A..F given 5 ascending thresholds."""
    for letter, cut in zip("ABCDE", cuts):
        if val <= cut:
            return letter
    return "F"


def build_normal_system(graph, teams):
    idx = {t: i for i, t in enumerate(sorted(teams))}
    n = len(idx)
    A = np.eye(n) * PARAMS["ridge"]
    rhs = np.zeros(n)
    for row in graph.values():
        g = row.game
        if g.is_forfeit:
            continue
        h, a = idx[g.home], idx[g.away]
        A[h, h] += 1.0
        A[a, a] += 1.0
        A[h, a] -= 1.0
        A[a, h] -= 1.0
        goals = g.margin or PARAMS["pk_margin"] * g.sign
        target = max(-PARAMS["cap"], min(goals, PARAMS["cap"])) + PARAMS["result_bonus"] * g.sign
        rhs[h] += target
        rhs[a] -= target
    A_inv = np.linalg.inv(A)
    raw = A_inv @ rhs
    return idx, A_inv, raw


def run():
    e02b = json.loads(E02B_INPUT.read_text(encoding="utf-8"))
    cutoff = e02b["cutoff_inclusive"]
    _, final, _, teams = reconstructed_inputs()
    full = {k: c for k, c in final.items() if c.stage == "regular-season" and c.game.date <= cutoff}
    published, _ = published_tables(teams)
    class_of = {tid: cls for cls, group in published.items() for tid in group}

    by_name = {r["team"]: t for t, r in teams.items()}
    brighton = by_name["Brighton"]
    alta = by_name["Alta"]
    hillcrest = by_name["Hillcrest"]
    park_city = by_name["Park City"]
    old_opps = {by_name[n] for n in e02b["brighton"]["old_opponents"]}
    draft_opps = {by_name[n] for n in e02b["brighton"]["draft_opponents"]}
    hc_dep = {by_name[n] for n in e02b["hillcrest_departing_region_opponents"]}
    pc_dep = {by_name[n] for n in e02b["park_city_departing_region_opponents"]}

    # 1. Calibrate empirical Utah win and big-win (+4) logistic curves on the 945 rated games.
    full_rated = rate_graph(full, teams)
    diffs_win, y_win, diffs_big, y_big = [], [], [], []
    for c in full.values():
        g = c.game
        if g.is_forfeit or g.sign == 0:
            continue
        d = full_rated[g.home] - full_rated[g.away]
        # Symmetrize home/away so zero venue bias matches frozen Freeman.
        diffs_win.extend([d, -d])
        y_win.extend([1.0 if g.sign > 0 else 0.0, 1.0 if g.sign < 0 else 0.0])
        diffs_big.extend([d, -d])
        y_big.extend([1.0 if g.margin >= 4 else 0.0, 1.0 if g.margin <= -4 else 0.0])

    k_win = float(fit_logistic_1d(diffs_win, y_win, fit_intercept=False)[0])
    a_big, k_big = map(float, fit_logistic_1d(diffs_big, y_big, fit_intercept=True))

    # 2. Build Brighton's E02b Draft Region 5 baseline (+2 wins, latest-departing-region-slots).
    reserves = reserve_slots(
        full,
        [(hillcrest, hc_dep, ("home",)), (park_city, pc_dep, ("home", "away"))],
        "latest-departing-region-slots",
    )
    departing_old_region = set(team_games(full, brighton, old_opps - draft_opps).keys())
    alta_home_key = next(k for k in team_games(full, brighton, {alta}, "home"))
    draft_base = set_brighton_margin(drop(full, set(reserves) | departing_old_region), alta_home_key, brighton, 2)
    draft_base[match_key("scenario:brighton_away_hillcrest", hillcrest, brighton)] = contest("", hillcrest, brighton, -2)
    draft_base[match_key("scenario:brighton_home_park_city", brighton, park_city)] = contest("", brighton, park_city, 2)
    draft_base[match_key("scenario:brighton_away_park_city", park_city, brighton)] = contest("", park_city, brighton, -2)

    idx, A_inv, raw = build_normal_system(draft_base, teams)
    b = idx[brighton]
    b_rating = SCALE[0] * raw[b] + SCALE[1]
    rec_full = records(full)

    # Exact rank-one update for adding one game between Brighton and each opponent.
    rows = []
    parity_errors = []
    for tid in sorted(class_of):
        if tid == brighton:
            continue
        o = idx[tid]
        z = np.zeros(len(idx))
        z[b], z[o] = 1.0, -1.0
        lev = A_inv @ z
        denom = 1.0 + float(z @ lev)
        gap = float(raw[b] - raw[o])
        opp_rating = SCALE[0] * float(raw[o]) + SCALE[1]

        def delta_for(margin):
            y = max(-PARAMS["cap"], min(margin, PARAMS["cap"])) + PARAMS["result_bonus"] * (1 if margin > 0 else -1)
            return SCALE[0] * float(lev[b]) * (y - gap) / denom

        d_big = delta_for(4)
        d_one = delta_for(1)
        d_loss = delta_for(-1)

        rating_diff = b_rating - opp_rating
        p_win = 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, k_win * rating_diff))))
        p_big = 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, a_big + k_big * rating_diff))))
        p_big = min(p_big, p_win)
        p_narrow = max(0.0, p_win - p_big)
        p_loss = max(0.0, 1.0 - p_win)
        # Approximate expected rating change using +4 for big wins, +2 for non-big wins, -1 for losses.
        d_mid = delta_for(2)
        ev_delta = p_big * d_big + p_narrow * d_mid + p_loss * d_loss
        downside = p_loss * abs(d_loss)

        # Transparent Pass 1 letter grades (A = best, F = worst):
        # Char 2: Big-win rating return (+4 win delta)
        c2 = grade_desc(d_big, (0.55, 0.30, 0.10, -0.05, -0.25))
        # Char 3: Winnability / control (P(win))
        c3 = grade_desc(p_win, (0.95, 0.85, 0.70, 0.55, 0.40))
        # Char 4: Downside risk (expected rating loss = P(loss) * |d_loss|; lower is better)
        c4 = grade_asc(downside, (0.05, 0.15, 0.35, 0.65, 1.00))
        # Char 5: 2026 classification digit (pure filter tag; does not affect score)
        c5 = class_of[tid][0]

        rows.append({
            "team": teams[tid]["team"],
            "team_id": tid,
            "class_2026": class_of[tid],
            "in_draft_region_5": tid in draft_opps,
            "record_2026": rec_full[tid],
            "rating_baseline": round(opp_rating, 3),
            "delta_big_win": round(d_big, 4),
            "delta_1goal_win": round(d_one, 4),
            "delta_1goal_loss": round(d_loss, 4),
            "p_win": round(p_win, 4),
            "p_big_win": round(p_big, 4),
            "ev_delta": round(ev_delta, 4),
            "downside_risk": round(downside, 4),
            "code_pass1": f"?{c2}{c3}{c4}{c5}",
        })

    # Verify rank-one parity against direct rate_graph on 5 spread-out teams.
    rows.sort(key=lambda r: -r["rating_baseline"])
    for sample_idx in (0, 25, 55, 85, len(rows) - 1):
        r = rows[sample_idx]
        tid = r["team_id"]
        test_g = {**draft_base, match_key("scenario:parity_check", brighton, tid): contest("", brighton, tid, 4)}
        ref = rate_graph(test_g, teams)[brighton] - b_rating
        err = abs(ref - r["delta_big_win"])
        if err > 1e-4 + PARITY_TOL:  # rounded to 4 decimals in row
            raise ValueError(f"Parity error on {r['team']}: {err}")
        parity_errors.append(round(err, 8))

    return {
        "run": "E02c-2026-12-11-pass1-statewide-v1",
        "scorer": {"source": "51254fd", "params": PARAMS, "scale": SCALE},
        "brighton_baseline": {
            "scenario": "E02b Draft Region 5 (8-2 region, 12-2 overall, +2 wins, latest reserves)",
            "brighton_rating": round(b_rating, 4),
        },
        "calibration_2026": {
            "rated_decided_games": len(diffs_win) // 2,
            "k_win": round(k_win, 5),
            "a_big_4plus": round(a_big, 5),
            "k_big_4plus": round(k_big, 5),
        },
        "grade_cutoffs": {
            "char2_big_win_delta_desc": [0.55, 0.30, 0.10, -0.05, -0.25],
            "char3_p_win_desc": [0.95, 0.85, 0.70, 0.55, 0.40],
            "char4_downside_risk_asc": [0.05, 0.15, 0.35, 0.65, 1.00],
            "char5": "2026 UHSAA classification digit (filter tag only; zero weight in score)",
        },
        "parity_check_max_abs_err_rounded": max(parity_errors),
        "opponents_count": len(rows),
        "opponents": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--out", type=Path, help="New result file; do not overwrite")
    mode.add_argument("--check", type=Path, help="Verify against a saved result")
    args = parser.parse_args()
    text = json.dumps(run(), indent=2, allow_nan=False) + "\n"
    if args.check:
        if json.loads(text) != json.loads(args.check.read_text(encoding="utf-8")):
            raise SystemExit(f"Results differ from {args.check}")
        print(f"Verified {args.check}")
    elif args.out:
        with args.out.open("x", encoding="utf-8") as handle:
            handle.write(text)
        print(f"Wrote {args.out}")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
