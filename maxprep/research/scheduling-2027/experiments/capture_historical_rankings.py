#!/usr/bin/env python3
"""Archive historical statewide final MaxPreps Utah girls soccer rankings (2023-2025)."""

import argparse
import csv
import json
import re
from pathlib import Path
from urllib.request import Request, urlopen

URL = "https://www.maxpreps.com/ut/soccer/girls/{season}/rankings/{page}/"
SEASONS = {
    "2023": "23-24",
    "2024": "24-25",
    "2025": "25-26",
}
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


def fetch_page(season, page):
    url = URL.format(season=season, page=page)
    request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request, timeout=15) as response:
        html = response.read().decode("utf-8")
    embedded = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not embedded:
        raise ValueError(f"{season} page {page}: no embedded __NEXT_DATA__")
    data = json.loads(embedded[1])["props"]["pageProps"]["rankingsListData"]
    return data["sportSeasonName"], data["totalCount"], data["lastUpdated"], data["rankings"]


def capture_season(year, season, out_path):
    if out_path.exists():
        raise FileExistsError(f"{out_path} already exists; refusing to overwrite")
    sport_name, total, updated, first_rows = fetch_page(season, 1)
    pages = (total + 24) // 25
    rows = []
    for page in range(1, pages + 1):
        if page == 1:
            p_updated, rankings = updated, first_rows
        else:
            _, _, p_updated, rankings = fetch_page(season, page)
        for row in rankings:
            fields = {dest: row.get(src) for dest, src in COLUMNS.items()}
            rows.append({"season": season, "source_page": page, "page_updated": p_updated, **fields})

    if [r["rank"] for r in rows] != list(range(1, total + 1)):
        raise ValueError(f"{year}: ranks incomplete or out of order (got {len(rows)} vs {total})")
    if len({r["school_id"] for r in rows if r["school_id"]}) != total:
        raise ValueError(f"{year}: duplicate or missing school_id")

    with out_path.open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, ["season", "source_page", "page_updated", *COLUMNS], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Archived {year} ({sport_name}): {len(rows)} teams -> {out_path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True, help="Directory for dated CSVs")
    args = parser.parse_args()
    for year, season in SEASONS.items():
        capture_season(year, season, args.out_dir / f"mp_statewide_{year}.csv")


if __name__ == "__main__":
    main()
