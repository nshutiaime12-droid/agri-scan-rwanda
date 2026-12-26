"""Kinyarwanda-first UI labels and pure display helpers for AgriScan.

Kept dependency-free (no Streamlit / Earth Engine imports) so the label
table and the confidence/verdict logic can be unit-tested anywhere.

Kinyarwanda wording marked in the PR description still needs Nshuti's
native-speaker check before merge; uncertain phrases keep the English
alongside so nothing is confidently wrong.
"""

import math

LABELS: dict[str, dict[str, str]] = {
    "rw": {
        "title": "🌾 Agri-Scan Rwanda — Uko imyaka imeze",
        "subtitle": (
            "Amakuru ya satelite ku buzima bw'imyaka. Sentinel-2 "
            "isubiramo buri minsi igera kuri 5; ibi si amakuru "
            "y'ako kanya (not real-time)."
        ),
        "language": "Ururimi / Language",
        "location_header": "📍 Aho uri (Location)",
        "district": "Akarere (District)",
        "sector": "Umurenge (Sector)",
        "cell": "Akagari (Cell)",
        "village": "Umudugudu (Village)",
        "all_sectors": "Imirenge yose",
        "all_cells": "Utugari twose",
        "all_villages": "Imidugudu yose",
        "select_cell_first": "Hitamo akagari ubanza",
        "upi": "🆔 UPI (nimero y'umurima)",
        "dates_header": "📅 Igihe (Date range)",
        "start": "Itangiriro",
        "end": "Iherezo",
        "layers_header": "🛰️ Ibyo ubona ku ikarita (Map layers)",
        "layer_ndvi": "Uko imyaka imeze (Sentinel-2)",
        "layer_rain": "Imvura ugereranyije n'ibisanzwe % (CHIRPS)",
        "layer_soc": "Ubutaka — karuboni (SoilGrids)",
        "layer_parcels": "Imipaka y'imirima (LAIS)",
        "verdict_heading": "Uko imyaka imeze hano",
        "verdict_high": "🔴 Witondere cyane: imyaka myinshi iri mu kaga.",
        "verdict_moderate": "🟡 Witondere: imyaka imwe n'imwe irimo kugabanuka.",
        "verdict_normal": "🟢 Imyaka imeze neza muri rusange.",
        "verdict_no_data": "⚠️ Nta makuru ahagije ya satelite muri iki gihe.",
        "action_high": "Sura umurima vuba; reba amazi, ifumbire n'udukoko.",
        "action_moderate": "Reba imirima yagaragayeho ikibazo muri iki cyumweru.",
        "action_normal": "Komeza ukurikirane bisanzwe.",
        "action_no_data": "Gerageza kongera igihe cyatoranyijwe.",
        "stressed_share": "imyaka iri mu kaga",
        "confidence": "Icyizere cy'amakuru",
        "confidence_high": "Cyiza",
        "confidence_medium": "Hagati",
        "confidence_low": "Gito",
        "confidence_none": "Nta makuru",
        "images": "amafoto ya Sentinel-2",
        "last_clear": "Iheruka kubona neza",
        "days_ago": "iminsi ishize",
        "today": "uyu munsi",
        "clear_coverage": "byagaragaye neza mu minsi 20 ishize",
        "latest_clear_unavailable": "Nta foto iheruka igaragara neza muri iki gihe — ibisubizo ni iby'igihe cyose cyatoranyijwe. (No recent clear view; seasonal result shown.)",
        "technical": "🔬 Amakuru arambuye (technical details — ku bashaka)",
        "selected_area": "Aho wahisemo",
        "season": "Igihe cy'ihinga",
        "wet_season": "🌧️ Igihe cy'imvura",
        "dry_season": "☀️ Igihe cy'izuba",
        "cropland_stress": "Imyaka iri mu kaga",
        "total_cropland": "Ubutaka buhingwa bwose",
        "data_confidence": "Icyizere cy'amakuru",
        "vegetation_water": "Amazi mu myaka (NDMI)",
        "rainfall_anomaly": "Imvura ugereranyije %",
        "soil_carbon": "Karuboni mu butaka",
        "parcel_area": "Ubuso",
        "parcel_clear_pixels": "Amapikiseli agaragara neza (10 m)",
        "parcel_median_z": "Z-score yo hagati",
        "parcel_stressed": "Ibyagaragaye mu kaga",
        "parcel_coverage": "Igice cyagaragaye neza",
        "parcel_not_enough": "⚠️ Igice cyagaragaye neza ni gito cyane — nta gisubizo gihamye kuri uyu murima muri iki gihe.",
        "parcel_last_clear": "Iheruka kubona neza (hagati)",
        "parcel_oldest_clear": "Iya kera kurusha izindi yakoreshejwe",
        "parcel_analytics_title": "🎯 Isesengura ry'umurima wahisemo",
        "parcel_scanning": "Turimo gusuzuma umurima wahisemo…",
        "field_analytics_title": "🎯 Isesengura ry'umurima wahisemo (FTW — uburyo bw'inyongera, si umurima wemewe)",
        "drawn_plot_title": "🎯 Isesengura ry'ahantu washushanyije",
        "coverage_most": "Umurima wose wagaragaye neza.",
        "coverage_part": "Ibicu byahishe igice cy'umurima — ibisubizo ni iby'igice cyagaragaye.",
        "coverage_much": "Ibicu byahishe umurima cyane — ibisubizo ni ibyo kwitondera.",
        "officer_header": "🧭 Umujyanama w'ubuhinzi (Officer workflow)",
        "watchlist": "📋 Aho usura mbere muri iki cyumweru (watchlist)",
        "crop_value": "🌽 Igihingwa n'agaciro kari mu kaga (gusarura)",
        "ground_truth": "✅ Ibyo wabonye ku murima (ground truth)",
        "sms_draft": "📱 Ubutumwa bwa SMS (preview gusa — ntibwoherezwa)",
        "farmer_summary": "🌾 Incamake (Farmer summary)",
        "field_status": "🚦 Uko umurima umeze",
        "extension_alert": "📱 Ubutumwa ku mujyanama",
        "location_details": "📍 Aho umurima uri",
        "not_specified": "Ntibyatoranyijwe",
        "export_header": "📥 Kohereza (Export)",
        "tab_home": "🏠 Ahabanza",
        "tab_place": "📍 Aho ndi",
        "tab_officer": "🧭 Umujyanama",
        "province": "Intara (Province)",
        "province_east": "Iburasirazuba",
        "province_north": "Amajyaruguru",
        "province_south": "Amajyepfo",
        "province_west": "Iburengerazuba",
        "province_kigali": "Umujyi wa Kigali",
        "guided_heading": "📍 Hitamo aho uherereye",
        "guided_help": "Hitamo intambwe ku yindi. Ushobora guhagarara aho ugeze — urugero, ku murenge gusa. Hanyuma jya kuri Ahabanza urebe imyaka.",
        "no_account": "Nta konti isabwa. Umuntu wese ashobora kureba.",
        "map_heading": "🗺️ Ikarita y'imirima",
        "map_help": "Kanda ku murima wawe urebe uko umeze. Ibara ryerekana uko imyaka imeze ugereranyije n'ibisanzwe.",
        "upi_heading": "Andika UPI y'umurima wawe",
        "welcome_heading": "👋 Murakaza neza! Hitamo aho uherereye",
        "welcome_help": "Tangira uhitamo intara, akarere, umurenge, akagari n'umudugudu wawe. Ushobora guhagarara aho ugeze. Hanyuma urebe uko imyaka imeze aho uri.",
        "welcome_upi_help": "Cyangwa andika UPI y'umurima wawe niba uyizi (hitamo akarere karimo umurima mbere).",
        "see_crops": "🌾 Reba uko imyaka imeze",
        "change_location": "📍 Hindura aho uri",
        "apply_location": "🌾 Reba aho hantu",
        "apply_location_help": "Guhindura aho uri ntibihindura ibisubizo kugeza ukande buto — nta kubara gushya bitangiye utabishaka.",
        "landing_map_caption": "Intara z'u Rwanda — intara n'akarere wahisemo bireretswe.",
    },
    "en": {
        "title": "🌾 Agri-Scan Rwanda: Crop Health & Climate Intelligence",
        "subtitle": (
            "Seasonal Earth Observation & Food Security Monitoring — "
            "Sentinel-2 Z-Score · CHIRPS · SoilGrids · ESA WorldCover. "
            "Sentinel-2 revisits about every 5 days; this is a seasonal "
            "composite, not real-time."
        ),
        "language": "Ururimi / Language",
        "location_header": "📍 Location & Search",
        "district": "District (Akarere)",
        "sector": "Sector (Umurenge)",
        "cell": "Cell (Akagari)",
        "village": "Village (Umudugudu)",
        "all_sectors": "All Sectors",
        "all_cells": "All Cells",
        "all_villages": "All Villages",
        "select_cell_first": "Select a cell first",
        "upi": "🆔 UPI (Parcel ID)",
        "dates_header": "📅 Date Range",
        "start": "Start",
        "end": "End",
        "layers_header": "🛰️ Map Layers",
        "layer_ndvi": "Crop Vigor Z-Score Anomaly (Sentinel-2)",
        "layer_rain": "Rainfall Anomaly % (CHIRPS)",
        "layer_soc": "Soil Organic Carbon (SoilGrids)",
        "layer_parcels": "Parcel boundaries (LAIS cadastral parcels)",
        "verdict_heading": "How crops are doing here",
        "verdict_high": "🔴 High alert: much of the cropland is stressed.",
        "verdict_moderate": "🟡 Caution: some crops are slowing down.",
        "verdict_normal": "🟢 Crops look broadly stable.",
        "verdict_no_data": "⚠️ Not enough satellite data in this window.",
        "action_high": "Inspect fields soon; check water, fertiliser and pests.",
        "action_moderate": "Spot-check the highlighted areas this week.",
        "action_normal": "Continue routine monitoring.",
        "action_no_data": "Try widening the selected date range.",
        "stressed_share": "of cropland stressed",
        "confidence": "Data confidence",
        "confidence_high": "High",
        "confidence_medium": "Medium",
        "confidence_low": "Low",
        "confidence_none": "No data",
        "images": "Sentinel-2 images",
        "last_clear": "Last clear view",
        "days_ago": "days ago",
        "today": "today",
        "clear_coverage": "seen clearly in the last 20 days",
        "latest_clear_unavailable": "No recent clear satellite view in this window — the seasonal result is shown instead.",
        "technical": "🔬 Technical details (for those who want them)",
        "selected_area": "Selected Area",
        "season": "Season",
        "wet_season": "🌧️ Wet Season",
        "dry_season": "☀️ Dry Season",
        "cropland_stress": "Cropland Stress",
        "total_cropland": "Total Cropland Area",
        "data_confidence": "Data Confidence",
        "vegetation_water": "Vegetation Water (NDMI)",
        "rainfall_anomaly": "Rainfall Anomaly",
        "soil_carbon": "Soil Organic Carbon",
        "parcel_area": "Area",
        "parcel_clear_pixels": "Clear pixels (10 m)",
        "parcel_median_z": "Median Z-score",
        "parcel_stressed": "Share stressed",
        "parcel_coverage": "Share of parcel seen clearly",
        "parcel_not_enough": "⚠️ Less than half of this parcel was seen clearly — no firm verdict for this parcel in this window.",
        "parcel_last_clear": "Last clear view (median)",
        "parcel_oldest_clear": "Oldest clear view used",
        "parcel_analytics_title": "🎯 Selected Parcel Analytics",
        "parcel_scanning": "Scanning the selected parcel…",
        "field_analytics_title": "🎯 Selected Field Analytics (FTW predicted field — backup, not a cadastral parcel)",
        "drawn_plot_title": "🎯 Drawn Plot Analytics",
        "coverage_most": "Most of the field was seen clearly.",
        "coverage_part": "Clouds hid part of the field — result covers the part seen.",
        "coverage_much": "Clouds hid much of the field — treat the result with caution.",
        "officer_header": "🧭 Officer Workflow",
        "watchlist": "📋 Weekly watchlist — visit first",
        "crop_value": "🌽 Crop & value at risk (gusarura)",
        "ground_truth": "✅ Ground-truth feedback",
        "sms_draft": "📱 SMS advisory draft (preview only)",
        "farmer_summary": "🌾 Farmer-Friendly Summary (Amakuru y'Ubuhinzi)",
        "field_status": "🚦 Simple Field Status",
        "extension_alert": "📱 Extension Alert",
        "location_details": "📍 Farm Location Details",
        "not_specified": "Not specified",
        "export_header": "📥 Export",
        "tab_home": "🏠 Ahabanza (Home)",
        "tab_place": "📍 Aho ndi (Where I am)",
        "tab_officer": "🧭 Umujyanama (Officer)",
        "province": "Province (Intara)",
        "province_east": "Eastern Province",
        "province_north": "Northern Province",
        "province_south": "Southern Province",
        "province_west": "Western Province",
        "province_kigali": "City of Kigali",
        "guided_heading": "📍 Choose where you are",
        "guided_help": "Choose step by step. You can stop at any level — for example, at sector only. Then open Ahabanza to see the crops.",
        "no_account": "No account needed. Anyone can look.",
        "map_heading": "🗺️ Field map",
        "map_help": "Tap your field to see how it is doing. Colour shows crop condition compared with normal.",
        "upi_heading": "Enter your parcel UPI",
        "welcome_heading": "👋 Welcome! Choose where you are",
        "welcome_help": "Start by choosing your province, district, sector, cell and village. You can stop at any level. Then see how the crops are doing there.",
        "welcome_upi_help": "Or enter your parcel UPI if you know it (choose the district containing the parcel first).",
        "see_crops": "🌾 See how the crops are doing",
        "change_location": "📍 Change location",
        "apply_location": "🌾 View this place",
        "apply_location_help": "Changing the picker does not change the results until you press the button — no new computation starts while you are still choosing.",
        "landing_map_caption": "Rwanda provinces — your selected province and district are highlighted.",
    },
}

