#!/usr/bin/env python3
"""E02a: score-conditioned Cyprus booking effects on the 2026 selection graph."""

import argparse
import json
from collections import Counter
from itertools import combinations, product
from pathlib import Path

import numpy as np

from validate_freeman_2026 import (
    DATA, MANIFEST_FILE, MATCH_FILE, MAXPREP, PARAMS, SCALE, TEAM_FILE,
    Contest, Game, match_key, rate_graph, reconstructed_inputs, records, sha256,
)
from validate_freeman_selection_2026 import SELECTION, published_tables

INPUT = DATA / "e02a_cyprus_inputs.json"
PARITY_TOL = 1e-7
ZERO_TOL = 1e-10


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
    # A scenario only stipulates margin, not absolute goals or a goal forecast.
    return Contest(Game(day, home, away, max(0, home_margin), max(0, -home_margin)),
                   home if home_margin > 0 else away)


def with_booking(graph, focal_key, focal, brighton_margin):
    g = focal.game
    require(focal_key not in graph, "Brighton–Cyprus booking is already present")
    return {**graph, focal_key: contest(g.date, g.home, g.away, -brighton_margin)}


def audit_graph(graph, teams, cutoff, cap):
    count = Counter(t for k in graph for t in k[1:])
    for k, c in graph.items():
        g = c.game
        require(c.stage == "regular-season" and not g.is_deleted, f"Unexpected stage or deletion: {k}")
        require(k[1:] == match_key(k[0], g.home, g.away)[1:], f"Wrong participants: {k}")
        require((g.date == k[0] <= cutoff) if g.date else k[0].startswith("scenario:"),
                f"Bad date or scenario key: {k}")
    rated = Counter(t for k, c in graph.items() if not c.game.is_forfeit for t in k[1:])
    require(rated.keys() == count.keys() == teams.keys(), "Team population changed")
    max_utah = max(count[t] for t, row in teams.items() if row["state"] == "UT")
    require(max_utah <= cap, f"Utah contest cap exceeded: {max_utah} > {cap}")
    return {"record_games": len(graph), "rated_games": sum(rated.values()) // 2, "teams": len(rated),
            "playoff_games": 0, "max_utah_team_games": max_utah}


def round_robin_check(region, team, opponents):
    for side in ("home", "away"):
        expected = Counter({o: 1 for o in opponents})
        actual = Counter(next(t for t in k[1:] if t != team) for k in team_games(region, team, side=side))
        require(actual == expected, f"Region did not have one {side} fixture per opponent")


def reserve_slots(graph, incoming, departing, rule):
    slots = []
    for team, sides in incoming:
        for side in sides:
            eligible = team_games(graph, team, departing, side)
            require(eligible, "No departing-region fixture for capacity control")
            select = min if rule == "earliest-departing-region-slots" else max
            slots.append(select(eligible))  # key sorts by date, then stable IDs
    require(len(set(slots)) == len(slots) == 3, "Capacity slot controls overlap")
    require(not any(graph[k].game.is_forfeit for k in slots), "A reserved slot was a forfeit")
    return slots


def fixture_row(key, c, teams):
    g = c.game
    return {"date": g.date, "home": teams[g.home]["team"], "away": teams[g.away]["team"],
            "home_score": g.home_score, "away_score": g.away_score,
            "shootout_winner": teams[c.winner]["team"] if g.pk_winner else None}


def transformed(margins):
    return np.clip(margins, -PARAMS["cap"], PARAMS["cap"]) + PARAMS["result_bonus"] * np.sign(margins)


