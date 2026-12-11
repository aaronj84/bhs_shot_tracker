#!/usr/bin/env python3
"""E00: audit the legacy inputs and reproduce descriptive 2026 fits offline."""

import argparse
import csv
import hashlib
import io
import json
import subprocess
import sys
from collections import Counter, defaultdict
from dataclasses import replace
from datetime import date, timedelta
from math import log
from pathlib import Path

import numpy as np

WORKSPACE = Path(__file__).resolve().parents[1]
MAXPREP = WORKSPACE.parents[1]
GAMES = MAXPREP / "data/ut_girls_soccer_2026.csv"
TEAMS = MAXPREP / "data/ut_girls_soccer_2026_teams.csv"
SEPT = MAXPREP / "data/ut_girls_rankings_2026-09-13.csv"
OCT = WORKSPACE / "data/mp_5a_2026-10-07_transcript.csv"
LEGACY_GAMES_REF = "11721aa008f1763f993b7ca059c0b4c39e5cd5a6:maxprep/data/ut_girls_soccer_2026.csv"
sys.path.insert(0, str(MAXPREP / "deClaude"))

from mp_bethel import bethel_strengths, make_dow_result_dominant, projected_winning_percentage
from mp_rating import (
    Game, MAXPREPS_PARAMS, MAXPREPS_SCALE, bradley_terry, drop_forfeits, load_games,
    margin_power_rating, to_maxpreps_scale, uhsaa_rpi,
)


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def records(games):
    out = defaultdict(lambda: [0, 0, 0])
    for game in games:
        for team, sign in ((game.home, game.sign), (game.away, -game.sign)):
            out[team][{1: 0, -1: 1, 0: 2}[sign]] += 1
    return out


def coverage(rows, teams, games):
    graph = defaultdict(set)
    for game in games:
        graph[game.home].add(game.away)
        graph[game.away].add(game.home)
    remaining = set(graph)
    component_sizes = []
    while remaining:
        queue = [remaining.pop()]
        size = 0
        while queue:
            size += 1
            neighbors = graph[queue.pop()] & remaining
            remaining.difference_update(neighbors)
            queue.extend(neighbors)
        component_sizes.append(size)

    match_keys = Counter(
        (r["date"], *sorted((r["home_team_id"], r["away_team_id"])))
        for r in rows if r["home_team_id"] and r["away_team_id"]
    )
    contest_keys = Counter(r["contest_id"] for r in rows if r["contest_id"])
    team_ids = {t["team_id"] for t in teams}
    aliases = defaultdict(set)
    for row in rows:
        for side in ("home", "away"):
            aliases[row[f"{side}_team_id"]].add(row[f"{side}_team"].strip())
    return {
        "first_listed": min(r["date"] for r in rows),
        "last_listed": max(r["date"] for r in rows),
        "last_rated": max(g.date for g in games),
        "listed": len(rows),
        "rated": len(games),
        "missing_either_score": sum(not (r["home_score"] and r["away_score"]) for r in rows),
        "forfeit_flag": sum(r["is_forfeit"] == "1" for r in rows),
        "deleted_flag": sum(r["is_deleted"] == "1" for r in rows),
        "neutral_flag": sum(r["neutral"] == "1" for r in rows),
        "shootouts_rated": sum(g.pk_winner is not None for g in games),
        "level_without_pk": [f"{g.date}: {g.home}–{g.away}" for g in games if g.sign == 0],
        "rated_graph_component_sizes": sorted(component_sizes, reverse=True),
        "duplicate_contest_ids": sum(n > 1 for n in contest_keys.values()),
        "duplicate_day_and_team_id_pairs": sum(n > 1 for n in match_keys.values()),
        "rows_missing_team_id": sum(not (r["home_team_id"] and r["away_team_id"]) for r in rows),
        "short_graph_histories": {t: sum(records_) for t, records_ in sorted(records(games).items())
                                  if sum(records_) <= 2},
        "team_metadata_rows": len(teams),
        "missing_classification": sorted(t["display_name"] for t in teams if not t["classification"]),
        "num_missing_region": sum(not t["region"] for t in teams),
        "ids_absent_from_team_metadata": sorted(set(aliases) - team_ids - {""}),
        "ids_with_multiple_display_names": sorted(sorted(v) for v in aliases.values() if len(v) > 1),
    }


