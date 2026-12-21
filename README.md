# AgriScan Rwanda

Satellite-based crop health & food security monitoring for Rwanda —
Sentinel-2, CHIRPS, SoilGrids, ESA WorldCover, and Fields of the World
predicted field boundaries.

AgriScan compares current Sentinel-2 NDVI (seasonal median composite,
per-pixel SCL cloud/shadow masking) against a 2019–2024 seasonal
baseline. Cropland pixels with NDVI z-score below −1 are reported as
stressed. Sentinel-2 revisits about every 5 days; this is a seasonal
composite, **not real-time** monitoring.

## Configuration (secrets — never hard-code)

Set these in Streamlit secrets or environment variables. The app fails
closed when they are missing; there are no credential defaults in code.

- `EE_PROJECT` — Google Earth Engine project id (or `project_id` inside
  the service-account secret).
- `gcp_service_account` or `EE_PRIVATE_KEY_JSON` — Earth Engine service
  account, as before.
- `SUPABASE_URL`, `SUPABASE_KEY` — optional; only for UPI lookup.
- `AT_USERNAME`, `AT_API_KEY`, `AT_SENDER_ID` — optional; SMS alerts are
  not wired to contacts yet.

> **Security note:** an Africa's Talking API key was previously committed
> to this public repository. It must be rotated/revoked in the provider
> dashboard — removing it from code does not un-expose git history.

## Field boundaries (parcels)

Predicted field polygons come from **Fields of the World Global Data
(1st Edition)**, Taylor Geospatial Institute and Microsoft AI for Good
Research Lab, **CC BY 4.0** (Robinson et al. 2026, arXiv:2605.11055).
Rwanda partition verified in STAC on 2026-12-21: 4,145,473 predicted
fields, 2024–2025, EPSG:4326:
`https://data.source.coop/ftw/global-data/predictions/vectors/alpha/results-by-admin-conf/admin:country_code=RW/Rwanda.parquet`

These are model-predicted remote-sensing field units, **not cadastral
or legal parcels**, and banana/perennial systems may be missed. Median
predicted field size in Rwanda is about 0.06 ha, so many parcels contain
only a handful of 10 m Sentinel-2 pixels; the app reports clear-pixel
count and warns when a parcel is too small/cloudy for a firm verdict.

The full partition is too large to scan per app rerun. Build the local
cache once, then place it next to `app.py`:

```bash
pip install duckdb shapely
python scripts/prepare_ftw_cache.py --bbox MIN_LON MIN_LAT MAX_LON MAX_LAT
# writes ftw_fields_cache.geojson
```

Until that cache exists, the field-boundary layer shows a plain
"not prepared yet" message. Drawn-boundary scanning works regardless.
UPI lookup is location-only until parcel geometry is stored.

Official cadastral parcels (Rwanda NLA) are **not** used: licence/
permission for redistribution has not been established.

## Method notes & limitations

- Stress = NDVI z-score < −1 vs 2019–2024 seasonal baseline mean/std;
  current window is a median. Alert bands (5% / 15% of cropland) are
  app display bands to validate locally, not cited FAO thresholds.
- Season (wet/dry) is decided by majority of days in wet months
  (Mar–May, Oct–Dec).
- Rainfall anomaly compares the selected window with the **same
  calendar window** in baseline years (CHIRPS, ~5.5 km — coarse).
- Cropland mask is ESA WorldCover 2021 class 40 only (10 m, static);
  small intercropped fields, banana and perennials can be misclassified.
- Stressed and total cropland areas are both computed at 10 m scale.
- Missing sector/cell boundaries surface as an error; the app never
  silently substitutes a buffer labelled as that sector/cell.

## Verification checks

- Rainfall: 30-day window anomaly should be plausible (not ≈ −92%).
- Season: Oct–May must classify as wet-majority; Jun–Sep dry.
- Aggregation: stressed km² for a sector must be ≤ its district
  (e.g. Gashora ≤ Bugesera), same dates; Nyagatare/Rubavu as controls.
- Parcel: a ~0.06 ha field should trigger the too-small warning;
  a >1 ha drawn plot should give a stable median/% stressed.

## SMS advisory — design note (not wired up)

Intended workflow: sector-level officers scan their sector regularly,
interpret AgriScan results with local knowledge, and send farmers a
**weekly** SMS advisory. Weekly cadence matches Sentinel-2's ~5-day
revisit; daily alerts would mostly re-send the same composite.

Before any live sending:

- Rotate the previously exposed Africa's Talking key; keep the new key
  only in Streamlit secrets (`AT_USERNAME` / `AT_API_KEY`). The code
  fails closed without them and is currently **not called** anywhere.
- Dry-run / test-number mode first: send only to the officer's own
  number, log the exact message, recipient count and cost estimate.
- Consent: farmers opt in (e.g. via cooperative/sector officer), with a
  working opt-out (STOP) honoured before every send.
- Kinyarwanda template, short and action-oriented, e.g. sector, status,
  one recommended action, officer contact — reviewed by a native speaker.
- Cost per message checked against Africa's Talking Rwanda pricing and
  a monthly cap agreed with whoever pays.
- Audit log: who approved, when, template version, recipient count,
  delivery results — no message sent without a named human approver.

## Boundary data

Sector/cell geometries use composite keys (`District|Sector`, `District|Sector|Cell`) in `rwanda_sectors.json` / `rwanda_cells.json`, with dropdowns generated into `boundary_index.json` by `scripts/regenerate_boundaries.py` (416 sectors, 2,148 cell features; one split cell polygon merged). Name-only keys previously overwrote duplicate place names — e.g. Gashora showed 2 of its 5 cells.

Village (Umudugudu) boundaries are queried live, per selected cell only,
from the NISR "Village Boundary 2022 (Open Data)" ArcGIS FeatureServer
(14,816 villages, updated in 2022 census mapping). The service states
copyright "produced by NISR in 2022" but publishes no explicit licence
terms, so the full dataset is deliberately **not** redistributed in this
repository; the app fetches only the chosen cell's villages (cached 24 h)
and degrades to cell level if the service is unreachable. Village
identity is composite (`District|Sector|Cell|village_id`).

## Performance (balanced caching)

Anomaly summaries (incl. 2019-2024 baseline) are cached per district/sector/cell/village + date range for 6 h; rain stats cached 6 h, SOC/total cropland 24 h. Summary areas use adaptive scale (district 30 m, sector 20 m, cell/village 10 m; stressed and total always same scale, labelled in-app). SOC computes only when its layer is enabled. First load for a new area/date range still pays Earth Engine cold computation; repeat views and map clicks reuse cache.


## Officer workflow

Lazy tools below the farmer summary (nothing computes until opened):
weekly watchlist ranking the selected sector's cells (or cell's villages)
by stressed % weighted by scene confidence, reusing the 6 h cached anomaly
summary; officer-confirmed crop value-at-risk at gusarura as a range
(area x expected yield x price x assumed loss fraction; defaults are
editable, not official statistics — maize 600 and beans 1,800 RWF/kg
from Esoko farmgate observations via TangaBid, 14-18 Dec 2026, price
date 18 Dec 2026; retail can be higher, e.g. beans retail
2,000-3,000 RWF/kg in Nov 2026 Karongi/Nyagatare/Rusizi/Rwamagana
market surveys, so officers should edit to the local market; other
crop prices remain illustrative);
ground-truth feedback stored in session with CSV download (Supabase insert
only if a `GROUND_TRUTH_TABLE` secret names an existing table; no schema
is assumed or created); and a Kinyarwanda/English SMS advisory draft
preview with officer approval — no sending from the app.
