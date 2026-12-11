#!/usr/bin/env python3
"""Archive the exact statewide post-playoff MaxPreps release supplied by Aaron."""

import argparse
import csv
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen

URL = "https://www.maxpreps.com/ut/soccer/girls/26-27/rankings/{page}/"
HIGHLIGHTED_PAGE = (
    "https://www.maxpreps.com/ut/soccer/girls/rankings/1/"
    "?schoolid=04519f82-93fb-400e-9fb8-cec111bfc8cd"
)
EXPECTED = ("Girls Varsity Soccer Fall 26-27", "2026-11-27T01:34:50", 113)
COLUMNS = {
    "rank": "rank",
    "school_id": "schoolId",
    "team": "schoolName",
    "record": "overall",
    "rating": "rating",
    "strength": "strength",
    "movement": "movement",
    "team_link": "teamLink",
    "row_updated": "lastUpdated",
}


def fetch_page(page):
    # schoolid opens the page containing that school, regardless of page number.
    url = HIGHLIGHTED_PAGE if page == 1 else URL.format(page=page)
    request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request, timeout=15) as response:
        html = response.read().decode("utf-8")
    embedded = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not embedded:
        raise ValueError(f"No embedded rankings on page {page}")
    data = json.loads(embedded[1])["props"]["pageProps"]["rankingsListData"]
    version = (data["sportSeasonName"], data["lastUpdated"], data["totalCount"])
    # In a single publish run, each page's timestamp is its latest row timestamp.
    age = (datetime.fromisoformat(version[1]) - datetime.fromisoformat(EXPECTED[1])).total_seconds()
    if (version[0], version[2]) != (EXPECTED[0], EXPECTED[2]) or not 0 <= age <= (0 if page == 1 else 15):
        raise ValueError(f"Page {page} returned {version!r}, not the Nov 27 release")
    return version[1], data["rankings"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New CSV path")
    out = parser.parse_args().out
    if out.exists():
        parser.error(f"{out} already exists; choose a fresh path")

    n = EXPECTED[2]
    rows = []
    for page in range(1, (n + 24) // 25 + 1):
        updated, rankings = fetch_page(page)
        for row in rankings:
            fields = {dest: row.get(src) for dest, src in COLUMNS.items()}
            rows.append({"source_page": page, "page_updated": updated, **fields})

    if [r["rank"] for r in rows] != list(range(1, n + 1)):
        raise ValueError("Ranks are incomplete, duplicated, or out of order")
    if len({r["school_id"] for r in rows if r["school_id"]}) != n:
        raise ValueError("School IDs are missing or duplicated")
    if any(not r["team"] or not r["record"] or r["rating"] is None for r in rows):
        raise ValueError("Published team, record, or rating missing")

    with out.open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, ["source_page", "page_updated", *COLUMNS], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Archived {len(rows)} rankings from {EXPECTED[1]} to {out}")


if __name__ == "__main__":
    main()
