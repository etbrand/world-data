# Generated copy of py-common/worlddata_core/countries.py: edit that file, then run
# `python scripts/sync_shared.py` from the repository root.
"""The app's list of countries: the World Bank's 217 economies, with their
region, capital, population, area and Gini index from the World Bank, and
languages, flag and Wikipedia article from Wikidata. The port of
r-shiny/R/api_countries.R."""

from typing import Any

import pandas as pd

from . import http
from .cache import cached_daily
from .content import COUNTRY_NAMES, WB_REGIONS, WORLD_REGION
from .errors import ApiError, as_api_error
from .text import none_for_missing, sort_by_name
from .wikidata import empty_wikidata_countries, fetch_wikidata_countries
from .worldbank import WB_UNREADABLE_MESSAGE, WORLDBANK_API_NAME, WORLDBANK_API_URL, WORLDBANK_TIMEOUT, check_wb_body, fetch_wb_indicator, values_by_iso3

COLUMNS = ["name", "region", "region_id", "iso3", "wikipedia", "flag", "capital", "population", "area", "languages", "gini"]


def fetch_data(region: str) -> pd.DataFrame:
    """Countries in `region` (a code of WB_REGIONS), or every country for
    WORLD_REGION. Every region is filtered from one copy of the whole list, so
    changing region makes no requests."""
    countries = fetch_all_countries()
    if region == WORLD_REGION:
        return countries
    return countries[countries["region_id"] == region].reset_index(drop=True)


def fetch_all_countries() -> pd.DataFrame:
    """Every country, in name order, with COLUMNS. Both parts are kept on disk
    for a day (see cached_daily()). If Wikidata fails and there's no copy yet,
    countries come without languages, flags or Wikipedia links, and Wikidata is
    tried again next time."""
    countries = cached_daily("worldbank countries", fetch_wb_countries)
    try:
        details = cached_daily("wikidata countries", lambda: fetch_wikidata_countries(countries["iso3"]))
    except ApiError:
        details = empty_wikidata_countries()
    return join_country_details(countries, details)


def join_country_details(countries: pd.DataFrame, details: pd.DataFrame) -> pd.DataFrame:
    """Adds Wikidata's details (from fetch_wikidata_countries()) to the World
    Bank's countries, keeping their order."""
    out = countries.merge(details, on="iso3", how="left")
    return none_for_missing(out, ["wikipedia", "flag", "languages", "capital"])[COLUMNS]


def fetch_wb_countries() -> pd.DataFrame:
    """The World Bank's economies, with their latest population, area and Gini
    coefficient. All ~300 entries, aggregates included, fit on one page."""
    body = http.perform_json(
        f"{WORLDBANK_API_URL}/country",
        WORLDBANK_API_NAME,
        params={"format": "json", "per_page": 1000},
        timeout=WORLDBANK_TIMEOUT,
    )
    with as_api_error(WB_UNREADABLE_MESSAGE):
        countries = parse_wb_countries(body)

    for key in ("population", "area", "gini"):
        values = values_by_iso3(fetch_wb_indicator(key))
        countries[key] = countries["iso3"].map(values)
    return countries


def _field(x: Any) -> Any:
    x = (x or "").strip() if isinstance(x, str) or x is None else x
    return x if x else None


def display_name(iso3: str, name: str) -> str:
    """The country's common English name where the World Bank uses a formal
    one ("Korea, Rep." -> "South Korea")."""
    return COUNTRY_NAMES.get(iso3, name)


def parse_wb_countries(body: Any) -> pd.DataFrame:
    """The country list's rows -> name, region, region_id, iso3, capital, in
    name order. Aggregates (regions, income groups, "World") are left out."""
    check_wb_body(body)
    rows = [r for r in body[1] if _field((r.get("region") or {}).get("value")) != "Aggregates"]
    out = pd.DataFrame(
        {
            "iso3": [_field(r.get("id")) for r in rows],
            "name": [_field(r.get("name")) for r in rows],
            "region_id": [_field((r.get("region") or {}).get("id")) for r in rows],
            "capital": [_field(r.get("capitalCity")) for r in rows],
        },
        columns=["iso3", "name", "region_id", "capital"],
        dtype="object",
    )
    out["name"] = [display_name(i, n) for i, n in zip(out["iso3"], out["name"])]
    out["region"] = [WB_REGIONS.get(r) for r in out["region_id"]]
    return sort_by_name(out[["name", "region", "region_id", "iso3", "capital"]])
