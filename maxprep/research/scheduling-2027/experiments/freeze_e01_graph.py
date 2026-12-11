#!/usr/bin/env python3
"""Reconcile the 2026 public-score archive into a local match/identity graph."""

import argparse
import csv
import hashlib
import io
import json
import re
from base64 import urlsafe_b64encode
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

DATA = Path(__file__).resolve().parents[1] / "data"
NOV27 = DATA / "mp_statewide_2026-11-27.csv"
OCT01 = DATA / "mp_5a_2026-10-01_recovered.csv"
BRACKET = DATA / "mp_2026_uhsaa_playoffs.csv"
ADJUDICATIONS = DATA / "e01_game_adjudications.csv"
MATCH_FILE = "e01_2026_matches.csv"
TEAM_FILE = "e01_2026_teams.csv"
MANIFEST_FILE = "e01_2026_graph_manifest.json"
INTERSTATE = {"Bishop Manogue": "NV", "Galena": "NV", "Meridian": "ID", "Spanish Springs": "NV"}


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def school_team_id(school_id):
    """Same MaxPreps GUID conversion as mp_collect.team_id_from_school_id."""
    return urlsafe_b64encode(UUID(school_id).bytes_le).decode("ascii").rstrip("=")


def read_archive(path):
    payload = json.loads(path.read_text(encoding="utf-8"))
    if "result" in payload:
        # The tool can wrap the SQL JSON in an untrusted-data marker.
        match = re.search(r"<(untrusted-data-[a-f0-9-]+)>\n(.*?)\n</\1>", payload["result"], re.S)
        if not match:
            raise ValueError("No rowset in the DEV query output")
        payload = json.loads(match[2])
    if isinstance(payload, list):
        payload, = payload
    return payload.get("archive", payload)


def match_key(day, a, b):
    if a == b:
        raise ValueError(f"{day}: self-match for {a}")
    return (day, *sorted((a, b)))


def record_winner(match):
    if match["is_forfeit"]:
        return match["record_winner_team_id"]
    home, away = match["home_score"], match["away_score"]
    if home == away:
        return match["pk_winner_team_id"]
    return match["home_team_id"] if home > away else match["away_team_id"]


