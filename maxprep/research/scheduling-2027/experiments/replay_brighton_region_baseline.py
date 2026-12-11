#!/usr/bin/env python3
"""E02b: Brighton draft Region 5 vs 2026 Region 6 baseline under frozen Freeman."""

import argparse
import json
from collections import Counter
from pathlib import Path

from validate_freeman_2026 import (
    DATA, MANIFEST_FILE, MATCH_FILE, MAXPREP, PARAMS, SCALE, TEAM_FILE,
    Contest, Game, match_key, rate_graph, reconstructed_inputs, records, sha256,
)
from validate_freeman_selection_2026 import SELECTION, published_tables

INPUT = DATA / "e02b_brighton_region_inputs.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def team_games(graph, team, opponents=None, side=None):
    return {
        k: c for k, c in graph.items()
        if team in k[1:] and (opponents is None or any(o in k[1:] for o in opponents))
        and (side is None or getattr(c.game, side) == team)
    }


def drop(graph, keys):
    return {k: c for k, c in graph.items() if k not in keys}


def contest(day, home, away, home_margin):
    return Contest(Game(day, home, away, max(0, home_margin), max(0, -home_margin)),
                   home if home_margin > 0 else away)


def audit_graph(graph, teams, cutoff, cap):
    count = Counter(t for k in graph for t in k[1:])
    for k, c in graph.items():
        g = c.game
        require(c.stage == "regular-season" and not g.is_deleted, f"Unexpected stage/deletion: {k}")
        require(k[1:] == match_key(k[0], g.home, g.away)[1:], f"Wrong participants: {k}")
        require((g.date == k[0] <= cutoff) if g.date else k[0].startswith("scenario:"), f"Bad date: {k}")
    rated = Counter(t for k, c in graph.items() if not c.game.is_forfeit for t in k[1:])
    require(rated.keys() == count.keys() == teams.keys(), "Team population changed")
    max_utah = max(count[t] for t, row in teams.items() if row["state"] == "UT")
    require(max_utah <= cap, f"Utah contest cap exceeded: {max_utah} > {cap}")
    return {"record_games": len(graph), "rated_games": sum(rated.values()) // 2, "teams": len(rated),
            "playoff_games": 0, "max_utah_team_games": max_utah}


def reserve_slots(graph, specs, rule):
    slots = []
    for team, departing, sides in specs:
        for side in sides:
            eligible = team_games(graph, team, departing, side)
            require(eligible, f"No departing-region fixture for {team} ({side})")
            select = min if rule == "earliest-departing-region-slots" else max
            slots.append(select(eligible))
    require(len(set(slots)) == len(slots) == 3, "Capacity slot controls overlap")
    require(not any(graph[k].game.is_forfeit for k in slots), "Reserved slot was a forfeit")
    return slots


def fixture_row(c, teams):
    g = c.game
    return {"date": g.date, "home": teams[g.home]["team"], "away": teams[g.away]["team"],
            "home_score": g.home_score, "away_score": g.away_score}


def summarize_brighton(graph, teams, brighton, region_opponents):
    rated = rate_graph(graph, teams)
    rec = records(graph)[brighton]
    reg_games = team_games(graph, brighton, region_opponents)
    reg_rec = records(reg_games)[brighton]
    all_opps = [c.game.away if c.game.home == brighton else c.game.home
                for c in team_games(graph, brighton).values() if not c.game.is_forfeit]
    reg_opps = [c.game.away if c.game.home == brighton else c.game.home
                for c in reg_games.values() if not c.game.is_forfeit]
    return {
        "brighton_games": len(all_opps),
        "brighton_record": rec,
        "region_games": len(reg_opps),
        "region_record": reg_rec,
        "brighton_rating": round(rated[brighton], 4),
        "mean_overall_opp_rating": round(sum(rated[o] for o in all_opps) / len(all_opps), 4),
        "mean_region_opp_rating": round(sum(rated[o] for o in reg_opps) / len(reg_opps), 4),
    }


def set_brighton_margin(graph, key, brighton, brighton_margin):
    c = graph[key]
    g = c.game
    hm = brighton_margin if g.home == brighton else -brighton_margin
    return {**graph, key: contest(g.date, g.home, g.away, hm)}