# Alert bands mirror app.py (HIGH_ALERT_PCT / MODERATE_ALERT_PCT). Kept as
# arguments with these defaults so tests pin the current behaviour.
HIGH_ALERT_PCT = 15.0
MODERATE_ALERT_PCT = 5.0

# Latest-clear compositing window (days) and staleness thresholds.
# Area summaries keep the 20-day trailing window inside the selected
# dates. A selected/drawn parcel gets a stronger time fill (Nshuti,
# 23 Dec 2026): look back up to 30 days from the end date -- including
# before the selected start -- for the most recent clear view of each
# pixel. Every filled pixel is a real observation; pixels with no
# clear view in 30 days stay empty, and age lowers confidence below.
LATEST_CLEAR_WINDOW_DAYS = 20
PARCEL_LATEST_CLEAR_WINDOW_DAYS = 30
STALE_MEDIAN_AGE_DAYS = 12
VERY_STALE_MEDIAN_AGE_DAYS = 20
LOW_CLEAR_COVERAGE_PCT = 50.0


def label(lang: str, key: str) -> str:
    """Label for `key` in `lang`, falling back to English, then the key."""
    return LABELS.get(lang, {}).get(key) or LABELS["en"].get(key) or key


def verdict_keys(stress_pct: float, n_images: int,
                 high: float = HIGH_ALERT_PCT,
                 moderate: float = MODERATE_ALERT_PCT) -> tuple[str, str, str]:
    """(verdict label key, action label key, colour) for the verdict card.

    Same thresholds as the existing advisory logic; display only.
    """
    if n_images == 0:
        return "verdict_no_data", "action_no_data", "#6b7280"
    if stress_pct > high:
        return "verdict_high", "action_high", "#c0392b"
    if stress_pct > moderate:
        return "verdict_moderate", "action_moderate", "#d4a017"
    return "verdict_normal", "action_normal", "#1e8449"