def solve_cases(graph, teams, brighton, cyprus, new_fixtures, regional_margins, focal_margins):
    """Solve the frozen ridge scorer and add one edge for each focal margin."""
    idx = {t: i for i, t in enumerate(sorted(teams))}
    b, c = idx[brighton], idx[cyprus]
    normal = np.eye(len(idx)) * PARAMS["ridge"]
    rhs = np.zeros(len(idx))
    for row in graph.values():
        g = row.game
        if g.is_forfeit:
            continue
        h, a = idx[g.home], idx[g.away]
        normal[h, h] += 1
        normal[a, a] += 1
        normal[h, a] -= 1
        normal[a, h] -= 1
        goals = g.margin or PARAMS["pk_margin"] * g.sign
        target = max(-PARAMS["cap"], min(goals, PARAMS["cap"])) + PARAMS["result_bonus"] * g.sign
        rhs[h] += target
        rhs[a] -= target
    # Work in the Cyprus direction for all three synthetic edges. Brighton's
    # booking is likewise oriented Brighton minus Cyprus regardless of site.
    extra = np.zeros((len(idx), len(new_fixtures)))
    opponents = []
    for i, (_, home, away) in enumerate(new_fixtures):
        rival = idx[away if home == cyprus else home]
        extra[c, i], extra[rival, i] = 1, -1
        opponents.append(rival)
    z = np.zeros(len(idx))
    z[b], z[c] = 1, -1
    normal += extra @ extra.T
    solved = np.linalg.solve(normal, np.column_stack((rhs, extra, z)))
    raw = solved[:, 0, None] + solved[:, 1:-1] @ transformed(regional_margins).T
    leverage = solved[:, -1]
    gap = raw[b] - raw[c]
    # Exact rank-one update: new incident edge changes both the RHS and A.
    update = leverage / (1 + z @ leverage)
    residual = transformed(focal_margins)[None, :] - gap[:, None]
    delta = SCALE[0] * update[b] * residual
    for row in team_games(graph, cyprus).values():
        g = row.game
        if not g.is_forfeit:
            opponents.append(idx[g.away if g.home == cyprus else g.home])
    return {
        "idx": idx, "rating": SCALE[0] * raw + SCALE[1], "residual": residual,
        "scale_update": SCALE[0] * update, "delta": delta,
        "cyprus_sos": SCALE[0] * np.mean(raw[opponents], axis=0) + SCALE[1],
    }


def edited_graph(graph, new_fixtures, cyprus, margins):
    edited = dict(graph)
    for (slot, home, away), m in zip(new_fixtures, margins):
        key = match_key(f"scenario:{slot}", home, away)
        require(key not in edited, "Duplicate synthetic fixture")
        edited[key] = contest("", home, away, int(m if home == cyprus else -m))
    return edited


def assert_parity(graph, teams, solution, row, errors, booking=None):
    reference = rate_graph(graph, teams)
    values = solution["rating"][:, row]
    if booking is not None:
        values = values + solution["scale_update"] * solution["residual"][row, booking]
    error = max(abs(reference[t] - values[i]) for t, i in solution["idx"].items())
    require(error < PARITY_TOL, f"Exact solve differs from frozen Freeman by {error:.3g}")
    errors.append(error)


def points(value):
    return round(float(value), 6) or 0.0


def point_range(values):
    return [points(np.min(values)), points(np.max(values))]


def case_detail(graph, region, focal_key, focal, solution, row, brighton, cyprus, margins):
    season_record = records(graph)
    values = solution["rating"]
    b, c = solution["idx"][brighton], solution["idx"][cyprus]
    return {
        "cyprus_region_record": records(region)[cyprus],
        "without_booking": {
            "brighton_record": season_record[brighton], "cyprus_record": season_record[cyprus],
            "brighton_games": len(team_games(graph, brighton)), "cyprus_games": len(team_games(graph, cyprus)),
            "brighton_rating": points(values[b, row]), "cyprus_rating": points(values[c, row]),
            "cyprus_mean_opponent_rating": points(solution["cyprus_sos"][row]),
        },
        "booking_by_brighton_margin": {
            str(m): {
                "brighton_rating_delta": points(solution["delta"][row, i]),
                "brighton_record": booked_records[brighton], "cyprus_record": booked_records[cyprus],
            }
            for i, m in enumerate(margins)
            for booked_records in (records(with_booking(graph, focal_key, focal, m)),)
        },
    }


