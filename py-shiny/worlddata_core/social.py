# Generated copy of py-common/worlddata_core/social.py: edit that file, then run
# `python scripts/sync_shared.py` from the repository root.
"""Data for the Social indicators page (the port of r-shiny/R/social.R, so
far what the life expectancy chart needs). Each function takes the region's
countries (from fetch_data(): name, iso3, population) and an indicator's
history from fetch_wb_history() (iso3, year, value)."""

import pandas as pd

from .text import sort_key

# Most countries a per-country chart shows when it's capped to the most
# populous (for the whole world)
SOCIAL_MAX_COUNTRIES = 60

# How many countries a ranked chart shows at each end (highest and lowest)
# when a region has more than twice as many
RANKED_EXTREMES = 10


def region_countries(countries: pd.DataFrame, max_countries: float = SOCIAL_MAX_COUNTRIES) -> pd.DataFrame:
    """Countries with a code: name, iso3, population, keeping the
    `max_countries` most populous."""
    out = countries.loc[countries["iso3"].notna(), ["name", "iso3", "population"]]
    if len(out) > max_countries:
        out = out.assign(_key=out["name"].map(sort_key)).sort_values(["population", "_key"], ascending=[False, True])
        out = out.drop(columns="_key").head(int(max_countries))
    return out


def latest_values(history: pd.DataFrame) -> pd.DataFrame:
    """Each country's most recent value: iso3, year, value."""
    return history.sort_values(["iso3", "year"], ascending=[True, False]).drop_duplicates("iso3")


def ranked_latest(countries: pd.DataFrame, history: pd.DataFrame, max_countries: float = SOCIAL_MAX_COUNTRIES) -> pd.DataFrame:
    """Latest value per country in the region, smallest first (a category
    axis draws the first row at the bottom, so the largest is on top): name,
    iso3, year, value."""
    out = region_countries(countries, max_countries).merge(latest_values(history), on="iso3")
    out = out.assign(_key=out["name"].map(sort_key)).sort_values(["value", "_key"], kind="stable")
    return out[["name", "iso3", "year", "value"]].reset_index(drop=True)


def ranked_note(n: int, median: str = "the median", extremes: int = RANKED_EXTREMES) -> str:
    """Caption note for a ranked chart of `n` countries with a dashed line at
    `median`, saying when only the highest and lowest are shown."""
    if n > 2 * extremes:
        return f"Showing the highest and lowest {extremes}; the dashed line is {median} of all {n}."
    return f"The dashed line is {median}."


def year_span(years) -> str:
    """"2021–2024", or "2024" when every year is the same."""
    years = [int(y) for y in years if y is not None and not pd.isna(y)]
    lo, hi = min(years), max(years)
    return str(lo) if lo == hi else f"{lo}–{hi}"


def indicator_caption(shown: int, total: int, years, latest: bool = False, note: str | None = None) -> str:
    """A chart caption's text before the source, e.g. "48 of 52 countries and
    territories have data. Each country's most recent value (2021–2024)."
    `note`: an optional sentence about how to read the chart. (R's
    indicator_caption() without the cap to the most populous, which no chart
    uses any more.)"""
    coverage = f"{shown} of {total} countries and territories have data."
    years = list(years)
    if latest and years:
        when = f" Each country's most recent value ({year_span(years)})."
    elif latest:
        when = " Each country's most recent value."
    else:
        when = f" {year_span(years)}."
    return coverage + when + (f" {note}" if note else "")


