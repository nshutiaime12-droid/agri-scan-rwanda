#!/usr/bin/env python3
"""Build ftw_fields_cache.geojson from FTW Global Data 1st Edition (CC BY 4.0).

Verified STAC entry (2026-12-21):
  Rwanda partition, 4,145,473 predicted field polygons, 2024-2025
  https://data.source.coop/ftw/global-data/predictions/vectors/alpha/results-by-admin-conf/admin:country_code=RW/Rwanda.parquet

The full Rwanda partition is too large to scan on every Streamlit rerun,
so run this ONCE (locally / in a notebook), then commit or upload the
resulting ftw_fields_cache.geojson next to app.py. Optionally restrict to
a bounding box to keep the cache small:

  pip install duckdb shapely
  python scripts/prepare_ftw_cache.py --bbox 30.0 -2.3 30.3 -2.0
  # bbox = min_lon min_lat max_lon max_lat; omit for all Rwanda (large!)

Attribution required (CC BY 4.0): Fields of the World Global Data
(1st Edition), Taylor Geospatial Institute and Microsoft AI for Good
Research Lab. Model predictions, not cadastral parcels.
"""
import argparse
import json

FTW_RWANDA_PARQUET = (
    "https://data.source.coop/ftw/global-data/predictions/vectors/alpha/"
    "results-by-admin-conf/admin:country_code=RW/Rwanda.parquet"
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bbox", nargs=4, type=float, metavar=("MIN_LON", "MIN_LAT", "MAX_LON", "MAX_LAT"))
    parser.add_argument("--year", type=int, default=2025, help="determination year to keep (2024 or 2025)")
    parser.add_argument("--out", default="ftw_fields_cache.geojson")
    parser.add_argument("--limit", type=int, default=200000)
    args = parser.parse_args()

    import duckdb
    from shapely import wkb
    from shapely.geometry import mapping

    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs;")
    where = [f"year(\"determination:datetime\") = {int(args.year)}"]
    if args.bbox:
        min_lon, min_lat, max_lon, max_lat = args.bbox
        where.append(
            f"bbox.xmax >= {min_lon} AND bbox.xmin <= {max_lon} "
            f"AND bbox.ymax >= {min_lat} AND bbox.ymin <= {max_lat}"
        )
    query = f"""
        SELECT id, geometry, "metrics:area" AS area_m2, confidence
        FROM read_parquet('{FTW_RWANDA_PARQUET}')
        WHERE {' AND '.join(where)}
        LIMIT {int(args.limit)}
    """
    rows = con.execute(query).fetchall()
    features = []
    for fid, geom_wkb, area_m2, confidence in rows:
        geom = wkb.loads(bytes(geom_wkb))
        features.append({
            "type": "Feature",
            "geometry": mapping(geom.simplify(0.00005, preserve_topology=True)),
            "properties": {
                "id": fid,
                "metrics:area": area_m2,
                "confidence": confidence,
            },
        })
    with open(args.out, "w") as f:
        json.dump({"type": "FeatureCollection", "features": features}, f)
    print(f"Wrote {len(features)} FTW predicted fields to {args.out}")
    print("Attribution: Fields of the World Global Data (1st Edition), CC BY 4.0.")


if __name__ == "__main__":
    main()
