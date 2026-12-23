"""Regenerate rwanda_provinces_simplified.geojson for the landing map.

Run from repo root:  python3 scripts/build_landing_map.py
Display-only geometry (district outlines grouped by province,
Douglas-Peucker simplified); never used for statistics.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agriscan_ui import landing_map_features  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main() -> None:
    with open(os.path.join(ROOT, "rwanda_sectors.json")) as f:
        sectors = json.load(f)
    collection = landing_map_features(sectors)
    out = os.path.join(ROOT, "rwanda_provinces_simplified.geojson")
    with open(out, "w") as f:
        json.dump(collection, f, separators=(",", ":"))
    print(f"{len(collection['features'])} districts -> {out} "
          f"({os.path.getsize(out) // 1024} KB)")


if __name__ == "__main__":
    main()