def summarize_ranges(cases, margins, cyprus, old_case):
    deltas = np.concatenate([solution["delta"][rows] for solution, rows in cases], axis=0)
    return {
        "score_cases": len(deltas),
        "cyprus_rating_without_booking": point_range(np.concatenate([
            solution["rating"][solution["idx"][cyprus], rows] for solution, rows in cases
        ])),
        "cyprus_mean_opponent_rating_without_booking": point_range(np.concatenate([
            solution["cyprus_sos"][rows] for solution, rows in cases
        ])),
        "brighton_delta_by_margin": {
            m: {
                "draft_booking_delta": point_range(deltas[:, i]),
                "draft_minus_old_booking_delta": point_range(deltas[:, i] - old_case[i]),
                "above_zero": int(np.count_nonzero(deltas[:, i] > ZERO_TOL)),
                "below_zero": int(np.count_nonzero(deltas[:, i] < -ZERO_TOL)),
            }
            for i, m in enumerate(margins)
        },
    }


def run():
    settings = json.loads(INPUT.read_text(encoding="utf-8"))
    cutoff, cap = settings["cutoff_inclusive"], settings["utah_contest_cap_scenario"]
    require(PARAMS["home_adv"] == 0, "This replay requires zero direct venue credit")
    _, final, _, teams = reconstructed_inputs()
    full = {k: c for k, c in final.items() if c.stage == "regular-season" and c.game.date <= cutoff}
    original_audit = audit_graph(full, teams, cutoff, cap)
    require((original_audit["record_games"], original_audit["rated_games"], original_audit["teams"])
            == (949, 945, 117), "Selection graph has drifted from E01b")
    published, _ = published_tables(teams)
    actual_records = records(full)
    require(all(actual_records[t] == v["record"] for group in published.values() for t, v in group.items()),
            "Selection records no longer reconcile")
    by_name = {r["team"]: t for t, r in teams.items()}
    require(len(by_name) == len(teams), "Non-unique archived school names")
    brighton, cyprus, stansbury, tooele = (by_name[n] for n in ("Brighton", "Cyprus", "Stansbury", "Tooele"))
    cyprus_old, cyprus_draft = ({by_name[n] for n in settings["cyprus"][f"{v}_opponents"]}
                                for v in ("old", "draft"))
    brighton_old = {by_name[n] for n in settings["brighton"]["old_opponents"]}
    old_region = team_games(full, cyprus, cyprus_old)
    for team, code, opponents, region in (
        (cyprus, "cyprus", cyprus_old, old_region),
        (brighton, "brighton", brighton_old, team_games(full, brighton, brighton_old)),
    ):
        round_robin_check(region, team, opponents)
        require(records(region)[team] == settings[code]["observed_old_region_record"], "Old region record mismatch")

    def verified_fixture(host, visitor, home_score, away_score, data):
        k = match_key(data["date"], host, visitor)
        row = full[k]
        g = row.game
        require((g.home, g.away, g.home_score, g.away_score) == (host, visitor, data[home_score], data[away_score])
                and not (g.is_forfeit or g.pk_winner), f"Did not find verified fixture: {k}")
        return k, row

    focal_key, focal = verified_fixture(cyprus, brighton, "cyprus_score", "brighton_score",
                                        settings["brighton_existing_match"])
    tooele_key, tooele_game = verified_fixture(tooele, cyprus, "tooele_score", "cyprus_score",
                                              settings["tooele_existing_match"])
    require(set(team_games(full, cyprus, {stansbury, tooele})) == {tooele_key}
            and set(team_games(full, brighton, {cyprus})) == {focal_key}, "Unexpected focal pairing counts")
    no_booking = drop(full, {focal_key})
    departing = team_games(old_region, cyprus, cyprus_old - cyprus_draft)
    keep_region = drop(old_region, departing)
    new_fixtures = (("home_stansbury", cyprus, stansbury), ("away_stansbury", stansbury, cyprus),
                    ("home_tooele", cyprus, tooele))
    illustrative = tuple(settings["illustrative_draft_margins_for_cyprus"][slot] for slot, _, _ in new_fixtures)
    decided = [m for m in range(-int(PARAMS["cap"]), int(PARAMS["cap"]) + 1) if m]
    grid = list(product(decided, repeat=len(new_fixtures)))
    example = grid.index(illustrative)
    endings = np.asarray(settings["focal_brighton_goal_margins"])
    ending_keys = [str(m) for m in endings]
    no_new_scores = np.zeros((1, 0), dtype=int)
    cap_win, close_win, narrow_loss = [ending_keys.index(m) for m in ("8", "1", "-1")]
    capped_four = ending_keys.index("4")

    def pair_rows(graph):
        return [fixture_row(k, graph[k], teams) for k in sorted(graph)]

    parity_errors = []
    actual = solve_cases(no_booking, teams, brighton, cyprus, (), no_new_scores, endings)
    assert_parity(no_booking, teams, actual, 0, parity_errors)
    assert_parity(full, teams, actual, 0, parity_errors, cap_win)
    reversed_booking = {**no_booking, focal_key: contest(focal.game.date, brighton, cyprus, 8)}
    assert_parity(reversed_booking, teams, actual, 0, parity_errors, cap_win)
    untrimmed = case_detail(no_booking, old_region, focal_key, focal, actual, 0, brighton, cyprus, endings)
    actual_booked = actual["rating"][:, 0] + actual["scale_update"] * actual["residual"][0, cap_win]

    # Restore the old home/away inventory minus the three newly used dates.
    choices = []
    for side in ("home", "away"):
        eligible = sorted(team_games(departing, cyprus, side=side))
        new_count = sum((h if side == "home" else a) == cyprus for _, h, a in new_fixtures)
        choices.append(list(combinations(eligible, len(eligible) - new_count)))
    backfills = [frozenset(h + a) for h, a in product(*choices)]
    require(len(departing) == 8 and len(backfills) == 24 and len({len(v) for v in backfills}) == 1
            and len(backfills[0]) == 5, "Draft changes did not produce the expected five open slots")
    require(all(len(team_games(full, t)) == cap for t in (stansbury, tooele)), "Incoming teams did not need slot reserves")
    draft_region = edited_graph({**keep_region, tooele_key: tooele_game}, new_fixtures, cyprus, illustrative)
    round_robin_check(draft_region, cyprus, cyprus_draft)
    draft_wins = np.count_nonzero(np.asarray(grid) > 0, axis=1)
    controls = {}
    for rule in settings["reserve_controls"]:
        reserves = reserve_slots(no_booking, ((stansbury, ("home", "away")), (tooele, ("away",))),
                                 {by_name[n] for n in settings["departing_incoming_region_opponents"]}, rule)
        old = drop(no_booking, reserves)
        old_solve = solve_cases(old, teams, brighton, cyprus, (), no_new_scores, endings)
        assert_parity(old, teams, old_solve, 0, parity_errors)
        assert_parity(with_booking(old, focal_key, focal, 8), teams, old_solve, 0, parity_errors, cap_win)
        old_case = case_detail(old, old_region, focal_key, focal, old_solve, 0, brighton, cyprus, endings)
        old_case["audit_without_booking"] = audit_graph(old, teams, cutoff, cap)
        old_case["audit_with_booking"] = audit_graph(with_booking(old, focal_key, focal, 8), teams, cutoff, cap)
        rewired = drop(old, departing)
        open_case, filled_cases, with_examples = None, [], []
        for retained in [frozenset(), *backfills]:
            base = {**rewired, **{k: departing[k] for k in sorted(retained)}}
            sample = edited_graph(base, new_fixtures, cyprus, illustrative)
            require(team_games(sample, brighton) == team_games(no_booking, brighton),
                    "Brighton baseline changed independently of the booking")
            expected_cyprus = 17 if retained else 12
            require(len(team_games(sample, cyprus)) == expected_cyprus and len(team_games(sample, brighton)) == 16,
                    "Unexpected no-booking counts")
            if retained:
                require(all(len(team_games(sample, cyprus, side=s)) == len(team_games(no_booking, cyprus, side=s))
                            for s in ("home", "away")), "Backfill did not restore the old home/away inventory")
            require(all(len(team_games(sample, t)) == cap for t in (stansbury, tooele)), "Reserves did not restore budgets")
            before = audit_graph(sample, teams, cutoff, cap)
            after = audit_graph(with_booking(sample, focal_key, focal, 8), teams, cutoff, cap)
            solution = solve_cases(base, teams, brighton, cyprus, new_fixtures, np.asarray(grid), endings)
            require(np.array_equal(solution["delta"][:, cap_win], solution["delta"][:, capped_four]),
                    "8–0 and 4–0 did not have identical scorer credit")
            if retained in (frozenset(), backfills[0], backfills[-1]):
                assert_parity(sample, teams, solution, example, parity_errors)
                for i in (cap_win, close_win, narrow_loss):
                    assert_parity(with_booking(sample, focal_key, focal, int(endings[i])),
                                  teams, solution, example, parity_errors, i)
            case = case_detail(sample, draft_region, focal_key, focal, solution, example, brighton, cyprus, endings)
            case["audit_without_booking"], case["audit_with_booking"] = before, after
            if retained:
                filled_cases.append((solution, np.arange(len(grid))))
                with_examples.append(case)
            else:
                open_case = (solution, case)

        def summarize(cases):
            return summarize_ranges(cases, ending_keys, cyprus, old_solve["delta"][0])

        open_solve, open_detail = open_case
        old_wins, old_losses, _ = map(int, records(keep_region)[cyprus].split("-"))
        open_by_region_record = {
            f"{old_wins + 1 + w}-{old_losses + len(new_fixtures) - w}-0":
                point_range(open_solve["delta"][draft_wins == w, cap_win])
            for w in range(len(new_fixtures) + 1)
        }
        controls[rule] = {
            "removed_for_capacity": pair_rows({k: full[k] for k in reserves}),
            "old_region": old_case,
            "draft_open_dates": {
                "illustrative_scores": open_detail,
                "all_decided_margins": summarize([(open_solve, np.arange(len(grid)))]),
                "capped_win_delta_by_cyprus_region_record": open_by_region_record,
            },
            "draft_filled_dates": {
                "first_balanced_choice": with_examples[0],
                "first_choice_backfilled_as_non_region": pair_rows({k: departing[k] for k in backfills[0]}),
                "illustrative_scores_all_balanced_choices": {
                    **summarize([(s, [example]) for s, _ in filled_cases]),
                    "cyprus_overall_records_without_booking": sorted({
                        v["without_booking"]["cyprus_record"] for v in with_examples
                    }),
                },
                "all_decided_margins_all_balanced_choices": summarize(filled_cases),
            },
        }
    return {
        "run": settings["version"],
        "scorer": {"source": "51254fd", "params": PARAMS, "scale": SCALE},
        "inputs_sha256": {str(p.relative_to(MAXPREP)): sha256(p.read_bytes()) for p in (
            INPUT, DATA / MATCH_FILE, DATA / TEAM_FILE, DATA / MANIFEST_FILE, SELECTION, MAXPREP / "deClaude/mp_rating.py"
        )},
        "selection_archive": {**original_audit, "cutoff_inclusive": cutoff,
                              "selection_records_matched": sum(map(len, published.values()))},
        "untrimmed_booked_2026_ratings_for_brighton_region_context": {
            n: points(actual_booked[actual["idx"][by_name[n]]]) for n in
            sorted({"Brighton", *settings["brighton"]["old_opponents"], *settings["brighton"]["draft_opponents"]})
        },
        "untrimmed_2026_reference": untrimmed,
        "fixture_ledger": {
            "focal_observed_booking": fixture_row(focal_key, focal, teams),
            "tooele_result_retained_and_reclassified": fixture_row(tooele_key, tooele_game, teams),
            "retained_old_region": pair_rows(keep_region),
            "departing_old_region": pair_rows(departing),
            "new_region_slots": [
                {"slot": label, "home": teams[h]["team"], "away": teams[a]["team"], "date": None,
                 "assumed_cyprus_margin": m} for (label, h, a), m in zip(new_fixtures, illustrative)
            ],
        },
        "grid": {"new_cyprus_margins": decided, "decided_score_cases": len(grid),
                 "balanced_backfill_choices": len(backfills), "probability_weights": None},
        "venue_slot_controls": controls,
        "checks": {"direct_scorer_parity_graphs": len(parity_errors),
                   "max_direct_scorer_error_rating_points": round(max(parity_errors), 12),
                   "parity_absolute_tolerance": PARITY_TOL},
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
