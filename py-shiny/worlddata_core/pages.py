# Generated copy of py-common/worlddata_core/pages.py: edit that file, then run
# `python scripts/sync_shared.py` from the repository root.
"""What each chart tile shows, for both Python versions: the data, the
figure and the caption for a chart key and the region's countries. The port
of the `specs` lists in r-shiny/R/mod_social.R and mod_economic.R, and the
Comparisons page (the Countries view; the
Regions view comes later)."""

from typing import Callable

import pandas as pd

from . import charts, charts_compare, charts_economic, economic
from .content import CHARTS, CONTENT, INDICATORS, REGION_SHORT_NAMES
from .errors import ApiError
from .regions import SERIES_COLORS, WORLD_AGGREGATE, WORLD_AGGREGATE_NAME, region_aggregates, region_caption, region_trends, regions_shown
from .social import (
    RANKED_EXTREMES,
    binned_latest,
    change_since,
    indicator_caption,
    ranked_latest,
    ranked_note,
    trend_or_spread,
    year_span,
)
from .worldbank import fetch_wb_history, fetch_wb_indicator, has_both, indicator_scatter_data, values_by_iso3

# The Countries/Regions switcher's text
VIEW: dict = CONTENT["view"]

ALL = float("inf")


def _life(countries: pd.DataFrame, history: pd.DataFrame) -> dict:
    # Every country, ranked; with many, the highest and lowest 10, with the
    # median of them all
    d = ranked_latest(countries, history, max_countries=ALL)
    figure = charts.lollipop_chart(d, "Years", digits=1, extremes=RANKED_EXTREMES, median=float(d["value"].median()))
    return {"figure": figure, "shown": len(d), "years": d["year"], "latest": True, "note": ranked_note(len(d))}


def _internet(countries: pd.DataFrame, history: pd.DataFrame) -> dict:
    # Every country, ranked by its latest value; with many, the highest and
    # lowest 10, with the median latest value of them all
    d = change_since(countries, history, max_countries=ALL)
    figure = charts.dumbbell_chart(d, "% of population", digits=0, extremes=RANKED_EXTREMES, median=float(d["end"].median()))
    years = pd.concat([d["start_year"], d["end_year"]])
    return {"figure": figure, "shown": len(d), "years": years, "latest": False, "note": ranked_note(len(d), median="the median latest value")}


def _fertility(countries: pd.DataFrame, history: pd.DataFrame) -> dict:
    bins = binned_latest(countries, history, width=0.5)
    return {"figure": charts.histogram_chart(bins, "Births per woman"), "shown": int(bins["count"].sum()), "years": [], "latest": True, "note": None}


def _urban(countries: pd.DataFrame, history: pd.DataFrame) -> dict:
    # A line per country for a few countries; with more, the median and the
    # middle half of countries
    d = trend_or_spread(countries, history)
    if d["kind"] == "lines":
        trends = d["trends"]
        return {
            "figure": charts.trend_chart(trends, "% of population", digits=1),
            "shown": trends["series"]["name"].nunique(),
            "years": trends["series"]["year"],
            "latest": False,
            "note": "Each grey line is a country; blue is the regional median.",
        }
    spread = d["spread"]
    return {
        "figure": charts.spread_band_chart(spread["spread"], "% of population", digits=1),
        "shown": spread["countries"],
        "years": spread["spread"]["year"],
        "latest": False,
        "note": "The line is the median country; the band covers the middle half of countries.",
    }


SOCIAL: dict[str, Callable[[pd.DataFrame, pd.DataFrame], dict]] = {
    "life": _life,
    "internet": _internet,
    "fertility": _fertility,
    "urban": _urban,
}


def has_data(result: dict) -> bool:
    return result["shown"] > 0


# Economic indicators (r-shiny/R/mod_economic.R) ---------------------------------


def _gdp(countries: pd.DataFrame, history: pd.DataFrame) -> dict:
    d = economic.gdp_shares(countries, history)
    return {"figure": charts_economic.gdp_treemap(d), "shown": len(d), "years": d["year"], "latest": True, "note": None}


def _inflation(countries: pd.DataFrame, history: pd.DataFrame) -> dict:
    d = economic.yearly_spread(countries, history)
    figure = charts.spread_band_chart(d["spread"], "% per year", digits=1)
    return {"figure": figure, "shown": d["countries"], "years": d["spread"]["year"], "latest": False, "note": None}


