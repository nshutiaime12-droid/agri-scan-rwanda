#!/usr/bin/env python3
"""Precompute AgriScan weekly watchlists into precomputed_watchlists.json.

Why: the Streamlit app computes watchlists on demand (Earth Engine cold
computation per cell). Like other Rwanda tools that precompute saved
fields nightly, this script computes watchlists ahead of time so the
officer screen opens instantly. The app uses an entry only if it is
<= 7 days old, labels its computed date/window/source, and otherwise
falls back to on-demand computation. Nothing here changes the stress
definition: NDVI z-score < -1 vs 2019-2024 seasonal baseline, SCL
cloud/shadow masking, ESA WorldCover 2021 cropland class 40, cell
scale 10 m (stressed and total at the same scale) -- identical to
app.py. Logic is duplicated rather than imported because importing
app.py runs Streamlit page config / secret loading side effects.

Usage:
  # one sector (pilot)
  python scripts/precompute_watchlists.py --district Bugesera --sector Gashora
  # one district, or everything (416 sectors, resumable)
  python scripts/precompute_watchlists.py --district Bugesera
  python scripts/precompute_watchlists.py --all

  # nightly priority districts only (95 of 416 sectors)

  python scripts/precompute_watchlists.py --priority-districts
  # also village-level entries for a selected cell/sector
  python scripts/precompute_watchlists.py --district Bugesera --sector Gashora --villages

Auth (never commit credentials): set EE_PROJECT and either
EE_SERVICE_ACCOUNT_JSON or EE_SERVICE_ACCOUNT_FILE / --service-account-file
(path to the JSON key file). For EE_SERVICE_ACCOUNT_JSON, raw
service-account JSON is preferred; a Streamlit secrets TOML document
containing a [gcp_service_account] table is also accepted, because that is
the format operators often copy from Streamlit. Without a service account
it falls back to Earth Engine's default credentials for EE_PROJECT.

Resumable: entries fresher than --max-age-days (default 7) are skipped
unless --force; the output file is rewritten after every sector, so a
timed-out run keeps its progress and the next run continues.
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import sys
import tomllib
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = ROOT / "precomputed_watchlists.json"

SEVERE_STRESS_ZSCORE = -1.0
MAX_CLOUD_PCT = 30
WET_MONTHS = {3, 4, 5, 10, 11, 12}
WORLDCOVER_CROPLAND = 40
HIGH_ALERT_PCT = 15.0
MODERATE_ALERT_PCT = 5.0
CELL_SCALE = 10  # app.py _summary_scale: cell/village 10 m

# Eastern maize/beans drought-risk districts agreed with Nshuti
# (21-23 Dec 2026) for nightly precomputation, so a new clear
# Sentinel-2 image is not missed until the weekly whole-country run.
# 95 of 416 sectors. Add districts here only on user/officer request;
# the whole country stays weekly.
PRIORITY_DISTRICTS = (
    "Bugesera", "Kayonza", "Kirehe", "Ngoma",
    "Gatsibo", "Nyagatare", "Rwamagana",
)

# Nightly runs must not skip entries just because the weekly run made
# them <7 days ago; entries older than this are recomputed.
PRIORITY_MAX_AGE_DAYS = 0.75

VILLAGE_SERVICE_URL = (
    "https://services5.arcgis.com/deNm5epdmeZgcm16/ArcGIS/rest/services/"
    "Village_Boundary_2022/FeatureServer/3/query"
)


def normalize_place_name(value: str | None) -> str:
    """Trim and collapse whitespace in a district/sector input."""
    return " ".join(str(value or "").strip().split())


def _place_key(value: str | None) -> str:
    return normalize_place_name(value).casefold()


def parse_target_inputs(district: str | None,
                        sector: str | None) -> tuple[str, str]:
    """Normalize district/sector inputs, splitting a combined district field.

    Operators sometimes paste ``Bugesera/Gashora``, ``Bugesera|Gashora`` or
    ``Bugesera, Gashora`` into the district box. When the sector box is
    blank, treat that as district + sector rather than failing the run.
    """
    district_name = normalize_place_name(district)
    sector_name = normalize_place_name(sector)
    if district_name and not sector_name:
        parts = re.split(r"\s*[/|,]\s*", district_name, maxsplit=1)
        if len(parts) == 2 and all(parts):
            district_name, sector_name = (normalize_place_name(parts[0]),
                                          normalize_place_name(parts[1]))
    return district_name, sector_name


def select_targets(sector_cells: dict[str, list[str]],
                   district: str | None = None,
                   sector: str | None = None,
                   all_targets: bool = False) -> list[tuple[str, str]]:
    """Select canonical (district, sector) targets from boundary_index.

    Matching is whitespace- and case-insensitive. A sector-only request is
    resolved when that sector name exists in exactly one district; if it
    exists in several districts, the error lists the candidates so the
    operator can rerun with a district. Error messages show the received
    district/sector values (not secrets) and close matches, without dumping
    all 416 sectors.
    """
    entries = []
    for key in sorted(sector_cells):
        entry_district, entry_sector = key.split("|", 1)
        entries.append((entry_district, entry_sector))
    if all_targets:
        return entries

    district_name, sector_name = parse_target_inputs(district, sector)
    district_key = _place_key(district_name)
    sector_key = _place_key(sector_name)

    if district_name and sector_name:
        matches = [(d, s) for d, s in entries
                   if _place_key(d) == district_key
                   and _place_key(s) == sector_key]
        if matches:
            return matches
    elif district_name:
        matches = [(d, s) for d, s in entries
                   if _place_key(d) == district_key]
        if matches:
            return matches
    elif sector_name:
        matches = [(d, s) for d, s in entries
                   if _place_key(s) == sector_key]
        if len(matches) == 1:
            return matches
        if len(matches) > 1:
            candidates = ", ".join(sorted({d for d, _ in matches}))
            raise SystemExit(
                "Ambiguous sector in boundary_index.json for "
                f"district={district!r}, sector={sector!r}: sector "
                f"{matches[0][1]!r} exists in multiple districts "
                f"({candidates}). Rerun with both district and sector.")

    districts = sorted({d for d, _ in entries})
    sectors = sorted({s for _, s in entries})
    hints = []
    canonical_district = next(
        (d for d in districts if _place_key(d) == district_key), None)
    if canonical_district and sector_name:
        available = sorted(s for d, s in entries if d == canonical_district)
        hints.append(
            f"Available sectors in {canonical_district}: "
            + ", ".join(available) + ".")
        close_sectors = difflib.get_close_matches(
            sector_name, available, n=5, cutoff=0.6)
        if close_sectors:
            hints.append("Close sector matches: "
                         + ", ".join(close_sectors) + ".")
    elif district_name:
        close_districts = difflib.get_close_matches(
            district_name, districts, n=5, cutoff=0.6)
        if close_districts:
            hints.append("Close district matches: "
                         + ", ".join(close_districts) + ".")
    if sector_name and not canonical_district:
        close_sectors = difflib.get_close_matches(
            sector_name, sectors, n=5, cutoff=0.6)
        if close_sectors:
            hints.append("Close sector matches: "
                         + ", ".join(close_sectors) + ".")
    hint_text = (" " + " ".join(hints)) if hints else ""
    raise SystemExit(
        "No matching district/sector in boundary_index.json for "
        f"district={district!r}, sector={sector!r}.{hint_text}")


def select_priority_targets(
        sector_cells: dict[str, list[str]]) -> list[tuple[str, str]]:
    """All sectors in PRIORITY_DISTRICTS, canonical names, sorted.

    Fails loudly if a priority district is missing from the boundary
    index -- a silently shorter nightly run would look like success.
    """
    wanted = {_place_key(d) for d in PRIORITY_DISTRICTS}
    targets = []
    found = set()
    for key in sorted(sector_cells):
        district, sector = key.split("|", 1)
        if _place_key(district) in wanted:
            targets.append((district, sector))
            found.add(_place_key(district))
    missing = [d for d in PRIORITY_DISTRICTS if _place_key(d) not in found]
    if missing:
        raise SystemExit(
            "Priority district(s) missing from boundary_index.json: "
            + ", ".join(missing))
    return targets


def resolve_target_inputs(district: str | None, sector: str | None,
                          environ: dict | None = None) -> tuple[str | None, str | None]:
    """Fall back to GitHub Actions INPUT_* env vars for blank CLI inputs.

    The already-installed workflow passes --all when the district box is
    blank, even if the sector box is filled, but it also exposes the raw
    inputs as INPUT_DISTRICT / INPUT_SECTOR. Reading those here makes a
    sector-only manual run work without requiring operators to edit the
    workflow file (which needs extra GitHub workflow permission).
    """
    env = os.environ if environ is None else environ
    effective_district = district if normalize_place_name(district) else env.get("INPUT_DISTRICT")
    effective_sector = sector if normalize_place_name(sector) else env.get("INPUT_SECTOR")
    return effective_district, effective_sector


def default_window(today: date | None = None) -> tuple[date, date]:
    """Same default window as app.py: most recent wet season Oct-May."""
    end = (today or date.today()) - timedelta(days=1)
    if end.month >= 10:
        return end.replace(month=10, day=1), end
    if end.month <= 5:
        return date(end.year - 1, 10, 1), end
    return date(end.year - 1, 10, 1), date(end.year, 5, 31)


def is_wet_season(start: date, end: date) -> bool:
    """Wet if majority of days in [start, end] fall in wet months (app.py)."""
    if end < start:
        start, end = end, start
    total = (end - start).days + 1
    wet = 0
    day = start
    while day <= end:
        if day.month in WET_MONTHS:
            wet += 1
        day += timedelta(days=1)
    return wet * 2 > total


def rank_watchlist(rows: list[dict]) -> list[dict]:
    """Identical ranking to app.py rank_watchlist."""
    ranked = []
    for r in rows:
        n = r.get("n_images") or 0
        factor = 1.0 if n >= 8 else 0.85 if n >= 3 else 0.65 if n > 0 else 0.0
        score = round((r.get("stress_pct") or 0.0) * factor, 1)
        if n == 0:
            reason = "No clear scenes in window — check clouds before visiting"
        elif (r.get("stress_pct") or 0) > HIGH_ALERT_PCT:
            reason = f"High stress ({r['stress_pct']}%), {n} scene(s)"
        elif (r.get("stress_pct") or 0) > MODERATE_ALERT_PCT:
            reason = f"Moderate stress ({r['stress_pct']}%), {n} scene(s)"
        else:
            reason = f"Low stress ({r.get('stress_pct', 0)}%), {n} scene(s)"
        if 0 < n < 3:
            reason += " — low confidence, verify on site"
        ranked.append({**r, "score": score, "reason": reason})
    return sorted(ranked, key=lambda r: r["score"], reverse=True)


def entry_is_fresh(entry: dict | None, max_age_days: float,
                   now: datetime | None = None) -> bool:
    if not entry or not entry.get("rows"):
        return False
    try:
        computed = datetime.fromisoformat(entry["computed_at"])
    except (KeyError, ValueError):
        return False
    if computed.tzinfo is None:
        computed = computed.replace(tzinfo=timezone.utc)
    now = now or datetime.now(timezone.utc)
    return (now - computed) <= timedelta(days=max_age_days)


# ── Earth Engine core (mirrors app.py; see module docstring) ────────────────
def normalize_ee_project(project: str | None) -> str | None:
    """Return a bare EE project id from common secret-paste formats.

    Accepts a normal id unchanged, a quoted id, or a Streamlit-style
    assignment such as EE_PROJECT = "my-project". Never logs the value.
    """
    if project is None:
        return None
    value = str(project).strip()
    match = re.match(r"^EE_PROJECT\s*=\s*(.+)$", value, flags=re.DOTALL)
    if match:
        value = match.group(1).strip()
    while len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        value = value[1:-1].strip()
    return value or None


def _normalize_service_account_key(key: dict) -> dict:
    normalized = dict(key)
    private_key = normalized.get("private_key")
    if isinstance(private_key, str):
        # TOML literal strings / copied Streamlit values may retain the
        # two-character sequence backslash-n instead of real newlines.
        normalized["private_key"] = (
            private_key.replace("\\r\\n", "\n").replace("\\n", "\n"))
    if not normalized.get("client_email"):
        raise SystemExit(
            "EE_SERVICE_ACCOUNT_JSON parsed, but it has no client_email. "
            "Use the full service-account JSON (preferred) or the Streamlit "
            "[gcp_service_account] TOML table. Secret content was not printed.")
    return normalized


def parse_service_account_secret(raw: str) -> dict:
    """Parse raw service-account JSON or Streamlit [gcp_service_account] TOML.

    Raw JSON is preferred. The TOML form is accepted because operators may
    copy the whole Streamlit secrets block into the GitHub secret. Error
    messages deliberately never include any secret content.
    """
    text = raw.strip()
    try:
        parsed = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        parsed = None
    if isinstance(parsed, dict):
        return _normalize_service_account_key(parsed)

    try:
        parsed_toml = tomllib.loads(text)
    except (tomllib.TOMLDecodeError, TypeError):
        parsed_toml = None
    if isinstance(parsed_toml, dict):
        table = parsed_toml.get("gcp_service_account")
        if isinstance(table, dict):
            return _normalize_service_account_key(table)

    raise SystemExit(
        "Could not parse EE_SERVICE_ACCOUNT_JSON. Paste either the raw "
        "service-account JSON (preferred, starting with {) or Streamlit "
        "secrets TOML containing a [gcp_service_account] table. "
        "Secret content was not printed.")


def init_ee(project: str | None, sa_file: str | None) -> None:
    import ee

    project = normalize_ee_project(project)
    sa_secret = os.environ.get("EE_SERVICE_ACCOUNT_JSON")
    if sa_secret:
        key = parse_service_account_secret(sa_secret)
        creds = ee.ServiceAccountCredentials(
            key["client_email"], key_data=json.dumps(key))
        ee.Initialize(
            creds,
            project=project or normalize_ee_project(key.get("project_id")))
    elif sa_file or os.environ.get("EE_SERVICE_ACCOUNT_FILE"):
        path = sa_file or os.environ["EE_SERVICE_ACCOUNT_FILE"]
        key = _normalize_service_account_key(json.loads(Path(path).read_text()))
        creds = ee.ServiceAccountCredentials(key["client_email"], key_file=path)
        ee.Initialize(
            creds,
            project=project or normalize_ee_project(key.get("project_id")))
    elif project:
        ee.Initialize(project=project)
    else:
        raise SystemExit(
            "Set EE_PROJECT and EE_SERVICE_ACCOUNT_JSON (or "
            "EE_SERVICE_ACCOUNT_FILE / --service-account-file). "
            "Never commit credentials.")


def _add_ndvi(img):
    import ee

    scl = img.select("SCL")
    clear = (scl.neq(3).And(scl.neq(8)).And(scl.neq(9))
             .And(scl.neq(10)).And(scl.neq(11)))
    img = img.updateMask(clear)
    ndvi = img.normalizedDifference(["B8", "B4"]).rename("NDVI")
    ndmi = img.normalizedDifference(["B8", "B11"]).rename("NDMI")
    return img.addBands([ndvi, ndmi])


def cell_stats(ee, roi, start: date, end: date) -> dict:
    """stress_km2 / total_km2 / n_images for one ROI (app.py definitions)."""
    crop_mask = (ee.Image("ESA/WorldCover/v200/2021").select("Map")
                 .clip(roi).eq(WORLDCOVER_CROPLAND))
    s2 = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
          .filterBounds(roi)
          .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", MAX_CLOUD_PCT))
          .map(_add_ndvi))
    if is_wet_season(start, end):
        baseline_filter = ee.Filter.Or(
            ee.Filter.calendarRange(3, 5, "month"),
            ee.Filter.calendarRange(10, 12, "month"))
    else:
        baseline_filter = ee.Filter.Or(
            ee.Filter.calendarRange(1, 2, "month"),
            ee.Filter.calendarRange(6, 9, "month"))
    baseline_ic = (s2.select(["NDVI", "NDMI"])
                   .filterDate("2019-01-01", "2025-01-01")
                   .filter(baseline_filter))
    current_ic = s2.filterDate(str(start), str(end + timedelta(days=1)))
    n_images = current_ic.size().getInfo()
    total_dict = (ee.Image.pixelArea().divide(1e6).updateMask(crop_mask)
                  .reduceRegion(reducer=ee.Reducer.sum(), geometry=roi,
                                scale=CELL_SCALE, maxPixels=1e9, tileScale=4))
    if n_images == 0:
        total = ee.Number(total_dict.get("area", ee.Number(0))).getInfo()
        return {"stress_km2": 0.0, "total_km2": round(float(total or 0), 1),
                "n_images": 0}
    masked_baseline = baseline_ic.map(lambda i: i.updateMask(crop_mask))
    mean_img = masked_baseline.mean()
    std_img = masked_baseline.reduce(ee.Reducer.stdDev()).rename(["NDVI", "NDMI"])
    masked_current = current_ic.map(lambda i: i.updateMask(crop_mask))
    current_ndvi = masked_current.select("NDVI").median()
    z_score = (current_ndvi.subtract(mean_img.select("NDVI"))
               .divide(std_img.select("NDVI").max(0.01))
               .rename("z_score").clip(roi))
    stress_dict = (ee.Image.pixelArea().divide(1e6)
                   .updateMask(z_score.lt(SEVERE_STRESS_ZSCORE))
                   .reduceRegion(reducer=ee.Reducer.sum(), geometry=roi,
                                 scale=CELL_SCALE, maxPixels=1e9, tileScale=4))
    batched = ee.Dictionary({
        "stress": stress_dict.get("area"),
        "total": total_dict.get("area"),
    }).getInfo() or {}
    return {"stress_km2": round(float(batched.get("stress") or 0.0), 1),
            "total_km2": round(float(batched.get("total") or 0.0), 1),
            "n_images": int(n_images)}


def build_roi(ee, district_geom, geojson: dict, label: str):
    candidate = ee.Geometry(geojson)
    roi = district_geom.intersection(candidate, maxError=10)
    areas = ee.Dictionary({"area": roi.area(maxError=100),
                           "cand": candidate.area(maxError=100)}).getInfo() or {}
    area, cand = areas.get("area"), areas.get("cand")
    if not area or area <= 0 or (cand and area < 0.01 * cand):
        raise ValueError(f"Boundary for {label} does not overlap district")
    return roi


def fetch_villages(district: str, sector: str, cell: str) -> list[dict]:
    """NISR villages for one cell (same query as app.py fetch_cell_villages)."""
    esc = lambda v: v.replace("'", "''")
    where = (f"UPPER(district)=UPPER('{esc(district)}') AND "
             f"UPPER(sector)=UPPER('{esc(sector)}') AND "
             f"UPPER(cell)=UPPER('{esc(cell)}')")
    params = {"where": where,
              "outFields": "district,sector,cell,village,village_id",
              "returnGeometry": "true", "outSR": "4326", "f": "geojson"}
    url = VILLAGE_SERVICE_URL + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "AgriScan-precompute"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    villages = []
    for feature in data.get("features", []):
        props = feature.get("properties") or {}
        if feature.get("geometry") and props.get("village"):
            villages.append({"name": props["village"],
                             "village_id": str(props.get("village_id", "")),
                             "geometry": feature["geometry"]})
    return sorted(villages, key=lambda v: v["name"])


def load_output(path: Path) -> dict:
    if path.exists():
        try:
            data = json.loads(path.read_text())
            if isinstance(data, dict) and isinstance(data.get("entries"), dict):
                return data
        except Exception as exc:
            print(f"WARNING: existing {path} unreadable ({exc}); starting fresh",
                  file=sys.stderr)
    return {"schema_version": 1, "entries": {}}


def save_output(path: Path, data: dict, start: date, end: date) -> None:
    data.update({
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "window": {"start": str(start), "end": str(end)},
        "source": ("scripts/precompute_watchlists.py — Sentinel-2 NDVI "
                   "z-score < -1 vs 2019-2024 seasonal baseline, SCL "
                   "masking, WorldCover 2021 cropland, 10 m cell scale"),
    })
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    tmp.replace(path)  # atomic: a killed run never leaves a torn file


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--all", action="store_true",
                    help="all 416 sectors (resumable; long-running)")
    ap.add_argument("--priority-districts", action="store_true",
                    help="nightly set: all sectors in the seven eastern "
                         "priority districts (95 of 416 sectors)")
    ap.add_argument("--district", help="only this district")
    ap.add_argument("--sector",
                    help="only this sector (district optional if the "
                         "sector name is unique)")
    ap.add_argument("--villages", action="store_true",
                    help="also precompute village entries for selected cells")
    ap.add_argument("--start", help="window start YYYY-MM-DD (default: app default)")
    ap.add_argument("--end", help="window end YYYY-MM-DD (default: app default)")
    ap.add_argument("--output", default=str(DEFAULT_OUTPUT))
    ap.add_argument("--max-age-days", type=float, default=None,
                    help="skip entries fresher than this (default 7; "
                         "0.75 with --priority-districts so nightly "
                         "runs actually refresh)")
    ap.add_argument("--force", action="store_true", help="recompute even if fresh")
    ap.add_argument("--limit", type=int, help="stop after N sectors computed")
    ap.add_argument("--project", default=os.environ.get("EE_PROJECT"))
    ap.add_argument("--service-account-file",
                    help="path to EE service-account JSON key (never commit it)")
    args = ap.parse_args()

    district_input, sector_input = resolve_target_inputs(
        args.district, args.sector)
    if args.max_age_days is None:
        args.max_age_days = (PRIORITY_MAX_AGE_DAYS
                             if args.priority_districts else 7)
    if not (args.all or args.priority_districts
            or normalize_place_name(district_input)
            or normalize_place_name(sector_input)):
        ap.error("choose --all, --priority-districts, --district NAME, "
                 "--sector NAME, or --district NAME --sector NAME")

    start, end = default_window()
    if args.start:
        start = date.fromisoformat(args.start)
    if args.end:
        end = date.fromisoformat(args.end)
    print(f"Window {start} to {end}", flush=True)

    index = json.loads((ROOT / "boundary_index.json").read_text())
    cell_geoms = json.loads((ROOT / "rwanda_cells.json").read_text())
    sector_cells: dict[str, list[str]] = index["sector_cells"]

    if args.priority_districts and not (
            normalize_place_name(district_input)
            or normalize_place_name(sector_input)):
        targets = select_priority_targets(sector_cells)
    else:
        targets = select_targets(
            sector_cells,
            district=district_input,
            sector=sector_input,
            all_targets=bool(args.all
                             and not normalize_place_name(district_input)
                             and not normalize_place_name(sector_input)))
    print(f"{len(targets)} sector(s) targeted", flush=True)

    output = Path(args.output)
    data = load_output(output)
    entries: dict = data["entries"]

    import ee
    init_ee(args.project, args.service_account_file)
    gaul = ee.FeatureCollection("FAO/GAUL/2015/level2")

    def district_geom(district: str):
        return gaul.filter(ee.Filter.And(
            ee.Filter.eq("ADM0_NAME", "Rwanda"),
            ee.Filter.eq("ADM2_NAME", district))).geometry()

    computed = skipped = failed = 0
    for i, (district, sector) in enumerate(targets, 1):
        key = f"{district}|{sector}"
        if not args.force and entry_is_fresh(entries.get(key), args.max_age_days):
            skipped += 1
            print(f"[{i}/{len(targets)}] {key}: fresh, skipped", flush=True)
            continue
        if args.limit and computed >= args.limit:
            print(f"Limit {args.limit} reached; stopping (resumable).", flush=True)
            break
        t0 = time.time()
        try:
            dgeom = district_geom(district)
            rows = []
            for cell in sector_cells[key]:
                geom = cell_geoms.get(f"{district}|{sector}|{cell}")
                if geom is None:
                    print(f"  WARNING: no geometry for {key}|{cell}", flush=True)
                    continue
                roi = build_roi(ee, dgeom, geom, f"cell {cell}")
                stats = cell_stats(ee, roi, start, end)
                pct = (round(stats["stress_km2"] / stats["total_km2"] * 100, 1)
                       if stats["total_km2"] > 0 else 0.0)
                rows.append({"name": cell, "stress_pct": pct, **stats})
                if args.villages:
                    _precompute_villages(ee, dgeom, district, sector, cell,
                                         start, end, entries, args)
            entries[key] = {
                "level": "cells", "district": district, "sector": sector,
                "computed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "window_start": str(start), "window_end": str(end),
                "rows": rank_watchlist(rows),
            }
            computed += 1
            save_output(output, data, start, end)  # incremental/resumable
            print(f"[{i}/{len(targets)}] {key}: {len(rows)} cells in "
                  f"{time.time() - t0:.0f}s", flush=True)
        except Exception as exc:  # keep going; next run retries this sector
            failed += 1
            print(f"[{i}/{len(targets)}] {key}: FAILED {exc}", flush=True)

    save_output(output, data, start, end)
    print(f"Done: {computed} computed, {skipped} fresh-skipped, "
          f"{failed} failed -> {output}", flush=True)
    return 1 if failed and not computed else 0


def _precompute_villages(ee, dgeom, district, sector, cell, start, end,
                         entries, args) -> None:
    key = f"{district}|{sector}|{cell}"
    if not args.force and entry_is_fresh(entries.get(key), args.max_age_days):
        return
    try:
        villages = fetch_villages(district, sector, cell)
    except Exception as exc:
        print(f"  villages {key}: NISR query failed ({exc})", flush=True)
        return
    rows = []
    for v in villages:
        try:
            roi = build_roi(ee, dgeom, v["geometry"], f"village {v['name']}")
            stats = cell_stats(ee, roi, start, end)
        except Exception as exc:
            print(f"  village {v['name']}: FAILED {exc}", flush=True)
            continue
        pct = (round(stats["stress_km2"] / stats["total_km2"] * 100, 1)
               if stats["total_km2"] > 0 else 0.0)
        rows.append({"name": v["name"], "village_id": v.get("village_id", ""), "stress_pct": pct, **stats})
    if rows:
        entries[key] = {
            "level": "villages", "district": district, "sector": sector,
            "cell": cell,
            "computed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "window_start": str(start), "window_end": str(end),
            "rows": rank_watchlist(rows),
        }
        print(f"  villages {key}: {len(rows)}", flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