def latest_clear_unavailable_reason(n_recent, seen_count=None):
    """Why latest-clear fill cannot run, or None if it can.

    An empty trailing-window collection mosaics to an image with no
    bands, so selecting obs_ms throws in Earth Engine. Scenes can exist
    in the selected range yet none in the trailing 20/30-day window
    (e.g. a long or old range), so this must be checked explicitly.
    seen_count=0 means scenes existed but every pixel was cloud/shadow
    masked: also no fill, seasonal composite stands.
    """
    if not n_recent:
        return "no_recent_scenes"
    if seen_count is not None and not seen_count:
        return "no_clear_pixels"
    return None


def confidence_level(n_images: int,
                     median_age_days: float | None = None,
                     clear_coverage_pct: float | None = None) -> str:
    """Confidence level: 'high' | 'medium' | 'low' | 'none'.

    Base level from scene count (unchanged from app.py). Step 2: when the
    latest clear view is old (median age over the trailing window) or much
    of the cropland was not seen clearly, drop one level — never below
    'low' while any scene exists. Unknown age/coverage changes nothing.
    """
    if n_images >= 8:
        level = 3
    elif n_images >= 3:
        level = 2
    elif n_images > 0:
        level = 1
    else:
        return "none"
    stale = median_age_days is not None and median_age_days > STALE_MEDIAN_AGE_DAYS
    patchy = (clear_coverage_pct is not None
              and clear_coverage_pct < LOW_CLEAR_COVERAGE_PCT)
    if stale or patchy:
        level = max(1, level - 1)
    return {3: "high", 2: "medium", 1: "low"}[level]


