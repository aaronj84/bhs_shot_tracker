#!/usr/bin/env python3
"""E01: conditional release-change tests and an untouched final-level check."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from math import sqrt
from pathlib import Path
from statistics import mean

from freeze_e01_graph import (
    DATA, MANIFEST_FILE, MATCH_FILE, NOV27, OCT01, TEAM_FILE,
    match_key, read_csv, school_team_id, sha256,
)

MAXPREP = DATA.parents[2]
LEGACY = MAXPREP / "data/ut_girls_soccer_2026.csv"
SEP13 = MAXPREP / "data/ut_girls_rankings_2026-09-13.csv"
OCT05 = DATA / "mp_5a_2026-10-05_recovered.csv"
OCT07 = DATA / "mp_5a_2026-10-07_transcript.csv"
CYPRUS_LEGACY_ID = "88a92167-0beb-4ea8-8c36-a34a3d176bbf"
MATERIAL_CHANGE = 0.25  # rating points; reporting threshold, not a fit parameter
PARAMS = {"cap": 4.0, "ridge": 1.0, "result_bonus": 10.0, "pk_margin": 1.0, "home_adv": 0.0}
SCALE = (1.366, 0.238)  # pinned to the October calibration; never re-fit

sys.path.insert(0, str(MAXPREP / "deClaude"))
from mp_rating import Game, margin_power_rating


@dataclass(frozen=True)
class Contest:
    game: Game
    winner: str | None
    stage: str = "regular-season"
    cyprus_reinstatement: bool = False


def reconstructed_inputs():
    manifest = json.loads((DATA / MANIFEST_FILE).read_text(encoding="utf-8"))
    for name, digest in manifest["outputs_sha256"].items():
        if sha256((DATA / name).read_bytes()) != digest:
            raise ValueError(f"{name} does not match the frozen graph manifest")
    teams = {r["team_id"]: r for r in read_csv(DATA / TEAM_FILE)}
    aliases = {
        name: team_id for team_id, r in teams.items() for name in (r["team"], r["archive_name"])
    }
    final = {}
    forfeits = {}
    for r in read_csv(DATA / MATCH_FILE):
        h, a, pk = r["home_team_id"], r["away_team_id"], r["pk_winner_team_id"]
        g = Game(
            r["date"], h, a, int(r["home_score"]), int(r["away_score"]),
            neutral=r["venue_basis"].startswith("neutral-"),
            is_forfeit=r["is_forfeit"] == "1", pk_winner=("home" if pk == h else "away") if pk else None,
        )
        key = match_key(g.date, h, a)
        contest = Contest(g, r["record_winner_team_id"] or None, r["stage"])
        final[key] = contest
        if g.is_forfeit:
            forfeits[key] = contest

    historical = {}
    for r in read_csv(LEGACY):
        h, a = r["home_team_id"], r["away_team_id"]
        key = match_key(r["date"], h, a)
        if key in forfeits:
            historical[key] = forfeits[key]  # record-only; never enter a fit
            continue
        cyprus_row = r["contest_id"] == CYPRUS_LEGACY_ID
        if (r["is_deleted"] == "1" and not cyprus_row) or not (r["home_score"] and r["away_score"]):
            continue
        g = Game(
            r["date"], h, a, int(r["home_score"]), int(r["away_score"]),
            is_forfeit=r["is_forfeit"] == "1", pk_winner=r["pk_winner"] or None,
        )
        if key in historical:
            raise ValueError(f"Duplicate historical fixture: {key}")
        historical[key] = Contest(g, h if g.sign > 0 else a if g.sign < 0 else None, cyprus_reinstatement=cyprus_row)
    if sum(c.cyprus_reinstatement for c in historical.values()) != 1:
        raise ValueError("The historically deleted Cyprus fixture was not identified exactly once")

    snapshots = {}
    records_oct07 = {r["team"]: r for r in read_csv(OCT07)}
    for label, path in (("Sep-13", SEP13), ("Oct-01", OCT01), ("Oct-05", OCT05), ("Nov-27", NOV27)):
        rows = {}
        for r in read_csv(path):
            team_id = school_team_id(r["school_id"]) if label == "Nov-27" else aliases[r["team"]]
            if label == "Oct-05":
                transcription = records_oct07[r["team"]]
                if r["rank"] != transcription["rank"] or abs(float(r["rating"]) - float(transcription["rating"])) > 0.05 + 1e-9:
                    raise ValueError(f"Oct. 7 is not the same displayed order/rounded rating for {r['team']}")
                r["record"] = transcription["record"]
            if team_id in rows or team_id not in teams:
                raise ValueError(f"Duplicate or unknown ranking team: {r['team']}")
            rows[team_id] = {"rating": float(r["rating"]), "rank": int(r["rank"]), "record": r["record"]}
        snapshots[label] = rows
    return historical, final, snapshots, teams


def records(contests):
    observed = defaultdict(Counter)
    for c in contests.values():
        for team in (c.game.home, c.game.away):
            observed[team]["D" if not c.winner else "W" if team == c.winner else "L"] += 1
    return {t: "-".join(str(v[outcome]) for outcome in "WLD") for t, v in observed.items()}


def record_check(contests, published, teams):
    actual = records(contests)
    mismatches = {
        teams[t]["team"]: {"graph": actual.get(t), "published": row["record"]}
        for t, row in published.items() if actual.get(t) != row["record"]
    }
    return {
        "rated_games": sum(not c.game.is_forfeit for c in contests.values()),
        "last_game_in_graph": max(c.game.date for c in contests.values()),
        "team_population": len(actual),
        "matched_records": len(published) - len(mismatches),
        "published_records": len(published),
        "record_mismatches": mismatches,
    }


def at_cutoff(historical, cutoff, include_cyprus):
    return {
        k: m for k, m in historical.items()
        if m.game.date <= cutoff and (include_cyprus or not m.cyprus_reinstatement)
    }


def choose_releases(historical, final, snapshots, teams):
    # Windows set from release dates and the earlier replays, not rating errors.
    windows = {"Sep-13": ("2026-09-07", "2026-09-12"), "Oct-01": ("2026-09-27", "2026-09-30"),
               "Oct-05": ("2026-10-01", "2026-10-04")}
    graphs, audit = {}, {}
    for label, (start, end) in windows.items():
        candidates = []
        lo, hi = date.fromisoformat(start), date.fromisoformat(end)
        for offset in range((hi - lo).days + 1):
            cutoff = (lo + timedelta(days=offset)).isoformat()
            for include in (False, True):
                graph = at_cutoff(historical, cutoff, include)
                check = record_check(graph, snapshots[label], teams)
                candidates.append((cutoff, include, check["matched_records"], graph))
        # On a tie use the latest eligible day, then the archived deletion flag.
        cutoff, include, _, graph = max(candidates, key=lambda x: (x[2], x[0], not x[1]))
        graphs[label] = graph
        audit[label] = {
            "cutoff_inclusive": cutoff, "includes_cyprus_8_0": include,
            "candidates": [
                {"cutoff": day, "includes_cyprus_8_0": inc, "matched_records": n}
                for day, inc, n, _ in candidates
            ],
            **record_check(graph, snapshots[label], teams),
        }
    final_cut = "2026-11-26"
    graphs["Nov-27"] = {k: m for k, m in final.items() if m.game.date <= final_cut}
    audit["Nov-27"] = {
        "cutoff_inclusive": final_cut,
        **record_check(graphs["Nov-27"], snapshots["Nov-27"], teams),
    }
    return graphs, audit


def ranked(values, descending=True):
    ordered = sorted(values, key=lambda t: ((-1 if descending else 1) * values[t], t))
    return {t: i for i, t in enumerate(ordered, start=1)}


def summary(errors):
    return {
        "mae": round(mean(abs(x) for x in errors), 4),
        "rmse": round(sqrt(mean(x * x for x in errors)), 4),
        "mean_error": round(mean(errors), 4),
    }


def pair_summary(rows):
    eligible = [r for r in rows if abs(r["observed_change"]) >= MATERIAL_CHANGE]
    return {
        "n": len(rows),
        "freeman": summary([r["rating_error"] for r in rows]),
        "persistence": summary([r["persistence_error"] for r in rows]),
        "freeman_improved": sum(abs(r["rating_error"]) + 1e-9 < abs(r["persistence_error"]) for r in rows),
        "material_changes": len(eligible),
        "material_directions_correct": sum(r["freeman_change"] * r["observed_change"] > 0 for r in eligible),
        "rank_mae_in_shared_cohort": {
            "freeman": round(mean(abs(r["predicted_end_rank"] - r["observed_end_rank"]) for r in rows), 4),
            "persistence": round(mean(abs(r["start_rank"] - r["observed_end_rank"]) for r in rows), 4),
        },
    }


def score_signature(g):
    goals = tuple(sorted(((g.home, g.home_score), (g.away, g.away_score))))
    pk = g.home if g.pk_winner == "home" else g.away if g.pk_winner == "away" else None
    return goals, pk


def compare_pair(start, end, graphs, snapshots, ratings, teams):
    before, after = snapshots[start], snapshots[end]
    common = before.keys() & after.keys()
    common &= ratings[start].keys() & ratings[end].keys()
    start_record, end_record = records(graphs[start]), records(graphs[end])
    start_rank = ranked({t: before[t]["rank"] for t in common}, descending=False)
    end_rank = ranked({t: after[t]["rank"] for t in common}, descending=False)
    delta = {t: ratings[end][t] - ratings[start][t] for t in common}
    pred = {t: before[t]["rating"] + delta[t] for t in common}
    pred_rank = ranked(pred)
    before_games = {k: c.game for k, c in graphs[start].items() if not c.game.is_forfeit}
    after_games = {k: c.game for k, c in graphs[end].items() if not c.game.is_forfeit}
    added, removed = after_games.keys() - before_games.keys(), before_games.keys() - after_games.keys()
    revised = {
        k for k in before_games.keys() & after_games.keys()
        if score_signature(before_games[k]) != score_signature(after_games[k])
    }
    edits, shootouts = Counter(), Counter()
    for key in added | removed | revised:
        game = after_games[key] if key in after_games else before_games[key]
        edits.update((game.home, game.away))
        if game.pk_winner:
            shootouts.update((game.home, game.away))
    rows = []
    for t in sorted(common, key=lambda t: end_rank[t]):
        r0, r1 = before[t]["rating"], after[t]["rating"]
        rows.append({
            "team": teams[t]["team"], "team_id": t,
            "start_rating": r0, "observed_end_rating": r1, "predicted_end_rating": pred[t],
            "observed_change": round(r1 - r0, 4), "freeman_change": delta[t],
            "rating_error": pred[t] - r1, "persistence_error": r0 - r1,
            "start_rank": start_rank[t], "observed_end_rank": end_rank[t], "predicted_end_rank": pred_rank[t],
            "record_matches_both_releases": start_record.get(t) == before[t]["record"] and end_record.get(t) == after[t]["record"],
            "own_rated_game_edits": edits[t], "own_shootout_edits": shootouts[t],
        })
    subgroups = {
        "both_records_match": [r for r in rows if r["record_matches_both_releases"]],
        "no_own_rated_game_edits": [r for r in rows if not r["own_rated_game_edits"]],
        "with_own_shootout_edit": [r for r in rows if r["own_shootout_edits"]],
    }
    return {
        "matches_added": len(added), "matches_removed": len(removed), "matches_revised": len(revised),
        "all": pair_summary(rows),
        "subgroups": {name: pair_summary(ss) for name, ss in subgroups.items() if ss},
        "teams": [
            {k: round(v, 5) if isinstance(v, float) else v for k, v in r.items()} for r in rows
        ],
    }


def level_check(graph, target, rated, teams):
    cohort = rated.keys() & target.keys()
    expected_order = ranked({t: target[t]["rank"] for t in cohort}, descending=False)
    fitted_order = ranked({t: rated[t] for t in cohort})
    ps = Counter(
        team for c in graph.values() if c.stage != "regular-season" for team in (c.game.home, c.game.away)
    )
    rows = [
        {"team": teams[t]["team"], "published_rating": target[t]["rating"], "freeman_rating": round(rated[t], 5),
         "rating_error": round(rated[t] - target[t]["rating"], 5), "published_rank": expected_order[t],
         "freeman_rank": fitted_order[t], "playoff_games": ps[t]}
        for t in sorted(cohort, key=lambda t: expected_order[t])
    ]
    return {
        "n": len(rows), **summary([r["rating_error"] for r in rows]),
        "top16_matched_overlap": sum(r["published_rank"] <= 16 and r["freeman_rank"] <= 16 for r in rows),
        "rank_mae": round(mean(abs(r["published_rank"] - r["freeman_rank"]) for r in rows), 4),
        "by_playoff_matches": {
            str(n): {"n": len(group), **summary([r["rating_error"] for r in group])}
            for n in sorted({r["playoff_games"] for r in rows})
            if (group := [r for r in rows if r["playoff_games"] == n])
        },
        "teams": rows,
    }


def rate_graph(graph, teams):
    rated = margin_power_rating([c.game for c in graph.values()], **PARAMS)
    if rated.keys() != teams.keys():
        raise ValueError("The Freeman team population differs from the frozen team list")
    return {t: SCALE[0] * r + SCALE[1] for t, r in rated.items()}


def october_tie_sensitivity(historical, audit, snapshots, teams):
    """Report all equally record-compatible October cuts without choosing on error."""
    starts, ends = (
        [(c, at_cutoff(historical, c["cutoff"], c["includes_cyprus_8_0"]))
         for c in audit[label]["candidates"] if c["matched_records"] == audit[label]["matched_records"]]
        for label in ("Oct-01", "Oct-05")
    )
    rows = []
    for left, g0 in starts:
        for right, g1 in ends:
            graphs = {"Oct-01": g0, "Oct-05": g1}
            ratings = {label: rate_graph(g, teams) for label, g in graphs.items()}
            pair = compare_pair("Oct-01", "Oct-05", graphs, snapshots, ratings, teams)
            rows.append({"start": left, "end": right, "matches_added": pair["matches_added"], **pair["all"]})
    return rows


def run(audit_only=False, tie_sensitivity=False):
    historical, final, snapshots, teams = reconstructed_inputs()
    graphs, audit = choose_releases(historical, final, snapshots, teams)
    if audit_only:
        return audit
    if tie_sensitivity:
        return october_tie_sensitivity(historical, audit, snapshots, teams)
    ratings = {label: rate_graph(graph, teams) for label, graph in graphs.items()}
    intervals = (("Oct-01", "Oct-05"), ("Sep-13", "Oct-01"), ("Oct-05", "Nov-27"))
    return {
        "run": "E01-2026-12-10-frozen-freeman-v1",
        "scorer": {"source": "51254fd", "params": PARAMS, "scale": SCALE},
        "material_change_rating_points": MATERIAL_CHANGE,
        "inputs_sha256": {
            str(p.relative_to(MAXPREP)): sha256(p.read_bytes())
            for p in (LEGACY, SEP13, OCT01, OCT05, OCT07, NOV27, DATA / MATCH_FILE, DATA / TEAM_FILE,
                      DATA / MANIFEST_FILE, MAXPREP / "deClaude/mp_rating.py")
        },
        "record_alignment": audit,
        "release_pairs": {
            f"{start}_to_{end}": compare_pair(start, end, graphs, snapshots, ratings, teams)
            for start, end in intervals
        },
        "nov27_unanchored_level_holdout": level_check(
            graphs["Nov-27"], snapshots["Nov-27"], ratings["Nov-27"], teams,
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--out", type=Path, help="New result file; do not overwrite")
    mode.add_argument("--check", type=Path, help="Verify against a saved result")
    parser.add_argument("--audit-only", action="store_true", help="Choose cutoffs by records without running ratings")
    mode.add_argument("--tie-sensitivity", action="store_true", help="Score every record-tied October cutoff")
    args = parser.parse_args()
    text = json.dumps(run(args.audit_only, args.tie_sensitivity), indent=2, sort_keys=True, allow_nan=False) + "\n"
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