def freeman(games, **changes):
    return margin_power_rating(games, **{**MAXPREPS_PARAMS, **changes})


def bethel(games):
    dow = make_dow_result_dominant(cap=5, margin_share=0.25, floor=0.05)
    strengths, _ = bethel_strengths(games, degree_of_win=dow, iterations=400)
    return strengths


def rating_variants(games):
    yield "win_pct", {t: (w + 0.5 * d) / (w + l + d) for t, (w, l, d) in records(games).items()}
    yield "rpi_baseline_45_45_10", {t: row["rpi"] for t, row in uhsaa_rpi(games).items()}
    yield "bradley_terry_map", bradley_terry(games)
    yield "bethel_result_dominant_log_strength", {t: log(s) for t, s in bethel(games).items()}
    yield "freeman_shipped", freeman(games)
    yield "freeman_cap5_only", freeman(games, cap=5)
    yield "freeman_bonus6_only", freeman(games, result_bonus=6)
    yield "freeman_no_bonus", freeman(games, result_bonus=0)
    yield "freeman_pk_win_zero_margin", freeman(games, pk_margin=0)
    yield "freeman_pk_mislabeled_as_draws", freeman([replace(g, pk_winner=None) for g in games])


def tied_ranks(values):
    # Average the observed rating ties (e.g. values rounded to one decimal in 5A).
    return np.array([1 + sum(y < x for y in values) + 0.5 * (sum(y == x for y in values) - 1)
                     for x in values])


def describe_fit(ratings, target):
    pool = [row for row in sorted(target, key=lambda x: int(x["rank"])) if row["team"] in ratings]
    names = [row["team"] for row in pool]
    pt = np.array([float(row["rating"]) for row in pool])
    x = np.array([ratings[t] for t in names])
    r_order = sorted(names, key=lambda t: (-ratings[t], t))
    k = min(len(names), 16)
    design = np.column_stack((x, np.ones(len(x))))
    scale = np.linalg.lstsq(design, pt, rcond=None)[0]
    resid = design @ scale - pt
    rank_rho = float(np.corrcoef(tied_ranks(x), tied_ranks(pt))[0, 1])
    return {
        "matched": len(names),
        "spearman_rating_ties_averaged": round(rank_rho, 4),
        "top16_matched_overlap": len(set(names[:k]) & set(r_order[:k])),
        "top4_matched_order": r_order[:4],
        "brighton_rank_in_matched_pool": r_order.index("Brighton") + 1,
        "affine_refit_rmse_in_sample": round(float(np.sqrt(np.mean(resid**2))), 4),
    }


def snapshot_fit(all_games, snapshot, cutoff):
    games = [g for g in all_games if g.date <= cutoff]
    target = read_csv(snapshot)
    raw = freeman(games)
    scaled = to_maxpreps_scale(raw)
    rating_residuals = {
        row["team"]: scaled[row["team"]] - float(row["rating"])
        for row in target if row["team"] in scaled
    }
    game_records = records(games)
    record_differences = {}
    for row in target:
        name = row["team"]
        if name in game_records:
            record = "-".join(map(str, game_records[name]))
            if record != row["record"]:
                record_differences[name] = {"graph": record, "published": row["record"]}
    return {
        "game_cutoff_inclusive": cutoff,
        "rated": len(games),
        "shootouts_rated": sum(g.pk_winner is not None for g in games),
        "target_rows": len(target),
        "unmatched_target_names": sorted({r["team"] for r in target} - scaled.keys()),
        "record_match_count": len(rating_residuals) - len(record_differences),
        "record_differences": record_differences,
        "largest_fixed_freeman_residuals": {
            t: round(rating_residuals[t], 3)
            for t in sorted(rating_residuals, key=lambda t: -abs(rating_residuals[t]))[:5]
        },
        "fixed_freeman_rmse": round(float(np.sqrt(np.mean(np.array(list(rating_residuals.values()))**2))), 4),
        "fixed_freeman_brighton_model_minus_published": round(rating_residuals["Brighton"], 4),
        "models": {name: describe_fit(ratings, target) for name, ratings in rating_variants(games)},
    }