def build(archive):
    raw_teams = [dict(zip(archive["team_columns"], row)) for row in archive["teams"]]
    raw_games = [dict(zip(archive["game_columns"], row)) for row in archive["games"]]
    published = {school_team_id(r["school_id"]): r for r in read_csv(NOV27)}
    by_id, aliases = {}, {}

    def alias(name, team_id):
        if name in aliases and aliases[name] != team_id:
            raise ValueError(f"Ambiguous team alias: {name}")
        aliases[name] = team_id

    for raw in raw_teams:
        team_id = raw["team_id"]
        row = published.get(team_id)
        raw_name = raw["team"]
        state = urlsplit(row["team_link"]).path.split("/")[1].upper() if row else INTERSTATE[raw_name]
        name = row["team"] if row else raw_name
        classification = (raw["export_class"] or "") if row else ""
        by_id[team_id] = {
            "team_id": team_id, "team": name, "archive_name": raw_name,
            "school_id": row["school_id"] if row else "",
            "state": state, "classification_2026": classification,
            "classification_source": "archive-unverified" if classification else "",
            "team_link": row["team_link"] if row else "",
        }
        alias(name, team_id)
        alias(raw_name, team_id)
    if len(by_id) != len(raw_teams) or not published.keys() <= by_id.keys():
        raise ValueError("Duplicate archive identities or a missing published school UUID")

    corrections = {row["game_id"]: row for row in read_csv(ADJUDICATIONS)}
    seen_corrections = set()
    matches = {}
    for raw in raw_games:
        game_id = raw["game_id"]
        fix = corrections.get(game_id)
        if fix:
            seen_corrections.add(game_id)
            if raw["date"] != fix["date"]:
                raise ValueError(f"Adjudication for the wrong fixture: {game_id}")
            if fix["action"] == "exclude":
                continue
            if fix["action"] not in ("record_forfeit", "complete_score"):
                raise ValueError(f"Unknown adjudication: {fix}")
            raw["home_score"], raw["away_score"] = int(fix["home_score"]), int(fix["away_score"])
            raw["is_forfeit"] = fix["action"] == "record_forfeit"
        if raw["is_deleted"]:
            raise ValueError(f"Missing deletion adjudication: {game_id}")
        h, a = raw["home_team_id"], raw["away_team_id"]
        if not {h, a} <= by_id.keys():
            raise ValueError(f"Unknown team in {game_id}")
        if any(not isinstance(raw[k], int) or raw[k] < 0 for k in ("home_score", "away_score")):
            raise ValueError(f"Unresolved or invalid score in {game_id}")
        if raw["is_forfeit"]:
            if not fix or fix["forfeit_winner"] not in ("home", "away"):
                raise ValueError(f"Missing record winner for forfeit: {game_id}")
            raw["record_winner_team_id"] = raw[f'{fix["forfeit_winner"]}_team_id']
        pk = raw["pk_winner_team_id"]
        if pk and (pk not in (h, a) or raw["is_forfeit"] or raw["home_score"] != raw["away_score"]):
            raise ValueError(f"Invalid shootout in {game_id}")
        key = match_key(raw["date"], h, a)
        if key in matches:
            raise ValueError(f"Unresolved same-day pair: {key}")
        matches[key] = {
            "game_id": game_id, "date": raw["date"], "home_team_id": h, "away_team_id": a,
            "home_score": raw["home_score"], "away_score": raw["away_score"],
            "pk_winner_team_id": pk, "record_winner_team_id": record_winner(raw),
            "is_forfeit": int(raw["is_forfeit"]), "stage": "regular-season", "playoff_class": "",
            "venue_basis": "designated-host-unverified",
            "source_url": raw["source_url"], "adjudication": fix["action"] if fix else "",
        }
    if seen_corrections != corrections.keys():
        raise ValueError("Some adjudications did not match the archive")
    retained = {r["game_id"]: key for key, r in matches.items()}
    raw_keys = {
        r["game_id"]: match_key(r["date"], r["home_team_id"], r["away_team_id"]) for r in raw_games
    }
    for removed, row in corrections.items():
        if row["replacement_id"] and retained[row["replacement_id"]] != raw_keys[removed]:
            raise ValueError(f"Duplicate replacement does not match the contest: {removed}")

    for row in read_csv(OCT01):
        team = by_id[aliases[row["team"]]]
        team.update(classification_2026="5A", classification_source="MaxPreps-Oct-1-5A")

    for row in read_csv(BRACKET):
        a = aliases[row["team_a"]]
        b = aliases[row["team_b"]]
        m = matches[match_key(row["date"], a, b)]
        goals = {a: int(row["score_a"]), b: int(row["score_b"])}
        pk = aliases[row["pk_winner"]] if row["pk_winner"] else None
        if (
            m["playoff_class"] or m["is_forfeit"] or pk != m["pk_winner_team_id"]
            or any(goals[m[f"{side}_team_id"]] != m[f"{side}_score"] for side in ("home", "away"))
        ):
            raise ValueError(f"Bracket and score archive disagree: {row} vs. {m}")
        m.update(
            stage=row["round"], playoff_class=row["classification"],
            venue_basis="neutral-Zions-Bank-Stadium" if row["round"] in ("semifinal", "final") else "bracket-home-site",
        )
        for team_id in (a, b):
            team = by_id[team_id]
            if team["classification_source"] in ("MaxPreps-Oct-1-5A", "UHSAA-bracket"):
                if team["classification_2026"] != row["classification"]:
                    raise ValueError(f"Conflicting season classes: {team} vs. {row}")
            team.update(classification_2026=row["classification"], classification_source="UHSAA-bracket")

    ordered_matches = [matches[key] for key in sorted(matches)]
    ordered_teams = [by_id[key] for key in sorted(by_id)]
    manifest = {
        "version": "E01-2026-12-10-reconciled-v1",
        "archive_source": archive["source"],
        "archive_project": archive["project"],
        "source_sha256": sha256(json.dumps(archive, sort_keys=True).encode("utf-8")),
        "local_inputs_sha256": {
            p.name: sha256(p.read_bytes()) for p in (NOV27, OCT01, BRACKET, ADJUDICATIONS)
        },
        "source_rows": len(raw_games),
        "source_teams": len(raw_teams),
        "scored_contests": len(ordered_matches),
        "record_only_forfeits": sum(m["is_forfeit"] for m in ordered_matches),
        "rated_contests": sum(not m["is_forfeit"] for m in ordered_matches),
        "shootouts": sum(bool(m["pk_winner_team_id"]) for m in ordered_matches),
        "stage_counts": dict(Counter(m["stage"] for m in ordered_matches)),
        "playoffs_by_class": dict(Counter(m["playoff_class"] for m in ordered_matches if m["playoff_class"])),
        "classification_sources": dict(Counter(t["classification_source"] for t in ordered_teams)),
        "first_match_date": ordered_matches[0]["date"],
        "last_match_date": ordered_matches[-1]["date"],
    }
    return ordered_matches, ordered_teams, manifest


def csv_text(rows):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path, help="Local result of e01_dev_archive.sql")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out-dir", type=Path)
    mode.add_argument("--check-dir", type=Path)
    args = parser.parse_args()
    matches, teams, manifest = build(read_archive(args.archive))
    docs = {MATCH_FILE: csv_text(matches), TEAM_FILE: csv_text(teams)}
    manifest["outputs_sha256"] = {name: sha256(text.encode("utf-8")) for name, text in docs.items()}
    docs[MANIFEST_FILE] = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    if args.check_dir:
        for name, text in docs.items():
            if (args.check_dir / name).read_bytes() != text.encode("utf-8"):
                raise SystemExit(f"Generated data differs from {args.check_dir / name}")
        print(f"Verified {len(matches)} curated results and {len(teams)} identities")
    else:
        paths = {args.out_dir / name: text for name, text in docs.items()}
        if any(path.exists() for path in paths):
            raise SystemExit("Some output files already exist; use --check-dir or a fresh directory")
        for path, text in paths.items():
            with path.open("x", encoding="utf-8", newline="") as handle:
                handle.write(text)
        print(f"Archived {len(matches)} curated results and {len(teams)} identities in {args.out_dir}")


if __name__ == "__main__":
    main()
