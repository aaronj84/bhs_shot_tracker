#!/usr/bin/env python3
"""E02d: Assign provisional 1-9 overall fit tiers on unrounded metrics and audit boundary cases."""

import argparse
import json
import math
from collections import Counter, defaultdict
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
from score_pass1_opponents import build_normal_system, fit_logistic_1d, grade_asc, grade_desc
from validate_freeman_2026 import (
    DATA, MANIFEST_FILE, MATCH_FILE, MAXPREP, PARAMS, SCALE, TEAM_FILE,
    match_key, rate_graph, reconstructed_inputs, records, sha256,
)
from validate_freeman_selection_2026 import SELECTION, published_tables

CONFIG_FILE = DATA / "e02d_tier_config.json"


def assign_tier(p, r, d, tiers):
    """Evaluate ordered criterion rules on unrounded P, R, D; return first matching tier dict."""
    for rule in tiers:
        if "min_p" in rule and p < rule["min_p"]:
            continue
        if "max_p_exclusive" in rule and not (p < rule["max_p_exclusive"]):
            continue
        if "min_r" in rule and r < rule["min_r"]:
            continue
        if "max_d" in rule and d > rule["max_d"]:
            continue
        return rule
    raise ValueError("No fallback tier matched")


def compute_unrounded_opponents():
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

    # Calibrate empirical Utah win & big-win logistic curves on 2026 decided regular-season games.
    full_rated = rate_graph(full, teams)
    diffs_win, y_win, diffs_big, y_big = [], [], [], []
    for c in full.values():
        g = c.game
        if g.is_forfeit or g.sign == 0:
            continue
        diff = full_rated[g.home] - full_rated[g.away]
        diffs_win.extend([diff, -diff])
        y_win.extend([1.0 if g.sign > 0 else 0.0, 1.0 if g.sign < 0 else 0.0])
        diffs_big.extend([diff, -diff])
        y_big.extend([1.0 if g.margin >= 4 else 0.0, 1.0 if g.margin <= -4 else 0.0])

    k_win = float(fit_logistic_1d(diffs_win, y_win, fit_intercept=False)[0])
    a_big, k_big = map(float, fit_logistic_1d(diffs_big, y_big, fit_intercept=True))

    # Build E02b Draft Region 5 baseline (+2 wins, latest-departing-region-slots).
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
    b_rating = SCALE[0] * float(raw[b]) + SCALE[1]
    rec_full = records(full)

    items = []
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
        d_mid = delta_for(2)
        d_one = delta_for(1)
        d_loss = delta_for(-1)

        rating_diff = b_rating - opp_rating
        p_win = 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, k_win * rating_diff))))
        p_big = min(p_win, 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, a_big + k_big * rating_diff)))))
        p_narrow = max(0.0, p_win - p_big)
        p_loss = max(0.0, 1.0 - p_win)
        ev_delta = p_big * d_big + p_narrow * d_mid + p_loss * d_loss
        downside = p_loss * abs(d_loss)

        items.append({
            "team": teams[tid]["team"],
            "team_id": tid,
            "class_2026": class_of[tid],
            "in_draft_region_5": tid in draft_opps,
            "record_2026": rec_full[tid],
            "rating_baseline": opp_rating,
            "delta_big_win": d_big,
            "delta_1goal_win": d_one,
            "delta_1goal_loss": d_loss,
            "p_win": p_win,
            "p_big_win": p_big,
            "ev_delta": ev_delta,
            "downside_risk": downside,
        })
    return b_rating, {"rated_decided_games": len(diffs_win) // 2, "k_win": k_win, "a_big": a_big, "k_big": k_big}, items


def run():
    cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    cuts = cfg["letter_grade_cutoffs"]
    tiers = cfg["provisional_tiers"]
    b_rating, cal, items = compute_unrounded_opponents()

    rows = []
    for x in items:
        c2 = grade_desc(x["delta_big_win"], cuts["char2_big_win_delta_desc"])
        c3 = grade_desc(x["p_win"], cuts["char3_p_win_desc"])
        c4 = grade_asc(x["downside_risk"], cuts["char4_downside_risk_asc"])
        c5 = x["class_2026"][0]
        matched = assign_tier(x["p_win"], x["ev_delta"], x["downside_risk"], tiers)
        t_num = matched["tier"]
        code = f"{t_num}{c2}{c3}{c4}{c5}"
        rows.append({
            "team": x["team"],
            "team_id": x["team_id"],
            "class_2026": x["class_2026"],
            "in_draft_region_5": x["in_draft_region_5"],
            "record_2026": x["record_2026"],
            "tier": t_num,
            "tier_name": matched["name"],
            "tier_rule": matched["rule_text"],
            "code": code,
            "letters": f"{c2}{c3}{c4}",
            "rating_baseline": round(x["rating_baseline"], 4),
            "delta_big_win": round(x["delta_big_win"], 5),
            "delta_1goal_win": round(x["delta_1goal_win"], 5),
            "delta_1goal_loss": round(x["delta_1goal_loss"], 5),
            "p_win": round(x["p_win"], 5),
            "p_big_win": round(x["p_big_win"], 5),
            "ev_delta": round(x["ev_delta"], 5),
            "downside_risk": round(x["downside_risk"], 5),
        })

    rows.sort(key=lambda r: (r["tier"], -r["ev_delta"], -r["rating_baseline"]))

    # Tier summary
    by_tier = defaultdict(list)
    for r in rows:
        by_tier[r["tier"]].append(r)

    tier_summary = []
    for t in tiers:
        n = t["tier"]
        grp = by_tier[n]
        tier_summary.append({
            "tier": n,
            "name": t["name"],
            "rule": t["rule_text"],
            "count": len(grp),
            "count_excl_reg5": sum(not r["in_draft_region_5"] for r in grp),
            "letter_patterns": dict(Counter(r["letters"] for r in grp).most_common()),
            "representative_opponents": [
                {"team": r["team"], "code": r["code"], "rating": round(r["rating_baseline"], 2),
                 "p_win": round(r["p_win"], 3), "ev_delta": round(r["ev_delta"], 3), "downside": round(r["downside_risk"], 3)}
                for r in grp[:4]
            ],
        })

    # Same letter pattern -> multiple tiers (coherence check)
    by_letters = defaultdict(list)
    for r in rows:
        by_letters[r["letters"]].append(r)
    split_letter_groups = {
        pat: {
            "tiers": dict(Counter(r["tier"] for r in grp)),
            "examples": [{"team": r["team"], "code": r["code"], "p_win": round(r["p_win"], 4),
                          "ev_delta": round(r["ev_delta"], 4), "downside": round(r["downside_risk"], 4)} for r in grp],
        }
        for pat, grp in sorted(by_letters.items())
        if len({r["tier"] for r in grp}) > 1
    }

    # Boundary sensitivity checks: perturb key thresholds modestly and count tier movers.
    def sensitivity(label, mutator):
        alt_tiers = json.loads(json.dumps(tiers))
        mutator(alt_tiers)
        moved = []
        for x in items:
            base_t = assign_tier(x["p_win"], x["ev_delta"], x["downside_risk"], tiers)["tier"]
            alt_t = assign_tier(x["p_win"], x["ev_delta"], x["downside_risk"], alt_tiers)["tier"]
            if base_t != alt_t:
                moved.append({"team": x["team"], "from_tier": base_t, "to_tier": alt_t})
        return {"perturbation": label, "teams_moved": len(moved), "movers": moved}

    sensitivities = [
        sensitivity("Tier 1 min_p 0.90 -> 0.92", lambda ts: ts[0].update(min_p=0.92)),
        sensitivity("Tier 1 min_r 0.25 -> 0.30", lambda ts: ts[0].update(min_r=0.30)),
        sensitivity("Tier 1 max_d 0.15 -> 0.12", lambda ts: ts[0].update(max_d=0.12)),
        sensitivity("Tier 3 min_r 0.10 -> 0.15", lambda ts: ts[2].update(min_r=0.15)),
        sensitivity("Tier 4 min_p 0.70 -> 0.75", lambda ts: ts[3].update(min_p=0.75)),
        sensitivity("Tier 8 min_r -0.25 -> -0.20", lambda ts: ts[7].update(min_r=-0.20)),
    ]

    return {
        "run": cfg["version"],
        "scorer": {"source": "51254fd", "params": PARAMS, "scale": SCALE},
        "inputs_sha256": {str(p.relative_to(MAXPREP)): sha256(p.read_bytes()) for p in (
            CONFIG_FILE, E02B_INPUT, DATA / MATCH_FILE, DATA / TEAM_FILE, DATA / MANIFEST_FILE, SELECTION
        )},
        "brighton_baseline": {
            "scenario": "E02b Draft Region 5 (8-2 region, 12-2 overall, +2 wins, latest reserves)",
            "brighton_rating": round(b_rating, 4),
        },
        "calibration_2026": {k: round(v, 5) if isinstance(v, float) else v for k, v in cal.items()},
        "tier_summary": tier_summary,
        "split_letter_groups": split_letter_groups,
        "threshold_sensitivity": sensitivities,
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
