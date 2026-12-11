#!/usr/bin/env python3
"""Freeze the five published UHSAA girls soccer selection tables for fall 2026."""

import argparse
import csv
import io
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from urllib.request import urlopen
from uuid import UUID

ARCHIVE = "https://uhsaa.org/rpi/girlssoccer/2026/"
CLASS_COUNTS = {"2A": 19, "3A": 15, "4A": 31, "5A": 29, "6A": 18}
FIELDS = ("classification", "rank", "school_id", "school", "rating", "record", "source_url")


class FinalTable(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.row = None
        self.cell = None
        self.school_link = ""
        self.rows = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "table" and "sports-table" in attrs.get("class", "").split():
            self.active = True
        elif self.active and tag == "tr":
            self.row, self.school_link = [], ""
        elif self.row is not None and tag in ("td", "th"):
            self.cell = []
        elif self.cell is not None and len(self.row) == 1 and tag == "a":
            self.school_link = attrs.get("href", "")

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.rows.append((self.row, self.school_link))
            self.row = None
        elif tag == "table":
            self.active = False


def parse(html, classification, source_url):
    table = FinalTable()
    table.feed(html)
    if not table.rows or table.rows[0][0] != ["Rank", "School", "Rating", "Record"]:
        raise ValueError(f"{classification}: unexpected UHSAA table headers")
    rows = []
    for (rank, school, rating, record), link in table.rows[1:]:
        school_id, = parse_qs(urlsplit(link).query).get("schoolid", [])
        if not school or not re.fullmatch(r"-?\d+(?:\.\d+)?", rating) or not re.fullmatch(r"\d+-\d+-\d+", record):
            raise ValueError(f"{classification}: invalid published row for {school}")
        rows.append(dict(zip(FIELDS, (classification, int(rank), str(UUID(school_id)), school,
                                      rating, record, source_url))))
    if [r["rank"] for r in rows] != list(range(1, CLASS_COUNTS[classification] + 1)):
        raise ValueError(f"{classification}: incomplete or unordered final table")
    return rows


def capture():
    rows = []
    for classification in CLASS_COUNTS:
        url = f"{ARCHIVE}{classification}final.php"
        with urlopen(url, timeout=15) as response:
            rows.extend(parse(response.read().decode("utf-8"), classification, url))
    if len({r["school_id"] for r in rows}) != len(rows):
        raise ValueError("A school appears multiple times in the final selection tables")
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path, help="Archive to a new CSV")
    mode.add_argument("--check", type=Path, help="Compare the live archive to the frozen CSV")
    args = parser.parse_args()
    if args.out and args.out.exists():
        parser.error(f"{args.out} already exists; choose a fresh path")
    text = capture()
    if args.check:
        if text != args.check.read_text(encoding="utf-8"):
            raise SystemExit(f"UHSAA's tables differ from {args.check}")
        print(f"Verified {args.check} against UHSAA")
    else:
        with args.out.open("x", encoding="utf-8", newline="") as handle:
            handle.write(text)
        print(f"Archived {sum(CLASS_COUNTS.values())} selection ratings to {args.out}")


if __name__ == "__main__":
    main()
