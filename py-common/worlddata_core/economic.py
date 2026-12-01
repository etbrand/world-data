"""Data for the Economic indicators page (the port of r-shiny/R/economic.R,
so far what the Social page also uses). Like social.py, each function takes
the region's countries and an indicator's history (iso3, year, value)."""

import pandas as pd


def yearly_spread(countries: pd.DataFrame, history: pd.DataFrame, min_countries: int = 3) -> dict:
    """The spread of yearly values across the region's countries: for each
    year with at least `min_countries` values, the median and the 25th and
    75th percentiles (quartiles rather than the full range, so one country's
    hyperinflation doesn't hide everyone else). Returns {"spread": year, low,
    median, high, n; "countries": how many countries have a value in any of
    those years}."""
    region = countries.loc[countries["iso3"].notna(), ["iso3"]]
    values = region.merge(history, on="iso3")

    by_year = values.groupby("year")["value"]
    counts = by_year.size()
    years = counts[counts >= min_countries].index
    # R's quantile() default (type 7) is pandas' "linear"
    spread = pd.DataFrame(
        {
            "year": years,
            "low": by_year.quantile(0.25).loc[years].to_numpy(),
            "median": by_year.median().loc[years].to_numpy(),
            "high": by_year.quantile(0.75).loc[years].to_numpy(),
            "n": counts.loc[years].to_numpy(),
        }
    )
    return {"spread": spread, "countries": int(values.loc[values["year"].isin(years), "iso3"].nunique())}
