# AgriScan Rwanda

Satellite-based crop health & food security monitoring for Rwanda —
Sentinel-2, CHIRPS, SoilGrids, ESA WorldCover, and NLA LAIS
cadastral parcel boundaries (pilot use, permission requested).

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
- `SUPABASE_URL`, `SUPABASE_KEY` — optional; contacts/ground-truth only. UPI lookup uses LAIS.
- `AT_USERNAME`, `AT_API_KEY`, `AT_SENDER_ID` — optional; SMS alerts are
  not wired to contacts yet.

> **Security note:** an Africa's Talking API key was previously committed
> to this public repository. It must be rotated/revoked in the provider
> dashboard — removing it from code does not un-expose git history.

## Parcel boundaries (LAIS)

Parcel polygons are queried live from the National Land Authority LAIS
service on geodata.rw
(`https://geodata.rw/server/rest/services/LAISData/LAIS_Parcels_cc/MapServer`,
district layers, e.g. Bugesera = layer 1). Fields verified 2026-12-21:
`objectid, upi, province, district, sector, cell, village,
parcel_number, size, area_in_wetland, last_updated_on, shape,
st_area(shape), st_length(shape)` — no owner/personal fields. The app
requests and displays only `upi/district/sector/cell/village/size`.

The service copyright text is blank and no explicit open licence is
published, so the dataset is **not** bulk-downloaded or redistributed in
this repository. The app queries only the selected village/cell at
runtime (attribute + envelope filter, paged at maxRecordCount 1000,
capped at 2,000 parcels, cached 24 h) with attribution "Parcel
boundaries: NLA LAIS via geodata.rw — pilot use, permission requested",
while written pilot permission is requested from NLA. UPI search queries
the selected district layer and selects the parcel geometry. LAIS is the
primary (and only checkbox) parcel layer. Only if LAIS times out (15 s
per page), errors, or returns no parcels does the app show Fields of the
World predicted fields from `ftw_fields_cache.geojson` (Gashora pilot,
CC BY 4.0) as a clearly labelled backup — "LAIS unreachable — showing
predicted fields (FTW) as backup, not cadastral parcels". There is no
separate FTW checkbox. Outside the pilot cache coverage the app says so
plainly and drawn-plot scanning still works. LAIS successes are cached
24 h; failures only 5 min so recovery is picked up quickly.

Note: on 2026-12-21 the LAIS query endpoint returned HTTP 500 for all
query variants tested while layer metadata responded normally, so live
parcel display depends on that service recovering.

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

## Precomputed watchlists (instant officer screen)

`scripts/precompute_watchlists.py` precomputes weekly watchlists ahead
of time (same stress definition/scales as the app) into
`precomputed_watchlists.json`: one entry per sector ranking its cells
(`District|Sector`), plus optional village entries per cell
(`District|Sector|Cell`, `--villages`). The app loads a fresh
(<= 7 days) entry instantly and labels its computed date, window and
source; if the file is absent/stale it computes on demand as before
(6 h cache) and labels that too. A "Recompute for selected dates"
button always bypasses the precomputed entry.

Run it manually for a pilot sector, one district, or everywhere
(resumable — fresh entries are skipped, progress is written after
every sector):

```bash
EE_PROJECT=... EE_SERVICE_ACCOUNT_FILE=/path/to/key.json \
  python scripts/precompute_watchlists.py --district Bugesera --sector Gashora
python scripts/precompute_watchlists.py --all   # all 416 sectors
```

The weekly GitHub Actions job (Monday 03:00 UTC + manual dispatch,
committing the updated JSON, partial progress kept on timeout) is
provided as `docs/precompute-watchlists.workflow.yml`. It is **not
active yet**: the automation that prepared this change does not have
GitHub `workflows` permission, so the repository owner must (1) copy
that file to `.github/workflows/precompute-watchlists.yml` in the
GitHub web UI (Add file -> Create new file, paste contents), and
(2) add two GitHub Actions secrets (Settings -> Secrets and variables
-> Actions): `EE_SERVICE_ACCOUNT_JSON` (the full Earth Engine
service-account JSON key) and `EE_PROJECT`. Credentials are read only
from secrets/environment, never committed.