def age_phrase(lang: str, median_age_days: float | None) -> str | None:
    """Human phrase for the median last-clear age, or None if unknown."""
    if median_age_days is None:
        return None
    days = int(round(median_age_days))
    if days <= 0:
        return label(lang, "today")
    return f"{days} {label(lang, 'days_ago')}"


PARCEL_MIN_CLEAR_COVERAGE_PCT = 50.0


def parcel_bounds(feature: dict,
                  min_span_deg: float = 0.0004) -> list | None:
    """Leaflet bounds [[south, west], [north, east]] for a parcel.

    Tiny parcels are expanded to a minimum span (~45 m) so fitBounds
    frames the parcel with a little context instead of zooming to a
    point. None when the feature has no usable coordinates.
    """
    coords: list = []

    def _walk(obj):
        if isinstance(obj, (list, tuple)):
            if len(obj) == 2 and all(
                    isinstance(v, (int, float)) for v in obj):
                coords.append(obj)
            else:
                for item in obj:
                    _walk(item)

    _walk((feature.get("geometry") or {}).get("coordinates", []))
    if not coords:
        return None
    west = min(c[0] for c in coords)
    east = max(c[0] for c in coords)
    south = min(c[1] for c in coords)
    north = max(c[1] for c in coords)
    if east - west < min_span_deg:
        mid = (west + east) / 2
        west, east = mid - min_span_deg / 2, mid + min_span_deg / 2
    if north - south < min_span_deg:
        mid = (south + north) / 2
        south, north = mid - min_span_deg / 2, mid + min_span_deg / 2
    return [[south, west], [north, east]]