def run():
    settings = json.loads(INPUT.read_text(encoding="utf-8"))
    cutoff, cap = settings["cutoff_inclusive"], settings["utah_contest_cap_scenario"]
    _, final, _, teams = reconstructed_inputs()
    full = {k: c for k, c in final.items() if c.stage == "regular-season" and c.game.date <= cutoff}
    audit_graph(full, teams, cutoff, cap)
    published, _ = published_tables(teams)
    actual_records = records(full)
    require(all(actual_records[t] == v["record"] for g in published.values() for t, v in g.items()),
            "Selection records mismatch")

    by_name = {r["team"]: t for t, r in teams.items()}
    brighton = by_name["Brighton"]
    alta = by_name["Alta"]
    bountiful = by_name["Bountiful"]
    hillcrest = by_name["Hillcrest"]
    olympus = by_name["Olympus"]
    park_city = by_name["Park City"]

    old_opps = {by_name[n] for n in settings["brighton"]["old_opponents"]}
    draft_opps = {by_name[n] for n in settings["brighton"]["draft_opponents"]}
    hc_dep = {by_name[n] for n in settings["hillcrest_departing_region_opponents"]}
    pc_dep = {by_name[n] for n in settings["park_city_departing_region_opponents"]}

    hc_info = settings["hillcrest_existing_match"]
    hc_key = match_key(hc_info["date"], brighton, hillcrest)
    require(hc_key in full and full[hc_key].game.home == brighton, "Expected Aug. 11 Brighton home vs Hillcrest")

    # Identify Brighton's 2026 losses to Alta (home 0-1, away 1-2), Olympus (away 1-2), Bountiful (away 0-4).
    alta_home_key = next(k for k, c in team_games(full, brighton, {alta}, "home").items())
    bountiful_away_key = next(k for k, c in team_games(full, brighton, {bountiful}, "away").items())
    olympus_away_key = next(k for k, c in team_games(full, brighton, {olympus}, "away").items())
    alta_away_key = next(k for k, c in team_games(full, brighton, {alta}, "away").items())

    departing_old_region = set(team_games(full, brighton, old_opps - draft_opps).keys())
    require(len(departing_old_region) == 6, "Expected 6 departing Brighton Region 6 games")

    actual_ref = summarize_brighton(full, teams, brighton, old_opps)
    controls = {}

    for rule in settings["reserve_controls"]:
        reserves = reserve_slots(
            full,
            [(hillcrest, hc_dep, ("home",)), (park_city, pc_dep, ("home", "away"))],
            rule,
        )
        base = drop(full, reserves)
        # Shared 4-game non-region backdrop: drop Aug. 11 Hillcrest from Old Region 6 comparison so both
        # regimes share the exact same 4 non-region games (Orem, Cedar, Cyprus, Morgan).
        old_base = drop(base, {hc_key})
        draft_base = drop(base, departing_old_region)

        # Synthetic new Region 5 fixtures: away at Hillcrest, home vs Park City, away at Park City.
        k_hc_away = match_key("scenario:brighton_away_hillcrest", hillcrest, brighton)
        k_pc_home = match_key("scenario:brighton_home_park_city", brighton, park_city)
        k_pc_away = match_key("scenario:brighton_away_park_city", park_city, brighton)

        scenarios = {}
        for m in settings["stipulated_win_margins"]:
            # 1) Aaron's exact 2-loss scenario: lose 1 to Olympus (1-2 A) and 1 to Alta (1-2 A), win all others.
            old_2loss = set_brighton_margin(
                set_brighton_margin(old_base, alta_home_key, brighton, m),
                bountiful_away_key, brighton, m,
            )
            draft_2loss = set_brighton_margin(draft_base, alta_home_key, brighton, m)
            draft_2loss[k_hc_away] = contest("", hillcrest, brighton, -m)
            draft_2loss[k_pc_home] = contest("", brighton, park_city, m)
            draft_2loss[k_pc_away] = contest("", park_city, brighton, -m)

            audit_graph(old_2loss, teams, cutoff, cap)
            audit_graph(draft_2loss, teams, cutoff, cap)

            # 2) Alternative 2-loss in Draft Region 5: lose 1 to Olympus (1-2 A) and 1 to Park City (away -1), sweep Alta.
            draft_2loss_pc = set_brighton_margin(
                set_brighton_margin(draft_2loss, alta_away_key, brighton, m),
                k_pc_away, brighton, settings["stipulated_loss_margin"],
            )
            audit_graph(draft_2loss_pc, teams, cutoff, cap)

            # 3) Draft Region 5 with 3 extra non-region wins (to reach 17 games) vs representative 2026 opponents
            # spanning strong/mid/weak tiers (not recommendations — pure rating-level benchmarks).
            o_res = summarize_brighton(old_2loss, teams, brighton, old_opps)
            d_res = summarize_brighton(draft_2loss, teams, brighton, draft_opps)
            d_pc_res = summarize_brighton(draft_2loss_pc, teams, brighton, draft_opps)

            scenarios[f"win_margin_+{m}"] = {
                "old_region_6_10_2_oly_alta_losses": o_res,
                "draft_region_5_8_2_oly_alta_losses": d_res,
                "draft_minus_old_rating": round(d_res["brighton_rating"] - o_res["brighton_rating"], 4),
                "draft_region_5_8_2_oly_pc_losses": d_pc_res,
                "draft_oly_pc_minus_oly_alta": round(d_pc_res["brighton_rating"] - d_res["brighton_rating"], 4),
            }

        controls[rule] = {
            "removed_for_capacity": [fixture_row(full[k], teams) for k in reserves],
            "scenarios": scenarios,
        }

    return {
        "run": settings["version"],
        "scorer": {"source": "51254fd", "params": PARAMS, "scale": SCALE},
        "inputs_sha256": {str(p.relative_to(MAXPREP)): sha256(p.read_bytes()) for p in (
            INPUT, DATA / MATCH_FILE, DATA / TEAM_FILE, DATA / MANIFEST_FILE, SELECTION, MAXPREP / "deClaude/mp_rating.py"
        )},
        "actual_2026_brighton_reference": actual_ref,
        "venue_slot_controls": controls,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--out", type=Path, help="New result file; do not overwrite")
    mode.add_argument("--check", type=Path, help="Verify against a saved result")
    args = parser.parse_args()
    result = run()
    text = json.dumps(result, indent=2, allow_nan=False) + "\n"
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