def sept_record_cutoff_sweep(games):
    observed = {r["team"]: r["record"] for r in read_csv(SEPT)}
    out = {}
    for offset in range(7):
        cutoff = (date(2026, 9, 7) + timedelta(days=offset)).isoformat()
        counts = records(g for g in games if g.date <= cutoff)
        agreements = sum(observed[t] == "-".join(map(str, counts[t])) for t in observed if t in counts)
        out[cutoff] = {"matching_records": agreements, "matched_names": len(observed.keys() & counts.keys())}
    return out


def score_sensitivities(games, cutoff):
    base = [g for g in drop_forfeits(games) if g.date <= cutoff]
    match, = [g for g in base if g.home == "Brighton" and g.away == "Hillcrest" and g.date == "2026-08-11"]
    cyprus, = [g for g in games if g.home == "Cyprus" and g.away == "Brighton" and g.date == "2026-08-13"]
    if not cyprus.is_deleted:
        raise ValueError("This sensitivity assumes the legacy input excludes the Cyprus game")
    rest = [g for g in base if g != match]
    worlds = {
        "remove_hillcrest_win": rest,
        "replace_with_1_2_lone_peak_loss": rest + [replace(match, away="Lone Peak", home_score=1, away_score=2)],
        "replace_with_4_0_hillcrest_win": rest + [replace(match, home_score=4)],
        "replace_with_5_0_hillcrest_win": rest + [replace(match, home_score=5)],
        "admit_cyprus_8_0_once": base + [replace(cyprus, is_deleted=False)],
        "admit_cyprus_4_0_once": base + [replace(cyprus, is_deleted=False, away_score=4)],
    }
    pool = {r["team"] for r in read_csv(SEPT)}
    out = {}
    for name, rate in (
        ("freeman_rtg", lambda g: to_maxpreps_scale(freeman(g))),
        ("bethel_balanced_schedule_win_pct", lambda g: projected_winning_percentage(bethel(g))),
    ):
        baseline = rate(base)
        matched = pool & baseline.keys()

        def rank(ratings):
            if matched != pool & ratings.keys():
                raise ValueError("Comparison changed the matched team population")
            return sorted(matched, key=lambda t: (-ratings[t], t)).index("Brighton") + 1

        out[name] = {
            "baseline_brighton_rank_in_matched_pool": rank(baseline),
            "baseline_brighton_rating": round(baseline["Brighton"], 5),
            "baseline_hillcrest_rating": round(baseline["Hillcrest"], 5),
            "deltas_vs_observed_graph": {},
        }
        for label, world in worlds.items():
            r = rate(world)
            out[name]["deltas_vs_observed_graph"][label] = {
                "brighton_rating": round(r["Brighton"] - baseline["Brighton"], 5),
                "brighton_rank_places_gained": rank(baseline) - rank(r),
            }
    return out


