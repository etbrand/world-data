# Generated copy of py-common/worlddata_core/glance.py: edit that file, then run
# `python scripts/sync_shared.py` from the repository root.
"""The At a glance page's data, for both Python versions: the four headline
callouts (r-shiny/R/glance.R), the country table's helpers
(r-shiny/R/server.R) and the language counts (r-shiny/R/plots.R)."""

import math
from typing import Any, Iterable, Optional, Union

import pandas as pd

from .content import CONTENT, WB_REGIONS, WORLD_REGION
from .errors import ApiError
from .social import year_span
from .text import sort_key
from .worldbank import values_by_iso3

GLANCE: dict = CONTENT["glance"]

# A country's profile (labels, the facts' names) and its Wikipedia summary's
# text ({name}: the country's name; see wikipedia_text())
PROFILE: dict = CONTENT["profile"]
WIKIPEDIA: dict = CONTENT["wikipedia"]

# The World Bank's aggregate for the whole world
WORLD_AGGREGATE = "WLD"

# Shown for a missing value, as in the table
MISSING_LABEL = "—"

Values = Union[pd.DataFrame, ApiError]


# Callouts ------------------------------------------------------------------------
#
# Each callout is a dict: label (what it is), value (the number as text), unit
# (optional, shown smaller after the value), note (context) and year (the
# data's year(s), or None).


def glance_callouts(region: str, countries: pd.DataFrame, all_countries: pd.DataFrame, gdp: Values, life: Values, population: Values) -> list[dict]:
    """The four callouts for `region` (WORLD_REGION or a region code).
    `countries`: the region's; `all_countries`: every country. `gdp`, `life`,
    `population`: latest values from fetch_wb_indicator() (which include the
    regional aggregates), or the ApiError if that request failed."""
    world = region == WORLD_REGION
    return [
        countries_callout(world, countries, all_countries),
        population_callout(world, countries, all_countries, population),
        economy_callout(world, region, countries, gdp),
        life_callout(world, region, all_countries, life),
    ]


def countries_callout(world: bool, countries: pd.DataFrame, all_countries: pd.DataFrame) -> dict:
    return {
        "label": GLANCE["callouts"]["countries"],
        "value": f"{len(countries):,}",
        "note": f"Across the World Bank's {len(WB_REGIONS)} regions" if world else f"Of {len(all_countries)} worldwide",
    }


def population_callout(world: bool, countries: pd.DataFrame, all_countries: pd.DataFrame, population: Values) -> dict:
    """Population from the country list (every country has one); its year from
    the population indicator, when that loaded."""
    total = countries["population"].sum(skipna=True)
    largest = largest_name(countries, countries["population"])
    share = total / all_countries["population"].sum(skipna=True)
    value, unit = format_compact(total)
    year = None
    if not isinstance(population, ApiError):
        years = population.loc[population["iso3"].isin(countries["iso3"]), "year"]
        year = year_span(years) if len(years) else None
    return {
        "label": GLANCE["callouts"]["population"],
        "value": value,
        "unit": unit,
        "note": join_notes(None if world else f"{format_share(share)} of the world's people", f"Largest: {largest}" if largest else None),
        "year": year,
    }


def economy_callout(world: bool, region: str, countries: pd.DataFrame, gdp: Values) -> dict:
    """The region's GDP is the World Bank's figure for the region as a whole
    (its aggregate), so countries without a figure are still estimated."""
    label = GLANCE["callouts"]["economy"]
    if isinstance(gdp, ApiError):
        return unavailable_callout(label)
    total = aggregate_value(gdp, WORLD_AGGREGATE if world else region)
    if total is None:
        return unavailable_callout(label)

    world_total = aggregate_value(gdp, WORLD_AGGREGATE)
    values = countries["iso3"].map(values_by_iso3(gdp))
    largest = largest_name(countries, values)
    value, unit = format_compact(total["value"])
    return {
        "label": label,
        "value": f"${value}",
        "unit": unit,
        "note": join_notes(
            f"{format_share(total['value'] / world_total['value'])} of world GDP" if not world and world_total else None,
            f"Largest: {largest}" if largest else None,
        ),
        "year": str(total["year"]),
    }


def life_callout(world: bool, region: str, all_countries: pd.DataFrame, life: Values) -> dict:
    """The World Bank's life expectancy for the region as a whole, weighted by
    population, next to the world's; for the world, the highest country."""
    label = GLANCE["callouts"]["life"]
    if isinstance(life, ApiError):
        return unavailable_callout(label)
    value = aggregate_value(life, WORLD_AGGREGATE if world else region)
    if value is None:
        return unavailable_callout(label)

    if world:
        highest = largest_name(all_countries, all_countries["iso3"].map(values_by_iso3(life)))
        note = f"Highest: {highest}" if highest else None
    else:
        world_value = aggregate_value(life, WORLD_AGGREGATE)
        note = f"World: {world_value['value']:.1f} years" if world_value else None
    return {"label": label, "value": f"{value['value']:.1f}", "unit": "years", "note": note, "year": str(value["year"])}


def unavailable_callout(label: str) -> dict:
    return {"label": label, "value": MISSING_LABEL, "note": "Couldn't load this figure from the World Bank."}


def aggregate_value(values: pd.DataFrame, code: str) -> Optional[dict]:
    """An aggregate's (e.g. "EAS", "WLD") latest value and year, or None."""
    row = values[(values["iso3"] == code) & values["value"].notna()]
    if row.empty:
        return None
    return {"value": float(row["value"].iloc[0]), "year": int(row["year"].iloc[0])}


def largest_name(countries: pd.DataFrame, values: Iterable) -> Optional[str]:
    """The name of the country with the largest of `values` (aligned with
    `countries`), or None when none has a value."""
    values = pd.Series(list(values), dtype="float64")
    if values.empty or values.isna().all():
        return None
    return countries["name"].iloc[int(values.idxmax())]


