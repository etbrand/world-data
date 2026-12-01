# Generated copy of py-common/worlddata_core/regions.py: edit that file, then run
# `python scripts/sync_shared.py` from the repository root.
"""The World Bank's regional aggregates, for the Regions view of the indicator
pages (shown when the region is World): the port of r-shiny/R/regions.R. The
indicator histories already include them: each region's code (e.g. "EAS")
and "WLD" for the world are rows like any country's."""

from typing import Iterable

import pandas as pd

from .charts import light_dark
from .content import REGION_SHORT_NAMES
from .social import year_span
from .text import sort_key

WORLD_AGGREGATE = "WLD"
WORLD_AGGREGATE_NAME = "World"

# Distinct colors for the seven regions' lines, from Carbon's categorical
# palettes, leaving out blues close to the app's accent and the
# near-black/near-white of the highlighted world (r-shiny/R/plots_social.R)
SERIES_COLORS = [
    light_dark(light, dark)
    for light, dark in zip(
        ["#6929c4", "#1192e8", "#005d5d", "#9f1853", "#fa4d56", "#198038", "#b28600"],
        ["#8a3ffc", "#33b1ff", "#007d79", "#ff7eb6", "#fa4d56", "#6fdc8c", "#d2a106"],
    )
]


def region_aggregates(world: bool = True) -> pd.DataFrame:
    """The aggregates as a countries-like frame (name, iso3, population), so
    the data functions work on them unchanged: the regions by their short
    names, then (with `world`) the world."""
    rows = [{"name": name, "iso3": code, "population": float("nan")} for code, name in REGION_SHORT_NAMES.items()]
    if world:
        rows.append({"name": WORLD_AGGREGATE_NAME, "iso3": WORLD_AGGREGATE, "population": float("nan")})
    return pd.DataFrame(rows, columns=["name", "iso3", "population"])


def region_trends(history: pd.DataFrame) -> dict:
    """Yearly values for each region ("series": name, year, value) and the
    world's ("median": year, value), in the shape of yearly_trends(), so
    trend_chart() can draw them: the world takes the place of the median."""
    series = region_aggregates(world=False)[["name", "iso3"]].merge(history, on="iso3")
    series = series.assign(_key=series["name"].map(sort_key)).sort_values(["_key", "year"])
    series = series[["name", "year", "value"]].reset_index(drop=True)
    world = history[history["iso3"] == WORLD_AGGREGATE].sort_values("year")[["year", "value"]].reset_index(drop=True)
    return {"series": series, "median": world}


def regions_shown(names: Iterable[str]) -> int:
    """The number of regions (not counting the world) among `names`."""
    return len(set(names) - {WORLD_AGGREGATE_NAME})


def region_caption(shown: int, years: Iterable, latest: bool = False, world: bool = True) -> str:
    """A Regions view caption's text before the source, e.g. "World Bank
    estimates for its 7 regions and the world. Each region's most recent value
    (2024)." `shown`: regions in the chart, not counting the world."""
    total = len(REGION_SHORT_NAMES)
    regions = f"its {total} regions" if shown == total else f"{shown} of its {total} regions"
    years = [y for y in years if y is not None and not pd.isna(y)]
    if latest and years:
        when = f" Each region's most recent value ({year_span(years)})."
    elif latest:
        when = " Each region's most recent value."
    else:
        when = f" {year_span(years)}."
    return f"World Bank estimates for {regions}{' and the world' if world else ''}.{when}"