def september_lineage(games):
    """Replay the September Cyprus analysis, then cross scorer with cutoff."""
    archived = subprocess.check_output(["git", "show", LEGACY_GAMES_REF], cwd=WORKSPACE)
    legacy_rows = csv.DictReader(io.StringIO(archived.decode("utf-8")))
    # This vintage has no shootout-winner or deletion columns.
    legacy = [
        Game(r["date"], r["home_team"].strip(), r["away_team"].strip(),
             int(r["home_score"]), int(r["away_score"]),
             neutral=r["neutral"] == "1", is_forfeit=r["is_forfeit"] == "1")
        for r in legacy_rows if r["home_score"] and r["away_score"]
    ]
    target = {r["team"] for r in read_csv(SEPT)}

    def legacy_margin(scored):
        return margin_power_rating([replace(g, pk_winner=None) for g in scored],
                                   cap=5, ridge=1, result_bonus=1, home_adv=None, max_iter=200)

    def shipped(scored):
        return to_maxpreps_scale(freeman(scored))

    specs = {
        "early_margin_goal_scale": legacy_margin,
        "shipped_freeman_rating_points": shipped,
        "bethel_balanced_schedule_win_pct": lambda g: projected_winning_percentage(bethel(g)),
    }

    def comparison(scored, cutoff, models):
        through = [g for g in scored if g.date <= cutoff]
        cyprus, = [g for g in through if (g.date, g.home, g.away) == ("2026-08-13", "Cyprus", "Brighton")]
        before = drop_forfeits(g for g in through if g != cyprus)
        after = [*before, replace(cyprus, is_deleted=False)]
        result = {}
        for model in models:
            rate = specs[model]
            r0, r1 = rate(before), rate(after)
            pool = target & r0.keys()
            if pool != target & r1.keys():
                raise ValueError("Comparison changed the matched team population")

            def rank(ratings):
                return sorted(pool, key=lambda t: (-ratings[t], t)).index("Brighton") + 1

            result[model] = {
                "brighton_rating_before": round(r0["Brighton"], 5),
                "brighton_rating_after": round(r1["Brighton"], 5),
                "brighton_rating_change": round(r1["Brighton"] - r0["Brighton"], 5),
                "brighton_rank_before_and_after": [rank(r0), rank(r1)],
                "matched_teams": len(pool),
            }
        return {"rated_games_before_and_after": [len(before), len(after)], "models": result}

    early, shipped_name, bethel_name = specs
    return {
        "run": "E00a-2026-12-10-september-lineage-v1",
        "legacy_games_git_ref": LEGACY_GAMES_REF,
        "legacy_games_sha256": hashlib.sha256(archived).hexdigest(),
        "later_input_sha256": {
            str(p.relative_to(MAXPREP)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (GAMES, SEPT, MAXPREP / "deClaude/mp_rating.py", MAXPREP / "deClaude/mp_bethel.py")
        },
        "legacy_margin_settings": {
            "cap": 5, "ridge": 1, "result_bonus": 1, "home_advantage": "estimated",
            "pk_winner": "ignored", "max_iter": 200,
        },
        "original_games_through_2026-09-12": comparison(legacy, "2026-09-12", (early, bethel_name)),
        "later_games_by_cutoff": {
            cutoff: comparison(games, cutoff, (early, shipped_name))
            for cutoff in ("2026-09-09", "2026-09-12")
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--out", type=Path, help="Write to a new result file (never overwrite)")
    mode.add_argument("--check", type=Path, help="Verify against a saved result")
    parser.add_argument("--september-lineage", action="store_true", help="Replay the original Cyprus case (requires Git history)")
    args = parser.parse_args()
    games = load_games(str(GAMES))

    result = september_lineage(games) if args.september_lineage else benchmark(games)
    text = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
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


def benchmark(games):
    rated = drop_forfeits(games)
    sept_cut = "2026-09-12"
    sept_sweep = sept_record_cutoff_sweep(rated)
    record_aligned_cut = max(sept_sweep, key=lambda day: (sept_sweep[day]["matching_records"], day))
    return {
        "run": "E00-2026-12-10-recovery-v1",
        "input_sha256": {
            str(p.relative_to(MAXPREP)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (GAMES, TEAMS, SEPT, OCT, MAXPREP / "deClaude/mp_rating.py", MAXPREP / "deClaude/mp_bethel.py")
        },
        "parameters_freeman": MAXPREPS_PARAMS,
        "scale_freeman": MAXPREPS_SCALE,
        "csv_scored": len(games),
        "coverage": coverage(read_csv(GAMES), read_csv(TEAMS), rated),
        "sept_record_cutoff_sweep": sept_sweep,
        "sept13_statewide": snapshot_fit(rated, SEPT, sept_cut),
        "sept13_statewide_record_aligned": snapshot_fit(rated, SEPT, record_aligned_cut),
        "oct7_5a_transcription": snapshot_fit(rated, OCT, "2026-10-05"),
        "brighton_sept_cut_score_sensitivity_not_a_forecast": score_sensitivities(games, record_aligned_cut),
    }


if __name__ == "__main__":
    main()
