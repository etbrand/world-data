# Generated copy of py-common/worlddata_core/economic.py: edit that file, then run
# `python scripts/sync_shared.py` from the repository root.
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


def gdp_shares(countries: pd.DataFrame, history: pd.DataFrame) -> pd.DataFrame:
    """Each country's latest GDP and its share of the region's total, largest
    first: name, iso3, year, value, share (0-1). Every country is included:
    small economies are small rectangles in the treemap. Countries' latest
    years can differ by a year or two."""
    from .social import ranked_latest
    from .text import sort_key

    out = ranked_latest(countries, history, max_countries=float("inf"))
    out = out[out["value"] > 0]
    out = out.assign(_key=out["name"].map(sort_key)).sort_values(["value", "_key"], ascending=[False, True], kind="stable")
    out = out.drop(columns="_key").reset_index(drop=True)
    return out.assign(share=out["value"] / out["value"].sum())


def yearly_grid(countries: pd.DataFrame, history: pd.DataFrame, from_year: int = 2005, max_countries: float = float("inf")) -> pd.DataFrame:
    """Yearly values from `from_year` for each country in the region: name,
    year, value, in name order."""
    from .social import region_countries
    from .text import sort_key

    region = region_countries(countries, max_countries)[["name", "iso3"]]
    out = region.merge(history[history["year"] >= from_year], on="iso3")
    out = out.assign(_key=out["name"].map(sort_key)).sort_values(["_key", "year"], kind="stable")
    return out[["name", "year", "value"]].reset_index(drop=True)


def growth_ranking(grid: pd.DataFrame) -> pd.DataFrame:
    """Each country's growth over the years of `grid` (yearly_grid(), with
    yearly growth in %), compounded: `total` (% over its years with data) and
    `annual` (the average yearly rate, in %, that compounds to the same total).
    Ranked by `annual`, smallest first, as countries can be missing years:
    name, first, last (years), years (with data), total, annual."""
    from .text import sort_key

    rows = []
    for name, d in grid.groupby("name", sort=False):
        factor = float((1 + d["value"] / 100).prod())
        n = len(d)
        rows.append(
            {
                "name": name,
                "first": int(d["year"].min()),
                "last": int(d["year"].max()),
                "years": n,
                "total": (factor - 1) * 100,
                "annual": (factor ** (1 / n) - 1) * 100,
            }
        )
    out = pd.DataFrame(rows, columns=["name", "first", "last", "years", "total", "annual"])
    out = out.assign(_key=out["name"].map(sort_key)).sort_values(["annual", "_key"], kind="stable")
    return out.drop(columns="_key").reset_index(drop=True)


def growth_note(n: int, extremes: int = 10) -> str:
    """Caption note for the growth heatmap of `n` countries."""
    ranked = "Ranked by average yearly growth, compounded over each country's years with data"
    if n > 2 * extremes:
        return f"{ranked}; showing the highest and lowest {extremes} of {n}."
    return f"{ranked}."
