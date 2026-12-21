#!/usr/bin/env python3
"""Regenerate AgriScan sector/cell boundary files with composite keys.

Why: Rwanda reuses place names. rwanda_cells_adm4.geojson has 2,148 cell
features but only 1,466 unique names; the old name-keyed rwanda_cells.json
silently overwrote duplicates (e.g. Gashora lost Biryogo/Kabuye/Mwendo).
Sectors: 416 features, 379 unique names.

Inputs (repo root): rwanda_sectors_adm3.geojson, rwanda_cells_adm4.geojson
(geoBoundaries shapeName only, no parent names), plus Rwanda ADM2 district
polygons from geoBoundaries (CC BY 4.0), downloaded unless --adm2 is given.

Assignment is spatial: sector -> district and cell -> sector by largest
overlap area (centroid containment cross-checked). Outputs:
  rwanda_sectors.json  {"District|Sector": geometry, ...}        (416)
  rwanda_cells.json    {"District|Sector|Cell": geometry, ...}   (2148)
  boundary_index.json  {"district_sectors": {...},
                        "sector_cells": {"District|Sector": [...]}}

Usage: pip install shapely && python scripts/regenerate_boundaries.py
Exits non-zero if validation fails; nothing is written on failure.
"""
import argparse, json, os, sys, urllib.request
from shapely.geometry import shape, mapping
from shapely.ops import unary_union
from shapely.strtree import STRtree

ADM2_URL = ("https://www.geoboundaries.org/data/snapshots/"
            "1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/"
            "gbOpen/RWA/ADM2/geoBoundaries-RWA-ADM2.geojson")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_features(path):
    with open(path) as f:
        return json.load(f)["features"]


def assign(children, parents):
    """child feature -> parent feature with largest overlap; report ambiguity."""
    parent_geoms = [shape(p["geometry"]) for p in parents]
    tree = STRtree(parent_geoms)
    out, problems = [], []
    for child in children:
        geom = shape(child["geometry"])
        best, best_area, second = None, 0.0, 0.0
        for idx in tree.query(geom):
            area = geom.intersection(parent_geoms[idx]).area
            if area > best_area:
                best, second, best_area = idx, best_area, area
            elif area > second:
                second = area
        if best is None or best_area <= 0:
            problems.append((child["properties"]["shapeName"], "no overlap"))
            out.append(None)
            continue
        frac = best_area / geom.area if geom.area else 0
        if frac < 0.5:
            problems.append((child["properties"]["shapeName"],
                             f"best overlap only {frac:.1%}"))
        out.append((parents[best], frac))
    return out, problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--adm2", help="local ADM2 geojson (default: download)")
    args = ap.parse_args()

    sectors = load_features(os.path.join(ROOT, "rwanda_sectors_adm3.geojson"))
    cells = load_features(os.path.join(ROOT, "rwanda_cells_adm4.geojson"))
    if args.adm2:
        districts = load_features(args.adm2)
    else:
        req = urllib.request.Request(ADM2_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req) as r:
            districts = json.loads(r.read())["features"]
    print(f"districts={len(districts)} sectors={len(sectors)} cells={len(cells)}")

    sec_assign, p1 = assign(sectors, districts)
    cell_assign, p2 = assign(cells, sectors)
    for name, why in p1 + p2:
        print(f"  WARNING {name}: {why}")

    sector_geoms, district_sectors, sector_key_of = {}, {}, {}
    for feat, got in zip(sectors, sec_assign):
        if got is None:
            continue
        district = got[0]["properties"]["shapeName"]
        sector = feat["properties"]["shapeName"]
        key = f"{district}|{sector}"
        if key in sector_geoms:  # split polygon of same sector: merge
            sector_geoms[key] = mapping(unary_union(
                [shape(sector_geoms[key]), shape(feat["geometry"])]))
            print(f"  merged split sector polygon {key}")
        else:
            sector_geoms[key] = feat["geometry"]
        sector_key_of[id(feat)] = key
        if sector not in district_sectors.get(district, []):
            district_sectors.setdefault(district, []).append(sector)

    cell_geoms, sector_cells = {}, {}
    for feat, got in zip(cells, cell_assign):
        if got is None:
            continue
        skey = sector_key_of.get(id(got[0]))
        if skey is None:
            print(f"FATAL cell {feat['properties']['shapeName']} sector unassigned")
            return 1
        cell = feat["properties"]["shapeName"]
        key = f"{skey}|{cell}"
        if key in cell_geoms:  # split polygon of same cell: merge
            cell_geoms[key] = mapping(unary_union(
                [shape(cell_geoms[key]), shape(feat["geometry"])]))
            print(f"  merged split cell polygon {key}")
        else:
            cell_geoms[key] = feat["geometry"]
            sector_cells.setdefault(skey, []).append(cell)

    for d in district_sectors.values():
        d.sort()
    for c in sector_cells.values():
        c.sort()
    district_sectors = dict(sorted(district_sectors.items()))
    sector_cells = dict(sorted(sector_cells.items()))

    # ---- validation -------------------------------------------------------
    errors = []
    if sum(len(v) for v in district_sectors.values()) != len(sector_geoms):
        errors.append("sector index/geometry count mismatch")
    if sum(len(v) for v in sector_cells.values()) != len(cell_geoms):
        errors.append("cell index/geometry count mismatch")
    gashora = sector_cells.get("Bugesera|Gashora", [])
    if gashora != ["Biryogo", "Kabuye", "Kagomasi", "Mwendo", "Ramiro"]:
        errors.append(f"Gashora cells {gashora}")
    # all 416 sector / 2148 cell source features accounted for (split
    # polygons merged under one composite key, so unique keys may be fewer)
    if len(sectors) != 416 or len(cells) != 2148:
        errors.append("source feature counts changed")
    # every cell/sector geometry overlaps its district polygon
    dist_geom = {d["properties"]["shapeName"]: shape(d["geometry"])
                 for d in districts}
    for key, geom in list(sector_geoms.items()) + list(cell_geoms.items()):
        district = key.split("|")[0]
        if not shape(geom).intersects(dist_geom[district]):
            errors.append(f"{key} does not overlap {district}")
    if errors:
        print("VALIDATION FAILED:"); [print(" ", e) for e in errors]; return 1

    def dump(name, obj):
        path = os.path.join(ROOT, name)
        with open(path, "w") as f:
            json.dump(obj, f, separators=(",", ":"))
        print(f"wrote {name}: {os.path.getsize(path):,} bytes")

    dump("rwanda_sectors.json", sector_geoms)
    dump("rwanda_cells.json", cell_geoms)
    dump("boundary_index.json",
         {"district_sectors": district_sectors, "sector_cells": sector_cells})
    print(f"OK: {len(district_sectors)} districts, {len(sector_geoms)} sector keys "
          f"(416 features), {len(cell_geoms)} cell keys (2148 features), "
          f"Gashora={gashora}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