def parcel_identity(feature: dict) -> str:
    """Stable identity for a selected parcel/field.

    UPI (LAIS) or id (FTW) when present, else the rounded bounds.
    Used to zoom to a parcel once when it is newly selected, not on
    every rerun.
    """
    props = feature.get("properties") or {}
    for key in ("upi", "id"):
        if props.get(key):
            return f"{props.get('source') or 'parcel'}:{props[key]}"
    bounds = parcel_bounds(feature)
    if bounds is None:
        return "parcel:unknown"
    flat = [round(v, 6) for pair in bounds for v in pair]
    return "parcel:bounds:" + ",".join(str(v) for v in flat)


PARCEL_ZOOM_MIN = 15
PARCEL_ZOOM_MAX = 19


def parcel_zoom(span_deg: float) -> int:
    """Zoom framing a parcel of `span_deg` degrees, filling the map.

    Nshuti, 27 Dec 2026: zoom more fully to the selected parcel.
    Sized so the parcel span is roughly 60% of the visible width on
    a typical ~700 px map (visible width = 360/2^zoom * 700/256
    degrees), i.e. about one level tighter than the old 15-18
    ladder. Capped 15-19: 19 is the OSM basemap maximum and keeps
    a 10 m Sentinel-2 pixel from becoming misleadingly huge on a
    tiny parcel; the 15 floor keeps a very large parcel framed
    instead of cropped.
    """
    if not span_deg or span_deg <= 0:
        return PARCEL_ZOOM_MAX
    zoom = math.floor(math.log2(590.0 / span_deg))
    return max(PARCEL_ZOOM_MIN, min(PARCEL_ZOOM_MAX, zoom))


def parcel_view(feature: dict) -> tuple[list, int] | None:
    """(center, zoom) framing a parcel, for st_folium center/zoom.

    Zoom from the parcel's span via parcel_zoom (15-19, parcel
    fills most of the frame). None without coordinates.
    """
    bounds = parcel_bounds(feature)
    if bounds is None:
        return None
    (south, west), (north, east) = bounds
    span = max(north - south, east - west)
    return ([(south + north) / 2, (west + east) / 2],
            parcel_zoom(span))


# Parcel focus mode (Nshuti, 27 Dec 2026, Umujyanama-style): when a
# parcel is selected, only that parcel shows in full colour; the
# village/area layers and neighbouring parcels fade back, so the
# visual matches the truth -- the result is for the selected parcel
# only, the village was already computed and is not recalculated.
# Clearing the selection restores full village colours. Styles only:
# no calculation changes, neighbours stay clickable (clicks are
# resolved by coordinates, not by feature fill).
FOCUS_AREA_LAYER_OPACITY = 0.35


def area_layer_opacity(focus_active: bool) -> float:
    """Opacity for village/area EE layers (NDVI/rain/SOC)."""
    return FOCUS_AREA_LAYER_OPACITY if focus_active else 1.0


def parcel_outline_style(is_selected: bool, focus_active: bool,
                         dashed: bool = False) -> dict:
    """Folium style for one parcel/field outline.

    No focus: the original black outline. Focus: neighbours fade
    to a thin grey outline with a faint fill (still visible and
    clickable, cheaper to redraw); the selected parcel itself is
    drawn separately with selected_parcel_style, so a selected
    feature in the parcel layer also fades here and never doubles
    the red border.
    """
    style = {"color": "#111111", "weight": 2,
             "fillColor": "#111111", "fillOpacity": 0}
    if dashed:
        style["dashArray"] = "4"
    if focus_active:
        style = {"color": "#666666", "weight": 1, "opacity": 0.35,
                 "fillColor": "#888888", "fillOpacity": 0.08}
        if dashed:
            style["dashArray"] = "4"
    return style


def selected_parcel_style() -> dict:
    """Selected parcel: clear red border (Nshuti likes it, keep),
    near-transparent fill so the parcel's own colours show through
    at full strength instead of being washed pink."""
    return {"color": "#ff0000", "weight": 4,
            "fillColor": "#ff0000", "fillOpacity": 0.05}


