# Generated copy of py-common/worlddata_core/worldbank.py: edit that file, then run
# `python scripts/sync_shared.py` from the repository root.
"""World Bank Indicators API (https://datahelpdesk.worldbank.org): yearly
development indicators per country. No key needed. The port of
r-shiny/R/api_worldbank.R.

Each indicator is fetched for all countries at once (one cached request covers
every region) and joined to the country list (countries.py) by ISO3 code. The
responses include the World Bank's aggregates (regions, income groups, "WLD"
for the world), which the joins leave out."""

from datetime import date
from typing import Any, Optional

import pandas as pd

from . import http
from .cache import cached, wb_cache
from .content import INDICATORS
from .errors import ApiError, as_api_error
from .text import sort_by_name

WORLDBANK_API_URL = "https://api.worldbank.org/v2"
WORLDBANK_API_NAME = "the World Bank API"

# Seconds to wait for a response: a request the API hasn't answered recently
# can take tens of seconds (27s seen)
WORLDBANK_TIMEOUT = 60

# For a World Bank response in a shape the app can't read
WB_UNREADABLE_MESSAGE = "The World Bank API sent data the app couldn't read. Try again later."


def indicator_choices() -> dict[str, str]:
    """{key: label} of the indicators the Comparisons page offers."""
    return {key: ind["label"] for key, ind in INDICATORS.items() if ind.get("scatter", True) is not False}


def check_wb_body(body: Any) -> Any:
    """The API answers with HTTP 200 even for errors, as [{message: [...]}];
    data comes as [metadata, rows]. Raises an ApiError for anything but the
    latter, including a body that isn't a list at all."""
    header = body[0] if isinstance(body, list) and body and isinstance(body[0], dict) else None
    if not isinstance(body, list) or len(body) < 2 or header is None or "message" in header:
        detail = None
        message = header.get("message") if header else None
        if isinstance(message, list) and message and isinstance(message[0], dict):
            detail = message[0].get("value")
        raise ApiError("The World Bank API returned an error" + (f": {detail}" if detail else "."))
    return body


def _empty(x: Any) -> bool:
    # Missing values are JSON null (or an empty object or string)
    return x is None or x == {} or x == ""


def parse_wb_indicator(body: Any) -> pd.DataFrame:
    """Rows of an indicator response -> iso3, year, value, leaving out rows
    without a value and aggregates without a code (like "Arab World")."""
    check_wb_body(body)
    rows = body[1] or []
    out = pd.DataFrame(
        {
            "iso3": [("" if _empty(r.get("countryiso3code")) else r["countryiso3code"]) for r in rows],
            "year": [int(r["date"]) for r in rows],
            "value": [(float("nan") if _empty(r.get("value")) else float(r["value"])) for r in rows],
        },
        columns=["iso3", "year", "value"],
    )
    out = out.astype({"iso3": "object", "year": "int64", "value": "float64"})
    out = out[(out["iso3"] != "") & out["value"].notna()]
    return out.reset_index(drop=True)


def _indicator(key: str) -> dict:
    indicator = INDICATORS.get(key)
    if indicator is None:
        raise ApiError(f'Unknown indicator "{key}".')
    return indicator


def _indicator_url(indicator_id: str) -> str:
    return f"{WORLDBANK_API_URL}/country/all/indicator/{indicator_id}"


def fetch_wb_indicator(key: str) -> pd.DataFrame:
    """Most recent available value of indicator `key` (a key of INDICATORS)
    for every country: iso3, year, value."""
    indicator = _indicator(key)

    def request_page(page: int) -> Any:
        # mrnev = most recent non-empty value per country: ~270 countries and
        # aggregates. But for some indicators (GDP) the API ignores it for some
        # aggregates and returns their whole history, ~17,500 rows, so ask
        # for big pages, fetch any further ones, and keep the latest value
        return http.perform_json(
            _indicator_url(indicator["id"]),
            WORLDBANK_API_NAME,
            params={"format": "json", "mrnev": 1, "per_page": 20000, "page": page},
            timeout=WORLDBANK_TIMEOUT,
        )

    def fetch() -> pd.DataFrame:
        with as_api_error(WB_UNREADABLE_MESSAGE):
            first = request_page(1)
            pages = [first] + [request_page(p) for p in range(2, wb_page_count(first) + 1)]
            rows = pd.concat([parse_wb_indicator(b) for b in pages], ignore_index=True)
            latest = rows.sort_values(["iso3", "year"], ascending=[True, False], kind="stable").drop_duplicates("iso3")
            return latest.reset_index(drop=True)

    return cached(f"worldbank {indicator['id']}", fetch, cache=wb_cache)


def values_by_iso3(values: pd.DataFrame) -> pd.Series:
    """An indicator's values (iso3, year, value) as a Series by ISO3 code, for
    looking countries up (`countries["iso3"].map(...)`), keeping each code's
    first row, as R's match() does."""
    return values.drop_duplicates("iso3").set_index("iso3")["value"]


def wb_page_count(body: Any) -> int:
    """Number of pages in a World Bank response, from its metadata."""
    try:
        pages = int(body[0]["pages"])
    except (TypeError, ValueError, KeyError, IndexError):
        return 1
    return pages if pages >= 1 else 1


def fetch_wb_history(key: str, start: int = 2000, end: Optional[int] = None) -> pd.DataFrame:
    """Yearly values of indicator `key` for every country from `start` to
    `end` (this year by default): iso3, year, value (only years with a
    value). About 7,000 rows for 2000-2025, which fit on one page; any further
    pages are fetched too."""
    indicator = _indicator(key)
    end = end if end is not None else date.today().year

    def request_page(page: int) -> Any:
        return http.perform_json(
            _indicator_url(indicator["id"]),
            WORLDBANK_API_NAME,
            params={"format": "json", "date": f"{start}:{end}", "per_page": 20000, "page": page},
            timeout=WORLDBANK_TIMEOUT,
        )

    def fetch() -> pd.DataFrame:
        with as_api_error(WB_UNREADABLE_MESSAGE):
            first = request_page(1)
            pages = [first] + [request_page(p) for p in range(2, wb_page_count(first) + 1)]
            return pd.concat([parse_wb_indicator(b) for b in pages], ignore_index=True)

    return cached(f"worldbank history {indicator['id']} {start} {end}", fetch, cache=wb_cache)


def indicator_scatter_data(countries: pd.DataFrame, x: pd.DataFrame, y: pd.DataFrame) -> pd.DataFrame:
    """Two indicators (iso3, year, value) joined to `countries` (which needs
    name, iso3 and population): name, iso3, population, x_year, x, y_year, y.
    Keeps every country with an ISO3 code, in name order, with NaN where an
    indicator is missing, so the chart's points stay in the same order when
    the indicators change (and can animate to their new places)."""
    out = countries.loc[countries["iso3"].notna(), ["name", "iso3", "population"]]
    out = out.merge(x.rename(columns={"year": "x_year", "value": "x"}), on="iso3", how="left")
    out = out.merge(y.rename(columns={"year": "y_year", "value": "y"}), on="iso3", how="left")
    out = out[["iso3", "name", "population", "x_year", "x", "y_year", "y"]]
    return sort_by_name(out)


def has_both(data: pd.DataFrame) -> pd.Series:
    """Rows with both indicators, i.e. the points that are drawn."""
    return data["x"].notna() & data["y"].notna()