def change_since(
    countries: pd.DataFrame,
    history: pd.DataFrame,
    from_year: int = 2000,
    window: int = 5,
    min_end_year: int = 2015,
    max_countries: float = SOCIAL_MAX_COUNTRIES,
) -> pd.DataFrame:
    """Change per country between `from_year` (or the first year with a
    value up to `from_year + window`, as many countries miss a year here and
    there) and its latest value, if that's from `min_end_year` or later (North
    Korea's latest internet figure is from 2004, which isn't "now"). Sorted by
    the latest value, smallest first: name, iso3, start_year, start,
    end_year, end."""
    early = history[(history["year"] >= from_year) & (history["year"] <= from_year + window)]
    early = early.sort_values(["iso3", "year"]).drop_duplicates("iso3")
    early = early.rename(columns={"year": "start_year", "value": "start"})
    late = latest_values(history).rename(columns={"year": "end_year", "value": "end"})

    out = region_countries(countries, max_countries).merge(early, on="iso3").merge(late, on="iso3")
    out = out[(out["end_year"] > out["start_year"]) & (out["end_year"] >= min_end_year)]
    out = out.assign(_key=out["name"].map(sort_key)).sort_values(["end", "_key"], kind="stable")
    return out[["name", "iso3", "start_year", "start", "end_year", "end"]].reset_index(drop=True)


def _format_vector(xs: list[float]) -> list[str]:
    """Numbers as R's format() shows a vector: every one with the decimals the
    most precise needs (1, 1.5 -> "1.0", "1.5"), up to 6."""
    decimals = 0
    for x in xs:
        while decimals < 6 and abs(round(x, decimals) - x) > 1e-9:
            decimals += 1
    return [f"{x:.{decimals}f}" for x in xs]


def binned_latest(countries: pd.DataFrame, history: pd.DataFrame, width: float = 0.5) -> pd.DataFrame:
    """Countries' latest values grouped into bins of `width` (e.g. 0.5 births
    per woman): a row per bin from the lowest to the highest occupied bin,
    with empty bins kept so the shape of the distribution shows. Columns:
    from, to, label, count, countries (names, comma-separated, sorted)."""
    # Every country: a histogram shows the whole distribution
    latest = ranked_latest(countries, history, max_countries=float("inf"))
    columns = ["from", "to", "label", "count", "countries"]
    if latest.empty:
        return pd.DataFrame(columns=columns)

    lower = (latest["value"] // width) * width
    n = int(round((lower.max() - lower.min()) / width)) + 1
    breaks = [lower.min() + i * width for i in range(n)]
    froms, tos = _format_vector(breaks), _format_vector([b + width for b in breaks])
    rows = []
    for b, label_from, label_to in zip(breaks, froms, tos):
        inside = (lower - b).abs() < width / 1e6
        names = sorted(latest.loc[inside, "name"], key=sort_key)
        rows.append(
            {
                "from": b,
                "to": b + width,
                "label": f"{label_from}–{label_to}",
                "count": int(inside.sum()),
                "countries": ", ".join(names),
            }
        )
    return pd.DataFrame(rows, columns=columns)


# Most countries a trend chart draws one line each for. With more, the lines
# become an unreadable mass, so the chart shows the spread instead.
TREND_MAX_LINES = 10


def yearly_trends(countries: pd.DataFrame, history: pd.DataFrame, min_countries: int = 3) -> dict:
    """Yearly values for each country in the region ("series": name, year,
    value) and the median across those countries each year ("median": year,
    value), for years where at least `min_countries` have a value."""
    region = countries.loc[countries["iso3"].notna(), ["name", "iso3"]]
    series = region.merge(history, on="iso3")
    series = series.assign(_key=series["name"].map(sort_key)).sort_values(["_key", "year"])
    series = series[["name", "year", "value"]].reset_index(drop=True)

    by_year = series.groupby("year")["value"]
    counts = by_year.size()
    years = counts[counts >= min_countries].index
    median = by_year.median().loc[years].reset_index()
    return {"series": series, "median": median[["year", "value"]]}


def trend_or_spread(countries: pd.DataFrame, history: pd.DataFrame, max_lines: int = TREND_MAX_LINES) -> dict:
    """Yearly values in whichever form reads best: one line per country for a
    region with few countries ({"kind": "lines", "trends": yearly_trends()}),
    or the median and middle half of countries each year ({"kind": "band",
    "spread": yearly_spread()})."""
    from .economic import yearly_spread

    trends = yearly_trends(countries, history)
    if trends["series"]["name"].nunique() <= max_lines:
        return {"kind": "lines", "trends": trends}
    return {"kind": "band", "spread": yearly_spread(countries, history)}