def _growth(countries: pd.DataFrame, history: pd.DataFrame) -> dict:
    # Every country, ranked by its compounded average yearly growth; with many,
    # the fastest and slowest 10
    d = economic.yearly_grid(countries, history, from_year=2005)
    n = d["name"].nunique()
    figure = charts_economic.growth_heatmap(d, "Real GDP growth", extremes=RANKED_EXTREMES)
    return {"figure": figure, "shown": n, "years": d["year"], "latest": False, "note": economic.growth_note(n)}


def _unemployment(countries: pd.DataFrame, history: pd.DataFrame) -> dict:
    # Every country, ranked; with many, the highest and lowest 10, with the
    # median of them all
    d = ranked_latest(countries, history, max_countries=ALL)
    figure = charts_economic.ranked_bar_chart(d, "% of labor force", digits=1, extremes=RANKED_EXTREMES, median=float(d["value"].median()))
    return {"figure": figure, "shown": len(d), "years": d["year"], "latest": True, "note": ranked_note(len(d))}


ECONOMIC: dict[str, Callable[[pd.DataFrame, pd.DataFrame], dict]] = {
    "gdp": _gdp,
    "inflation": _inflation,
    "growth": _growth,
    "unemployment": _unemployment,
}

PAGES = {"social": SOCIAL, "economic": ECONOMIC}


# The Regions view (the `regions` entries of R's specs) ----------------------------
#
# Each takes the regional aggregates (regions.region_aggregates()) and gives
# the figure, how many regions it shows (not counting the world), their years,
# whether those are latest values, and whether the world is in the chart.

WORLD = [WORLD_AGGREGATE_NAME]


def _ranked_regions(chart: Callable[[pd.DataFrame], dict]) -> Callable[[pd.DataFrame, pd.DataFrame], dict]:
    """A ranked chart of each region's latest value, the world highlighted."""

    def spec(rs: pd.DataFrame, history: pd.DataFrame) -> dict:
        d = ranked_latest(rs, history)
        return {"figure": chart(d), "shown": regions_shown(d["name"]), "years": d["year"], "latest": True, "world": True}

    return spec


def _trend_regions(label: str) -> Callable[[pd.DataFrame, pd.DataFrame], dict]:
    """A line per region and one for the world."""

    def spec(rs: pd.DataFrame, history: pd.DataFrame) -> dict:
        d = region_trends(history)
        figure = charts.trend_chart(d, label, digits=1, reference=WORLD_AGGREGATE_NAME, colors=SERIES_COLORS)
        years = pd.concat([d["series"]["year"], d["median"]["year"]])
        return {"figure": figure, "shown": regions_shown(d["series"]["name"]), "years": years, "latest": False, "world": True}

    return spec


def _internet_regions(rs: pd.DataFrame, history: pd.DataFrame) -> dict:
    d = change_since(rs, history)
    figure = charts.dumbbell_chart(d, "% of population", digits=0, highlight=WORLD)
    years = pd.concat([d["start_year"], d["end_year"]])
    return {"figure": figure, "shown": regions_shown(d["name"]), "years": years, "latest": False, "world": True}


def _gdp_regions(rs: pd.DataFrame, history: pd.DataFrame) -> dict:
    # The treemap splits the world's GDP between the regions: not the world
    d = economic.gdp_shares(rs[rs["iso3"] != WORLD_AGGREGATE], history)
    figure = charts_economic.gdp_treemap(d, share_of="the world")
    return {"figure": figure, "shown": regions_shown(d["name"]), "years": d["year"], "latest": True, "world": False}


def _growth_regions(rs: pd.DataFrame, history: pd.DataFrame) -> dict:
    d = economic.yearly_grid(rs, history, from_year=2005)
    figure = charts_economic.growth_heatmap(d, "Real GDP growth", highlight=WORLD_AGGREGATE_NAME)
    return {"figure": figure, "shown": regions_shown(d["name"]), "years": d["year"], "latest": False, "world": True}