def _signif(x: float, digits: int = 3) -> float:
    return 0.0 if x == 0 else round(x, digits - 1 - int(math.floor(math.log10(abs(x)))))


def format_compact(x: float) -> tuple[str, Optional[str]]:
    """2.38e9 -> ("2.38", "billion"): three significant figures, so numbers
    stay short enough for a callout (R's format(signif(x, 3)))."""
    for unit, size in (("trillion", 1e12), ("billion", 1e9), ("million", 1e6)):
        if abs(x) >= size:
            return f"{_signif(x / size):g}", unit
    return f"{round(x):,}", None


def format_share(share: float) -> str:
    """0.287 -> "29%"; shares under 1% would round to "0%"."""
    # Python's round(), like R's, rounds halves to even
    return "Under 1%" if share < 0.01 else f"{round(share * 100)}%"


def join_notes(*notes: Optional[str]) -> Optional[str]:
    kept = [n for n in notes if n]
    return " · ".join(kept) if kept else None


# The country table ---------------------------------------------------------------

COLUMN_LABELS: dict[str, str] = GLANCE["columns"]


def table_title(region: str) -> str:
    return "Countries of the world" if region == WORLD_REGION else f"Countries in {WB_REGIONS[region]}"


def table_column_names(selected: Iterable[str]) -> list[str]:
    """The table's columns: the name always first, then the chosen optional
    columns (which may be none) in the picker's order."""
    chosen = set(selected or [])
    return ["name"] + [c for c in GLANCE["column_picker"]["choices"] if c in chosen]


def format_number(x: Any) -> str:
    """1234567 -> "1,234,567"; missing values as MISSING_LABEL."""
    return MISSING_LABEL if x is None or pd.isna(x) else f"{round(x):,}"


def format_missing(x: Any) -> str:
    """Values as text, with missing ones as MISSING_LABEL (not "nan")."""
    return MISSING_LABEL if x is None or (not isinstance(x, str) and pd.isna(x)) else (f"{x:g}" if isinstance(x, float) else str(x))


def country_facts(country: dict) -> list[dict]:
    """Key facts for one country (a row of fetch_data(), as a dict), as
    fact/value rows for the profile. Missing values show as a dash."""
    area = country.get("area")
    facts = {
        "region": format_missing(country.get("region")),
        "capital": format_missing(country.get("capital")),
        "population": format_number(country.get("population")),
        "area": MISSING_LABEL if area is None or pd.isna(area) else f"{format_number(area)} km²",
        "languages": format_missing(country.get("languages")),
        "gini": format_missing(country.get("gini")),
    }
    return [{"fact": PROFILE["facts"][key], "value": value} for key, value in facts.items()]


def wikipedia_message(summary: Optional[dict], name: str) -> Optional[str]:
    """What to say instead of a Wikipedia summary, or None when there is one:
    `summary` is a row of fetch_wikipedia_summaries() as a dict, or None if
    Wikipedia couldn't be reached."""
    if summary is None:
        return WIKIPEDIA["unavailable"]
    if not summary.get("extract"):
        return WIKIPEDIA["missing"].replace("{name}", name)
    return None


# Languages -----------------------------------------------------------------------


def language_counts(countries: pd.DataFrame) -> pd.DataFrame:
    """The number of countries in which each language is official, most common
    first: language, countries. Every listed language counts: Wikidata lists
    them alphabetically, so there's no reliable "primary" language."""
    counts: dict[str, int] = {}
    for langs in countries["languages"].dropna():
        for lang in langs.split(", "):
            counts[lang] = counts.get(lang, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], sort_key(kv[0])))
    return pd.DataFrame(ranked, columns=["language", "countries"])


# Carbon's categorical palettes, light then dark, in their recommended order
# (r-shiny/R/plots.R's plot_colors$categorical)
CATEGORICAL = list(
    zip(
        ["#6929c4", "#1192e8", "#005d5d", "#9f1853", "#fa4d56", "#570408", "#198038",
         "#002d9c", "#ee538b", "#b28600", "#009d9a", "#012749", "#8a3800", "#a56eff"],
        ["#8a3ffc", "#33b1ff", "#007d79", "#ff7eb6", "#fa4d56", "#fff1f1", "#6fdc8c",
         "#4589ff", "#d12771", "#d2a106", "#08bdba", "#bae6ff", "#ba4e00", "#d4bbff"],
    )
)


def language_cloud_words(countries: pd.DataFrame, min_px: int = 14, max_px: int = 64) -> list[dict]:
    """The language word cloud, as words to lay out in a wrapping row: each
    {"language", "countries", "size" (font size in px, by how many countries
    use it), "color" (a CSS light-dark() pair, by its rank, so colors stay
    the same between renders)}. The most used are in the middle: words are
    placed alternately after and before the largest."""
    counts = language_counts(countries)
    if counts.empty:
        return []
    top, bottom = counts["countries"].max(), counts["countries"].min()
    span = max(top - bottom, 1)
    words = []
    for rank, (language, n) in enumerate(zip(counts["language"], counts["countries"])):
        light, dark = CATEGORICAL[rank % len(CATEGORICAL)]
        # A square-root scale, so the few very common languages (English is
        # official in ~60 countries) don't shrink the rest to the minimum
        size = round(min_px + ((n - bottom) / span) ** 0.5 * (max_px - min_px))
        words.append({"language": language, "countries": int(n), "size": size, "color": f"light-dark({light}, {dark})"})
    middle: list[dict] = []
    for i, word in enumerate(words):
        if i % 2:
            middle.insert(0, word)
        else:
            middle.append(word)
    return middle