def parcel_coverage(clear_pixels: int | None,
                    area_ha: float | None) -> dict:
    """Clear-pixel coverage of a selected parcel at 10 m pixels.

    One 10 m pixel covers 100 m2, so 1 ha holds about 100 pixels.
    Coverage is capped at 100% (edge pixels can make the raw count
    exceed the area estimate on small/irregular parcels). Below
    PARCEL_MIN_CLEAR_COVERAGE_PCT the parcel gets no firm verdict:
    the stressed share would describe only the seen part.
    """
    if not area_ha or area_ha <= 0:
        return {"total_pixels_est": None, "coverage_pct": None,
                "enough_clear": False}
    total = max(1, round(area_ha * 100))
    if clear_pixels is None:
        return {"total_pixels_est": total, "coverage_pct": None,
                "enough_clear": False}
    pct = round(min(100.0, 100.0 * clear_pixels / total), 1)
    return {"total_pixels_est": total, "coverage_pct": pct,
            "enough_clear": pct >= PARCEL_MIN_CLEAR_COVERAGE_PCT}


def parcel_confidence_level(clear_pixels: int | None,
                            median_age_days: float | None = None,
                            coverage_pct: float | None = None) -> str:
    """Parcel confidence: 'moderate' | 'low' | 'indicative'.

    Base from clear-pixel count (10 m pixels; edge mixing matters on
    small parcels). Confidence falls as the time fill ages: median
    last-clear age over STALE_MEDIAN_AGE_DAYS drops one level, over
    VERY_STALE_MEDIAN_AGE_DAYS drops another. Coverage below half the
    parcel is indicative only, matching the no-firm-verdict rule.
    Unknown age/coverage changes nothing.
    """
    if not clear_pixels or clear_pixels < 10:
        return "indicative"
    level = 2 if clear_pixels >= 30 else 1  # 2 moderate, 1 low, 0 indicative
    if median_age_days is not None:
        if median_age_days > VERY_STALE_MEDIAN_AGE_DAYS:
            level -= 2
        elif median_age_days > STALE_MEDIAN_AGE_DAYS:
            level -= 1
    if coverage_pct is not None and coverage_pct < PARCEL_MIN_CLEAR_COVERAGE_PCT:
        level = 0
    return {2: "moderate", 1: "low", 0: "indicative"}[max(0, level)]


def coverage_key(clear_pixels: int | None) -> str:
    """Plain-language coverage wording key for the farmer-facing card.

    Raw pixel counts stay in the collapsed technical section for
    honesty/transparency; farmers see words, not counts.
    """
    if not clear_pixels or clear_pixels < 10:
        return "coverage_much"
    if clear_pixels < 30:
        return "coverage_part"
    return "coverage_most"


# Province (Intara) -> districts (Uturere), static administrative mapping
# for the guided location flow. Keys are label suffixes (province_<key>).
# District lists are alphabetical; together they cover all 30 districts
# in boundary_index.json (pinned by tests).
PROVINCES: dict[str, list[str]] = {
    "east": ["Bugesera", "Gatsibo", "Kayonza", "Kirehe", "Ngoma",
             "Nyagatare", "Rwamagana"],
    "north": ["Burera", "Gakenke", "Gicumbi", "Musanze", "Rulindo"],
    "south": ["Gisagara", "Huye", "Kamonyi", "Muhanga", "Nyamagabe",
              "Nyanza", "Nyaruguru", "Ruhango"],
    "west": ["Karongi", "Ngororero", "Nyabihu", "Nyamasheke", "Rubavu",
             "Rusizi", "Rutsiro"],
    "kigali": ["Gasabo", "Kicukiro", "Nyarugenge"],
}


def province_of_district(district: str) -> str | None:
    """Province key containing `district`, or None if unknown."""
    for key, districts in PROVINCES.items():
        if district in districts:
            return key
    return None


# ── Landing map geometry (pure helpers, unit-tested) ─────────────────────
# The welcome screen shows Rwanda with its provinces behind/beside the
# picker. Full sector geometry is ~900 KB / 25k points -- far too heavy
# to ship to the browser on every landing rerun -- so the repo carries a
# pre-simplified copy (rwanda_provinces_simplified.geojson, generated by
# scripts/build_landing_map.py from rwanda_sectors.json). These helpers
# do the simplification; the app only loads the small result, cached.

def _perp_distance(point, start, end) -> float:
    """Perpendicular distance from point to segment start-end (degrees)."""
    (x, y), (x1, y1), (x2, y2) = point, start, end
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return ((x - x1) ** 2 + (y - y1) ** 2) ** 0.5
    t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
    return ((x - (x1 + t * dx)) ** 2 + (y - (y1 + t * dy)) ** 2) ** 0.5