REGIONS = {
    "social": {
        "life": _ranked_regions(lambda d: charts.lollipop_chart(d, "Years", digits=1, highlight=WORLD)),
        "internet": _internet_regions,
        # A histogram of seven values says little, so fertility is ranked
        "fertility": _ranked_regions(lambda d: charts.lollipop_chart(d, "Births per woman", digits=1, highlight=WORLD)),
        "urban": _trend_regions("% of population"),
    },
    "economic": {
        "gdp": _gdp_regions,
        # A spread across seven regions says little: a line per region instead
        "inflation": _trend_regions("% per year"),
        "growth": _growth_regions,
        "unemployment": _ranked_regions(
            lambda d: charts_economic.ranked_bar_chart(d, "% of labor force", digits=1, highlight=WORLD)
        ),
    },
}


def page_chart(page: str, key: str, countries: pd.DataFrame, view: str = "countries") -> dict:
    """Chart `key` of `page` ("social" or "economic", a key of CHARTS) for the
    region's `countries`, or with view="regions", for the World Bank's
    regions: {"figure": a Plotly figure, or None when there's no data;
    "caption": the caption's text before the source, or None; "empty": a
    message when there's nothing to show}. Raises ApiError if the World Bank
    can't be reached."""
    history = fetch_wb_history(CHARTS[page][key]["indicator"])
    if view == "regions":
        result = REGIONS[page][key](region_aggregates(), history)
        if result["shown"] == 0:
            return {"figure": None, "caption": None, "empty": VIEW["no_data"]}
        caption = region_caption(result["shown"], result["years"], latest=result["latest"], world=result["world"])
        return {"figure": result["figure"], "caption": caption, "empty": None}
    result = PAGES[page][key](countries, history)
    if not has_data(result):
        return {"figure": None, "caption": None, "empty": "None of the countries in this region have data for this indicator."}
    caption = indicator_caption(result["shown"], len(countries), result["years"], latest=result["latest"], note=result["note"])
    return {"figure": result["figure"], "caption": caption, "empty": None}


def social_chart(key: str, countries: pd.DataFrame) -> dict:
    """page_chart() for the Social page."""
    return page_chart("social", key, countries)


# Comparisons (r-shiny/R/mod_indicators.R) ----------------------------------------

COMPARE: dict = CONTENT["compare"]


def same_indicator_message(key: str) -> str:
    """The warning's text when both axes show indicator `key`."""
    return COMPARE["same_message"].replace("{indicator}", INDICATORS[key]["label"])


def region_bubbles() -> pd.DataFrame:
    """The World Bank's seven regions as bubbles (name, iso3, population),
    sized by the World Bank's population of each (without the world, whose
    bubble would dwarf them). If that request fails, all the smallest size."""
    regions = region_aggregates(world=False)
    try:
        regions["population"] = regions["iso3"].map(values_by_iso3(fetch_wb_indicator("population")))
    except ApiError:
        pass
    return regions


def comparison(countries: pd.DataFrame, x_key: str, y_key: str, view: str = "countries") -> dict:
    """The bubble chart of indicators `x_key` and `y_key` (keys of INDICATORS)
    for the region's `countries`, or with view="regions", for the World
    Bank's seven regions (named on the chart): {"figure", "caption", "empty"}
    as for page_chart(). Raises ApiError if the World Bank can't be
    reached."""
    by_region = view == "regions"
    bubbles = region_bubbles() if by_region else countries
    data = indicator_scatter_data(bubbles, fetch_wb_indicator(x_key), fetch_wb_indicator(y_key))
    both = data[has_both(data)]
    if both.empty:
        return {"figure": None, "caption": None, "empty": VIEW["compare_no_data"] if by_region else COMPARE["no_data"]}
    years = year_span(pd.concat([both["x_year"], both["y_year"]]))
    if by_region:
        total = len(REGION_SHORT_NAMES)
        regions = f"all {total} of its regions" if len(both) == total else f"{len(both)} of its {total} regions"
        caption = (
            f"World Bank estimates for {regions} with figures for both indicators. "
            f"Bubble size shows population. Each region's most recent value is used ({years})."
        )
    else:
        caption = (
            f"{len(both)} of {len(countries)} countries and territories have data for both indicators. "
            f"Bubble size shows population. Each country's most recent value is used ({years})."
        )
    figure = charts_compare.indicator_scatter_chart(data, x_key, y_key, labels=by_region)
    return {"figure": figure, "caption": caption, "empty": None}
