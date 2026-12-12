#!/usr/bin/env python3
"""Locate each 2027 scheduling opponent's school and write data/school_locations.csv.

Source: Photon (komoot, no API key) for school-level points. Where Photon returns no school-type
record (or only a street/park/junior-high), a reviewed town-level fallback is used and marked
`approx`. Schools with no defensible location are marked `missing` and get no distance.

Output columns: team, lat, lon, status (anchor|ok|approx|missing), basis, matched_name, city
Distances are straight-line (great-circle) miles from Brighton High School. No drive times.
"""
from __future__ import annotations

import csv
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

RES = Path(__file__).resolve().parents[1]
E04_PATH = RES / "results" / "e04-2026-12-11-portfolios-and-2027-draft.json"
OUT = RES / "data" / "school_locations.csv"
PHOTON = "https://photon.komoot.io/api/"
UT_CENTER = (40.65, -111.9)
BRIGHTON_QUERY = "Brighton High School, Cottonwood Heights, Utah"
SCHOOL_OSM = {"school", "college", "university", "kindergarten"}

# Photon queries for schools whose default "<name> High School, Utah" is ambiguous.
QUERY_OVERRIDES = {
    "Utah Military Academy - Camp Williams": "Utah Military Academy Camp Williams, Utah",
    "Judge Memorial Catholic": "Judge Memorial Catholic High School, Salt Lake City, Utah",
    "Rowland Hall": "Rowland Hall School, Salt Lake City, Utah",
    "American Leadership Academy": "American Leadership Academy, Spanish Fork, Utah",
    "Cedar": "Cedar City High School, Utah",
    "East": "East High School, Salt Lake City, Utah",
    "West": "West High School, Salt Lake City, Utah",
    "Snow Canyon": "Snow Canyon High School, St. George, Utah",
    "Waterford": "Waterford School, Sandy, Utah",
    "Deseret Peak": "Deseret Peak High School, Tooele, Utah",
    "Murray": "Murray High School, Utah",
    "Kearns": "Kearns High School, Utah",
}

# Reviewed fallbacks. (lat, lon) = school-level if verified, else town/area center.
# None = no defensible location (distance left blank).
MANUAL = {
    "Brighton": None,  # resolved by BRIGHTON_QUERY, see main()
    "Layton": ((41.0602, -111.9710), "approx", "Layton city center (Photon returned a junior high)"),
    "Union": None,
    "Deer Creek": None,
    "Maeser Prep Academy": None,
    "St. Joseph": None,
    "Providence Hall": ((40.6687, -111.8243), "approx", "Holladay city center"),
    "Juan Diego Catholic": ((40.5247, -111.8638), "approx", "Draper city center"),
    "Utah Military Academy - Hill Field": ((41.1116, -112.0261), "approx", "Clearfield city center (Hill AFB area)"),
    "Taylorsville": ((40.6677, -111.9388), "approx", "Taylorsville city center (Photon returned a junior high)"),
    "Jordan": ((40.5649, -111.8390), "approx", "Sandy city center (Jordan HS is in Sandy)"),
    "Copper Hills": ((40.6097, -111.9391), "approx", "West Jordan city center"),
    "Hillcrest": ((40.6111, -111.8999), "approx", "Midvale city center"),
    "Granger": ((40.6916, -111.9388), "approx", "West Valley City center"),
    "Northridge": ((41.0602, -111.9710), "approx", "Layton city center"),
    "Ogden": ((41.2230, -111.9738), "approx", "Ogden city center (Photon returned a junior high)"),
    "Bountiful": ((40.8894, -111.8808), "approx", "Bountiful city center (Photon returned a junior high)"),
    "Viewmont": ((40.8894, -111.8808), "approx", "Bountiful city center (Viewmont HS is in Bountiful)"),
    "Cedar Valley": ((40.3141, -112.0080), "approx", "Eagle Mountain city center"),
    "Mountain Crest": ((41.6322, -111.8524), "approx", "Hyrum city center"),
    "Mountain Ridge": ((40.5144, -112.0331), "approx", "Herriman city center"),
    "Westlake": ((40.3494, -111.9046), "approx", "Saratoga Springs city center"),
    "Cyprus": ((40.7094, -112.0949), "approx", "Magna city center"),
    "Salt Lake Academy": ((40.7608, -111.8910), "approx", "Salt Lake City center"),
    "Summit Academy": ((40.6864, -111.8760), "approx", "Millcreek area"),
    "Draper APA": ((40.5247, -111.8638), "approx", "Draper city center"),
    "South Summit": ((40.6447, -111.2810), "approx", "Kamas city center"),
    "Uintah": ((40.4555, -109.5287), "approx", "Vernal city center (Uintah HS)"),
    "Millard": ((39.3582, -112.5747), "approx", "Delta (Millard HS and Delta HS share the town)"),
    "Richfield": ((38.7694, -112.0847), "approx", "Richfield city center"),
    "Tooele": ((40.5308, -112.2983), "approx", "Tooele city center"),
    "Grantsville": ((40.6001, -112.4635), "approx", "Grantsville city center"),
    "Deseret Peak": ((40.4595, -112.6263), "approx", "Tooele area"),
    "Springville": ((40.16524, -111.61147), "ok", "Photon school record (Springville High School)"),
    "Snow Canyon": ((37.13212, -113.63575), "ok", "Photon school record (Snow Canyon High School, St. George)"),
    "Murray": ((40.6669, -111.8879), "approx", "Murray city center (Photon has no school record)"),
    "Logan": ((41.7370, -111.8338), "approx", "Logan city center (Photon has no school record)"),
    "Green Canyon": ((41.7697, -111.8032), "approx", "North Logan area center"),
    "Utah Military Academy - Camp Williams": ((40.4296, -112.0155), "approx", "Camp Williams (Photon area record)"),
    "Farmington": ((40.9800, -111.8875), "approx", "Farmington city center"),
    "Roy": ((41.1715, -112.0274), "approx", "Roy city center"),
    "Hurricane": ((37.1750, -113.2899), "approx", "Hurricane city center"),
    "Herriman": ((40.5144, -112.0331), "approx", "Herriman city center"),
    "West Jordan": ((40.6097, -111.9391), "approx", "West Jordan city center"),
    "Stansbury": ((40.6377, -112.2960), "approx", "Stansbury Park"),
}


