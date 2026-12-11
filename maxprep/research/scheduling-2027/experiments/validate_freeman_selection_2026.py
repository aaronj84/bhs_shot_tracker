#!/usr/bin/env python3
"""E01b: test frozen Freeman against the official UHSAA pre-playoff tables."""

import argparse
import json
from pathlib import Path
from statistics import mean

from capture_uhsaa_selection_2026 import ARCHIVE, CLASS_COUNTS
from validate_freeman_2026 import (
    DATA, MANIFEST_FILE, MATCH_FILE, MAXPREP, OCT05, OCT07, PARAMS, SCALE, TEAM_FILE,
    choose_releases, compare_pair, ranked, rate_graph, read_csv, record_check,
    reconstructed_inputs, school_team_id, sha256, summary,
)

SELECTION = DATA / "uhsaa_2026_gsoccer_selection.csv"
CALENDAR = "https://uhsaa.org/calendar/?class=&gender=Girls&includePast=1&sport=Soccer"


def published_tables(teams):
    observed = {c: {} for c in CLASS_COUNTS}
    seen = set()
    for r in read_csv(SELECTION):
        team_id = school_team_id(r["school_id"])
        if team_id not in teams or team_id in seen:
            raise ValueError(f"Unknown or repeated selection team: {r['school']}")
        seen.add(team_id)
        observed[r["classification"]][team_id] = {
            "rank": int(r["rank"]), "rating": float(r["rating"]), "record": r["record"],
        }
    for c, rows in observed.items():
        if [r["rank"] for r in rows.values()] != list(range(1, CLASS_COUNTS[c] + 1)):
            raise ValueError(f"Missing selection ranks in {c}")
    return observed, seen


def seeding_check(published, rated, teams):
    model_rank = ranked({t: rated[t] for t in published})
    rows = [
        {
            "team": teams[t]["team"], "team_id": t, "published_record": row["record"],
            "published_rating": row["rating"], "published_rank": row["rank"],
            "freeman_rating": round(rated[t], 5), "freeman_rank": model_rank[t],
            "rating_error": round(rated[t] - row["rating"], 5),
        }
        for t, row in published.items()
    ]
    return {
        "n": len(rows),
        "rating": summary([rated[t] - r["rating"] for t, r in published.items()]),
        "rank_mae": round(mean(abs(r["published_rank"] - r["freeman_rank"]) for r in rows), 4),
        "exact_rank_count": sum(r["published_rank"] == r["freeman_rank"] for r in rows),
        "teams": rows,
    }


def first_round_check(final, published, rows):
    by_seed = {r["rank"]: t for t, r in published.items()}
    expected = {tuple(sorted((by_seed[n], by_seed[17 - n]))) for n in range(1, 9)}
    actual = {
        k[1:] for k, c in final.items()
        if c.stage == "round-of-16" and c.game.home in published and c.game.away in published
    }
    return {
        "actual_first_round_matchups": len(actual),
        "matchups_explained_by_published_ranks": len(actual & expected),
        "freeman_top16_overlap": sum(r["published_rank"] <= 16 and r["freeman_rank"] <= 16 for r in rows),
        "freeman_top8_overlap": sum(r["published_rank"] <= 8 and r["freeman_rank"] <= 8 for r in rows),
    }


def run():
    historical, final, snapshots, teams = reconstructed_inputs()
    observed, seen = published_tables(teams)
    graphs, audit = choose_releases(historical, final, snapshots, teams)
    selected = {}
    for cutoff in ("2026-10-06", "2026-10-09"):
        graph = {
            k: c for k, c in final.items()
            if c.stage == "regular-season" and c.game.date <= cutoff
        }
        selected[cutoff] = graph, rate_graph(graph, teams)

    classes = {}
    for classification, published in observed.items():
        cutoff, reveal = ("2026-10-06", "2026-10-07") if classification == "2A" else ("2026-10-09", "2026-10-10")
        graph, rated = selected[cutoff]
        check = seeding_check(published, rated, teams)
        classes[classification] = {
            "scheduled_last_regular_season_date": cutoff, "scheduled_reveal_date": reveal,
            "source": f"{ARCHIVE}{classification}final.php",
            "record_audit": record_check(graph, published, teams),
            **check,
        }
        if classification in ("5A", "6A"):
            classes[classification]["bracket_check"] = first_round_check(final, published, check["teams"])

    end = "UHSAA-5A-selection"
    graph, rated = selected["2026-10-09"]
    update = compare_pair(
        "Oct-05", end, {"Oct-05": graphs["Oct-05"], end: graph},
        {"Oct-05": snapshots["Oct-05"], end: observed["5A"]},
        {"Oct-05": rate_graph(graphs["Oct-05"], teams), end: rated}, teams,
    )
    later = [r for c in ("3A", "4A", "5A", "6A") for r in classes[c]["teams"]]
    return {
        "run": "E01b-2026-12-10-selection-v1",
        "scorer": {"source": "51254fd", "params": PARAMS, "scale": SCALE},
        "calendar_source": CALENDAR, "state_playoff_games_rated": 0,
        "inputs_sha256": {
            str(p.relative_to(MAXPREP)): sha256(p.read_bytes())
            for p in (SELECTION, DATA / MATCH_FILE, DATA / TEAM_FILE, DATA / MANIFEST_FILE, OCT05, OCT07,
                      MAXPREP / "data/ut_girls_soccer_2026.csv", MAXPREP / "deClaude/mp_rating.py")
        },
        "graph_teams_not_in_selection_tables": sorted(teams[t]["team"] for t in teams.keys() - seen),
        "rating_summary_3a_to_6a": {"n": len(later), **summary([r["rating_error"] for r in later])},
        "classes": classes,
        "oct5_to_5a_selection_anchored": {"start_record_audit": audit["Oct-05"], **update},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--out", type=Path, help="New result file; do not overwrite")
    mode.add_argument("--check", type=Path, help="Verify against a saved result")
    args = parser.parse_args()
    text = json.dumps(run(), indent=2, sort_keys=True, allow_nan=False) + "\n"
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
