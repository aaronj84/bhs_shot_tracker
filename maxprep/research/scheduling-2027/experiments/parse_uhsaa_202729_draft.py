#!/usr/bin/env python3
"""Parse official UHSAA 2027-29 BOT 2nd Consideration alignment PDF into CSV.

Matches each school to its nearest region header above it (same column) and
its right-adjacent class badge on the same horizontal row, then joins against
all 112 schools in `data/uhsaa_2026_gsoccer_selection.csv`.
"""
from __future__ import annotations

import csv
import hashlib
import re
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PDF_PATH = ROOT / "data" / "uhsaa_202729_align_draft_2nd.pdf"
SEL_PATH = ROOT / "data" / "uhsaa_2026_gsoccer_selection.csv"
OUT_PATH = ROOT / "data" / "uhsaa_202729_draft_classes.csv"

# Known spelling differences between UHSAA alignment PDF and MaxPreps/selection CSV
PDF_TO_CANONICAL = {
    "Corner Cayon": "Corner Canyon",
    "American Leadership Academy": "American Leadership Academy",
    "American Prep - West Valley": "American Prep WV",
    "Draper APA": "Draper APA",
    "Freedom Prep": "Freedom Prep Academy",
    "Juan Diego": "Juan Diego Catholic",
    "Judge Memorial": "Judge Memorial Catholic",
    "Maeser Prep": "Maeser Prep Academy",
    "Merit Prep": "Merit Preparatory Academy",
    "St. Joseph": "St. Joseph",
    "UMA - Camp Williams": "Utah Military Academy - Camp Williams",
    "UMA - Hill Field": "Utah Military Academy - Hill Field",
}


def parse_pdf(pdf_path: Path) -> list[dict[str, str]]:
    data = pdf_path.read_bytes()
    streams = re.findall(rb"stream\r?\n(.*?)\r?\nendstream", data, re.S)
    items: list[tuple[float, float, str]] = []
    for s in streams:
        try:
            dec = zlib.decompress(s).decode("latin1", errors="replace")
        except Exception:
            continue
        if "6A" not in dec and "Region" not in dec:
            continue
        cur_x, cur_y = 0.0, 0.0
        for line in dec.splitlines():
            m = re.search(
                r"([\d\.\-]+)\s+([\d\.\-]+)\s+([\d\.\-]+)\s+([\d\.\-]+)\s+([\d\.\-]+)\s+([\d\.\-]+)\s+Tm",
                line,
            )
            if m:
                cur_x, cur_y = float(m.group(5)), float(m.group(6))
            m2 = re.search(r"([\d\.\-]+)\s+([\d\.\-]+)\s+Td", line)
            if m2:
                cur_x += float(m2.group(1))
                cur_y += float(m2.group(2))
            if "TJ" in line or "Tj" in line:
                parts = re.findall(r"\(([^)]*)\)", line)
                txt = "".join(parts).strip()
                if txt:
                    items.append((round(cur_x, 2), round(cur_y, 2), txt))

    regions = [it for it in items if re.fullmatch(r"Region \d+", it[2])]
    classes = [it for it in items if re.fullmatch(r"[1-6]A", it[2])]
    schools = [
        it
        for it in items
        if not re.fullmatch(r"Region \d+", it[2])
        and not re.fullmatch(r"[1-6]A", it[2])
        and it[1] < 675.0
    ]

    rows = []
    for sx, sy, sname in schools:
        # Find region header directly above this school in the same column
        above = [r for r in regions if r[1] > sy and abs(r[0] - sx) < 75]
        if not above:
            raise ValueError(f"No region header found for {sname} at ({sx}, {sy})")
        reg = min(above, key=lambda r: (r[1] - sy) + 0.25 * abs(r[0] - sx))

        # Find class badge on the same horizontal row, to the right of school
        same_row = [c for c in classes if abs(c[1] - sy) <= 3.0 and c[0] > sx and (c[0] - sx) < 150]
        if not same_row:
            # Some 1A/2A regions have uniform class or badge slightly further; inspect if any
            cls_str = ""
        else:
            cls = min(same_row, key=lambda c: c[0] - sx)
            cls_str = cls[2]

        canon = PDF_TO_CANONICAL.get(sname, sname)
        rows.append(
            {
                "pdf_school": sname,
                "canonical_school": canon,
                "draft_region": reg[2],
                "draft_class": cls_str,
                "x": f"{sx:.1f}",
                "y": f"{sy:.1f}",
            }
        )
    return rows


def main() -> None:
    pdf_rows = parse_pdf(PDF_PATH)
    by_norm = {}
    for r in pdf_rows:
        key = re.sub(r"[^a-z0-9]", "", r["canonical_school"].lower())
        by_norm[key] = r

    sel_rows = list(csv.DictReader(SEL_PATH.open()))
    out_rows = []
    missing = []
    for sr in sel_rows:
        t = re.sub(r"\s*\([^)]*\)\s*$", "", sr["school"]).strip()
        key = re.sub(r"[^a-z0-9]", "", t.lower())
        match = by_norm.get(key)
        if not match:
            missing.append((t, sr["classification"]))
            continue
        out_rows.append(
            {
                "school_id": sr["school_id"],
                "team": t,
                "class_2026": sr["classification"],
                "draft_class_2027": match["draft_class"],
                "draft_region_2027": match["draft_region"],
                "pdf_school": match["pdf_school"],
            }
        )

    print(f"Parsed {len(pdf_rows)} total schools from UHSAA PDF")
    print(f"Matched {len(out_rows)}/{len(sel_rows)} UHSAA girls soccer teams")
    if missing:
        print("MISSING:", missing)

    # Check empty draft_class among matched soccer teams
    empty_cls = [r for r in out_rows if not r["draft_class_2027"]]
    if empty_cls:
        print("EMPTY CLASS:", empty_cls)

    # Summarize 2027 draft 6A field
    draft_6a = [r for r in out_rows if r["draft_class_2027"] == "6A"]
    print(f"\nDraft 2027 6A girls soccer teams ({len(draft_6a)}):")
    for r in sorted(draft_6a, key=lambda x: (int(x["draft_region_2027"].split()[1]), x["team"])):
        moved = " (UP from 5A)" if r["class_2026"] != "6A" else ""
        print(f"  {r['draft_region_2027']:9s} {r['team']:20s}{moved}")

    movers = [r for r in out_rows if r["class_2026"] != r["draft_class_2027"]]
    print(f"\nTotal classification movers (2026 -> 2027 draft): {len(movers)}")
    for r in sorted(movers, key=lambda x: (x["draft_class_2027"], x["team"])):
        print(f"  {r['team']:24s} {r['class_2026']} -> {r['draft_class_2027']} ({r['draft_region_2027']})")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "school_id",
                "team",
                "class_2026",
                "draft_class_2027",
                "draft_region_2027",
                "pdf_school",
            ],
        )
        w.writeheader()
        w.writerows(out_rows)
    sha = hashlib.sha256(PDF_PATH.read_bytes()).hexdigest()[:12]
    print(f"\nWrote {OUT_PATH} (source PDF sha256 prefix: {sha})")


if __name__ == "__main__":
    main()