def _get(url: str) -> dict:
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "brighton-shot-tracker-research/1.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as exc:  # noqa: BLE001 - retry any transient failure
            last = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Photon request failed: {last}")


def photon(query: str, limit: int = 8) -> list[dict]:
    params = urllib.parse.urlencode({"q": query, "limit": limit, "lat": UT_CENTER[0], "lon": UT_CENTER[1]})
    data = _get(f"{PHOTON}?{params}")
    if not data.get("features"):  # Photon sometimes returns empty under load; one retry
        time.sleep(2.0)
        data = _get(f"{PHOTON}?{params}")
    out = []
    for f in data.get("features", []):
        p = f.get("properties", {})
        lon, lat = f["geometry"]["coordinates"]
        out.append({
            "name": p.get("name", ""),
            "city": p.get("city") or p.get("town") or p.get("village") or p.get("county") or "",
            "state": p.get("state", ""),
            "osm_value": p.get("osm_value", ""),
            "lat": lat,
            "lon": lon,
        })
    return out


def _tokens(s: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", s.lower()) if len(t) > 2 and t not in {"high", "school", "academy", "the"}}


def best_school(team: str, hits: list[dict]) -> tuple[dict | None, float]:
    """Only accept school-type records whose name overlaps the team name."""
    want = _tokens(team)
    best, best_score = None, 0.0
    for h in hits:
        if h["state"] != "Utah" or (h["osm_value"] not in SCHOOL_OSM and "high school" not in h["name"].lower()):
            continue
        if re.search(r"junior high|jr\.? high|middle", h["name"], re.I):
            continue
        score = len(want & _tokens(h["name"])) / max(1, len(want))
        if score > best_score:
            best, best_score = h, score
    return (best, best_score) if best_score >= 0.5 else (None, best_score)


def main() -> None:
    e04 = json.loads(E04_PATH.read_text(encoding="utf-8"))
    teams = [o["team"] for o in e04["opponents_with_2027_draft"]]
    rows = []

    bh = photon(BRIGHTON_QUERY, limit=5)
    anchor = next((h for h in bh if h["state"] == "Utah" and "brighton" in h["name"].lower()), bh[0])
    rows.append({"team": "Brighton", "lat": round(anchor["lat"], 5), "lon": round(anchor["lon"], 5),
                 "status": "anchor", "basis": "Photon school record", "matched_name": anchor["name"],
                 "city": anchor["city"]})
    time.sleep(0.4)

    for team in teams:
        if team in MANUAL and MANUAL[team] is None:
            rows.append({"team": team, "lat": "", "lon": "", "status": "missing",
                         "basis": "no reliable location found", "matched_name": "", "city": ""})
            continue
        if team in MANUAL and MANUAL[team] is not None:
            (lat, lon), status, basis = MANUAL[team]
            rows.append({"team": team, "lat": lat, "lon": lon, "status": status, "basis": basis,
                         "matched_name": "", "city": ""})
            continue
        query = QUERY_OVERRIDES.get(team, f"{team} High School, Utah")
        best, score = best_school(team, photon(query))
        if best is None:
            time.sleep(0.4)
            best, score = best_school(team, photon(f"{team} Utah school"))
        time.sleep(0.4)
        if best is not None:
            rows.append({"team": team, "lat": round(best["lat"], 5), "lon": round(best["lon"], 5), "status": "ok",
                         "basis": f"Photon school record (match {score:.2f})", "matched_name": best["name"],
                         "city": best["city"]})
        else:
            rows.append({"team": team, "lat": "", "lon": "", "status": "missing",
                         "basis": "no school record in Photon", "matched_name": "", "city": ""})

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["team", "lat", "lon", "status", "basis", "matched_name", "city"])
        w.writeheader()
        w.writerows(rows)
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in ("anchor", "ok", "approx", "missing")}
    print(f"Wrote {OUT} ({len(rows)} rows): {counts}")
    for r in rows:
        if r["status"] in ("approx", "missing"):
            print(f"  {r['status']:8s} {r['team']}")


if __name__ == "__main__":
    main()
