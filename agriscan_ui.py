"""Kinyarwanda-first UI labels and pure display helpers for AgriScan.

Kept dependency-free (no Streamlit / Earth Engine imports) so the label
table and the confidence/verdict logic can be unit-tested anywhere.

Kinyarwanda wording marked in the PR description still needs Nshuti's
native-speaker check before merge; uncertain phrases keep the English
alongside so nothing is confidently wrong.
"""

import unicodedata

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
        "search_heading": "🔎 Shakisha aho uri",
        "search_help": "Andika izina ry'akarere, umurenge, akagari cyangwa umudugudu, uhitemo aho uri.",
        "search_placeholder": "Andika izina ry'aho uri…",
        "search_no_results": "Nta hantu habonetse. Gerageza irindi zina cyangwa ukoreshe urutonde rukurikira.",
        "search_min_chars": "Andika nibura inyuguti 3.",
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
        "search_heading": "🔎 Search for your place",
        "search_help": "Type a district, sector, cell or village name and tap your place.",
        "search_placeholder": "Type a place name…",
        "search_no_results": "No place found. Try another spelling or use the guided list below.",
        "search_min_chars": "Type at least 3 letters.",
    },
}

# Alert bands mirror app.py (HIGH_ALERT_PCT / MODERATE_ALERT_PCT). Kept as
# arguments with these defaults so tests pin the current behaviour.
HIGH_ALERT_PCT = 15.0
MODERATE_ALERT_PCT = 5.0

# Latest-clear compositing window (days) and staleness thresholds.
LATEST_CLEAR_WINDOW_DAYS = 20
STALE_MEDIAN_AGE_DAYS = 12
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


def _normalise_place(value: str) -> str:
    """Case/accent-insensitive form for place-name search."""
    decomposed = unicodedata.normalize("NFKD", str(value or ""))
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold().strip()


def search_places(query: str, district_sectors: dict, sector_cells: dict,
                  village_records=(), limit: int = 20) -> list[dict]:
    """Quick place search across district/sector/cell (+ live villages).

    Rwanda reuses place names, so every result carries its full path
    (village, cell, sector, district as applicable) for disambiguation.
    Village records come from the live NISR query in app.py; the full
    village dataset is not bundled. Returns dicts with level, name,
    district, sector, cell, village, village_id and path.
    """
    needle = _normalise_place(query)
    if len(needle) < 3:
        return []
    results: list[dict] = []

    def add(level, name, district, sector=None, cell=None, village=None,
            village_id=None):
        normalised = _normalise_place(name)
        if needle not in normalised:
            return
        rank = 0 if normalised == needle else 1 if normalised.startswith(needle) else 2
        parts = [p for p in (village, cell, sector, district) if p]
        results.append({
            "level": level, "name": name, "district": district,
            "sector": sector, "cell": cell, "village": village,
            "village_id": village_id, "path": " › ".join(parts),
            "_rank": rank,
        })

    for district, sectors in district_sectors.items():
        add("district", district, district)
        for sector in sectors:
            add("sector", sector, district, sector=sector)
            for cell in sector_cells.get(f"{district}|{sector}", []):
                add("cell", cell, district, sector=sector, cell=cell)
    for record in village_records or ():
        add("village", record.get("village", ""), record.get("district", ""),
            sector=record.get("sector"), cell=record.get("cell"),
            village=record.get("village"),
            village_id=record.get("village_id"))
    level_order = {"village": 0, "cell": 1, "sector": 2, "district": 3}
    seen = set()
    unique = []
    for result in sorted(results, key=lambda r: (r["_rank"], level_order[r["level"]], r["path"])):
        key = (result["level"], result["district"], result["sector"],
               result["cell"], result["village"], result["village_id"])
        if key in seen:
            continue
        seen.add(key)
        result = {k: v for k, v in result.items() if k != "_rank"}
        unique.append(result)
        if len(unique) >= limit:
            break
    return unique
