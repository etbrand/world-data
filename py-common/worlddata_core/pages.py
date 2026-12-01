"""What each chart tile shows, for both Python versions: the data, the
figure and the caption for a chart key and the region's countries. The port
of the `specs` lists in r-shiny/R/mod_social.R (the Countries view; the
Regions view comes later)."""

from typing import Callable

import pandas as pd

from . import charts
from .content import CHARTS
from .social import (
    RANKED_EXTREMES,
    binned_latest,
    change_since,
    indicator_caption,
    ranked_latest,
    ranked_note,
    trend_or_spread,
)
from .worldbank import fetch_wb_history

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


def social_chart(key: str, countries: pd.DataFrame) -> dict:
    """Chart `key` of the Social page (a key of CHARTS["social"]) for the
    region's `countries`: {"figure": a Plotly figure, or None when no
    country has data; "caption": the caption's text before the source, or
    None; "empty": a message when there's nothing to show}. Raises ApiError
    if the World Bank can't be reached."""
    history = fetch_wb_history(CHARTS["social"][key]["indicator"])
    result = SOCIAL[key](countries, history)
    if not has_data(result):
        return {"figure": None, "caption": None, "empty": "None of the countries in this region have data for this indicator."}
    caption = indicator_caption(result["shown"], len(countries), result["years"], latest=result["latest"], note=result["note"])
    return {"figure": result["figure"], "caption": caption, "empty": None}