def simplify_ring(ring, tolerance: float = 0.003) -> list:
    """Douglas-Peucker simplification of one polygon ring.

    Keeps the ring closed and never returns fewer than 4 points, so a
    tiny sector cannot collapse into an invalid polygon. Coordinates
    are rounded to 4 decimals (~11 m) -- plenty for a landing map,
    never used for statistics.
    """
    pts = [(float(p[0]), float(p[1])) for p in ring]
    if len(pts) <= 4:
        return [[round(x, 4), round(y, 4)] for x, y in pts]
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        first, last = stack.pop()
        worst, worst_i = tolerance, None
        for i in range(first + 1, last):
            dist = _perp_distance(pts[i], pts[first], pts[last])
            if dist > worst:
                worst, worst_i = dist, i
        if worst_i is not None:
            keep[worst_i] = True
            stack.append((first, worst_i))
            stack.append((worst_i, last))
    simplified = [[round(x, 4), round(y, 4)]
                  for (x, y), k in zip(pts, keep) if k]
    if len(simplified) < 4:  # degenerate: fall back to a coarse stride
        stride = max(1, len(pts) // 8)
        simplified = [[round(x, 4), round(y, 4)] for x, y in pts[::stride]]
        if simplified[0] != simplified[-1]:
            simplified.append(list(simplified[0]))
    return simplified


def simplify_geometry(geometry: dict, tolerance: float = 0.003) -> dict | None:
    """Simplify a Polygon/MultiPolygon GeoJSON geometry, or None."""
    if not isinstance(geometry, dict):
        return None
    gtype, coords = geometry.get("type"), geometry.get("coordinates")
    if gtype == "Polygon" and coords:
        return {"type": "Polygon",
                "coordinates": [simplify_ring(r, tolerance) for r in coords]}
    if gtype == "MultiPolygon" and coords:
        return {"type": "MultiPolygon",
                "coordinates": [[simplify_ring(r, tolerance) for r in poly]
                                for poly in coords]}
    return None


def landing_map_features(sector_geometries: dict,
                         tolerance: float = 0.006) -> dict:
    """FeatureCollection of 30 simplified district MultiPolygons tagged
    with province, for the landing map only (display, never statistics).
    Sector polygons are grouped by district; keys are "district|sector".
    Grouping + simplification keeps the payload ~100 KB instead of the
    ~900 KB full sector file."""
    by_district: dict[str, list] = {}
    for key in sorted(sector_geometries):
        district = key.partition("|")[0]
        geometry = simplify_geometry(sector_geometries[key], tolerance)
        if geometry is None:
            continue
        polygons = (geometry["coordinates"]
                    if geometry["type"] == "MultiPolygon"
                    else [geometry["coordinates"]])
        by_district.setdefault(district, []).extend(polygons)
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature",
         "geometry": {"type": "MultiPolygon", "coordinates": polygons},
         "properties": {"district": district,
                        "province": province_of_district(district) or ""}}
        for district, polygons in sorted(by_district.items())]}


# ── Precomputed fast path (pure logic, unit-tested) ──────────────────────
# precomputed_watchlists.json carries cell-level rows per sector, computed
# weekly. Aggregating those rows gives an instant, honest summary for a
# cell / sector / district while the live Earth Engine calculation runs;
# the live result then replaces it. Village level: a village row if
# precomputed, else the parent CELL row clearly scoped as cell-level
# (never labelled as the village's own numbers).

def _parse_iso(value):
    from datetime import datetime, timezone
    try:
        parsed = datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None \
        else parsed


def precomputed_summary(entries: dict, district: str, sector: str,
                        cell: str | None = None,
                        village_id: str | None = None,
                        village_name: str | None = None,
                        max_age_days: int = 7, now=None) -> dict | None:
    """Aggregate fresh precomputed rows for the selected place, or None.

    Returns stress_pct / stress_km2 / total_km2 / n_images (minimum
    scene count across rows, the honest confidence bound), plus
    computed_at (oldest entry used), window_start/end and coverage
    ("5 cells" / "12 of 14 sectors"). Stale (>max_age_days), missing
    or malformed data returns None -- the live path then stands alone.
    """
    from datetime import datetime, timedelta, timezone
    if not isinstance(entries, dict) or not entries:
        return None
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=max_age_days)

    def _fresh(entry):
        computed = _parse_iso(entry.get("computed_at")) \
            if isinstance(entry, dict) else None
        return computed if computed and computed >= cutoff else None

    rows: list[dict] = []
    computed_ats, starts, ends = [], [], []
    coverage = ""
    scope = "sector"
    if village_id and sector and sector != "All Sectors" and cell:
        vent = entries.get(f"{district}|{sector}|{cell}")
        vcomputed = _fresh(vent) if vent else None
        if vcomputed and vent.get("rows"):
            vrows = [r for r in vent["rows"]
                     if (village_name and r.get("name") == village_name)
                     or (village_id and str(r.get("village_id") or "") == str(village_id))]
            if vrows:
                rows, coverage, scope = vrows, f"village {village_name or ''}".strip(), "village"
                computed_ats, starts, ends = [vcomputed], [vent.get("window_start")], [vent.get("window_end")]
        # else fall through to parent-cell row below, scoped as cell
    if rows:
        pass
    elif sector and sector != "All Sectors":
        entry = entries.get(f"{district}|{sector}")
        computed = _fresh(entry) if entry else None
        if not computed or not entry.get("rows"):
            return None
        if cell:
            rows = [r for r in entry["rows"] if r.get("name") == cell]
            if not rows:
                return None
            coverage = f"cell {cell}"
            scope = "cell_parent" if village_id else "cell"
        else:
            rows = list(entry["rows"])
            coverage = f"{len(rows)} cells"
            scope = "sector"
        computed_ats = [computed]
        starts = [entry.get("window_start")]
        ends = [entry.get("window_end")]
    else:
        district_entries = {
            k: v for k, v in entries.items()
            if k.startswith(district + "|") and isinstance(v, dict)}
        fresh = {k: v for k, v in district_entries.items() if _fresh(v)}
        if not fresh or len(fresh) * 2 < len(district_entries):
            return None
        for entry in fresh.values():
            rows.extend(entry.get("rows") or [])
            computed_ats.append(_fresh(entry))
            starts.append(entry.get("window_start"))
            ends.append(entry.get("window_end"))
        coverage = f"{len(fresh)} of {len(district_entries)} sectors"
        scope = "district"
    try:
        stress_km2 = round(sum(float(r["stress_km2"]) for r in rows), 2)
        total_km2 = round(sum(float(r["total_km2"]) for r in rows), 2)
        n_images = min(int(r.get("n_images") or 0) for r in rows)
    except (KeyError, TypeError, ValueError):
        return None
    if total_km2 <= 0:
        return None
    return {
        "stress_pct": round(stress_km2 / total_km2 * 100, 1),
        "stress_km2": stress_km2,
        "total_km2": total_km2,
        "n_images": n_images,
        "computed_at": min(computed_ats).date().isoformat(),
        "window_start": min(s for s in starts if s),
        "window_end": max(e for e in ends if e),
        "coverage": coverage,
        "scope": scope,
    }


def selected_parcel_view(stored, identity):
    """(center, zoom) to pass to st_folium for the selected parcel.

    `stored` is (identity, center, zoom) saved at selection time.
    The view is returned on EVERY render while that parcel stays
    selected, not consumed one-shot: a one-shot pending view was
    lost when an extra rerun (NDVI-layer redraw) or a component
    remount happened after it was popped, leaving the map at village
    level (Nshuti retest, 27 Dec 2026). Passing the same center/zoom
    repeatedly does not fight panning: streamlit-folium only calls
    setView when the center/zoom props CHANGE versus the last props
    it received, so after the user pans, an unchanged prop is a
    no-op. Selecting a different parcel changes the props and frames
    it; reselecting the first changes them back and reframes it.
    """
    if not stored or not identity:
        return None
    stored_identity, center, zoom = stored
    if stored_identity != identity:
        return None
    return (center, zoom)


def bounded_cache_get(cache: dict, key):
    """Cache lookup that refreshes recency (move-to-end)."""
    if key not in cache:
        return None
    value = cache.pop(key)
    cache[key] = value
    return value


def bounded_cache_put(cache: dict, key, value, cap: int = 32,
                      prefix: str | None = None) -> None:
    """Insert and evict oldest entries beyond `cap`.

    With `prefix`, only keys starting with it count toward the cap
    (one shared dict can hold several cache families). Eviction is
    oldest-first by insertion/recency order; a cache hit via
    bounded_cache_get makes an entry most-recent, so reselecting a
    parcel protects it from eviction instead of recomputing.
    """
    cache.pop(key, None)
    cache[key] = value
    keys = [k for k in cache
            if prefix is None or str(k).startswith(prefix)]
    for old in keys[:-cap] if cap > 0 else keys:
        cache.pop(old, None)


def area_cache_key(district, sector, cell, village_id, start_str, end_str,
                   version="v2-latest-clear"):
    """Cache key for village/area results (summary, rain, total, graph).

    Deliberately contains NO parcel identity: clicking a parcel must
    reuse the already-computed village/area results for the same
    location + dates, never trigger a village recalculation (Nshuti,
    27 Dec 2026: the colour map is already shown, a parcel click
    should calculate only the parcel). Location or date changes give
    a different key, so stale results are never mixed across villages
    or windows.
    """
    return (district, sector, cell, village_id, start_str, end_str, version)


def roi_cache_key(district, sector, cell, village_id):
    """Cache key for the ROI geometry of one location.

    build_roi() validates the boundary overlap with an Earth Engine
    getInfo round-trip; uncached, every rerun (every parcel click)
    paid it again even though the boundary never changes.
    """
    return (district, sector, cell, village_id)
