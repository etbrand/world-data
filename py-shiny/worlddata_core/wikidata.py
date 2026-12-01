# Generated copy of py-common/worlddata_core/wikidata.py: edit that file, then run
# `python scripts/sync_shared.py` from the repository root.
"""Wikidata (https://www.wikidata.org): the details the World Bank doesn't
have, i.e. each country's official languages, flag and English Wikipedia
article. One SPARQL query covers every country, matched by ISO3 code. No key
needed. The port of r-shiny/R/api_wikidata.R."""

import re
from typing import Any, Iterable, Optional

import pandas as pd

from . import http

WIKIDATA_SPARQL_URL = "https://query.wikidata.org/sparql"
WIKIDATA_API_NAME = "Wikidata"

COLUMNS = ["iso3", "wikipedia", "flag", "languages"]

_ISO3 = re.compile(r"^[A-Z]{3}$")


def wikidata_countries_query(iso3: Iterable[Optional[str]]) -> str:
    """SPARQL query for the countries with ISO3 codes `iso3`. Countries that
    no longer exist (P576, "dissolved") are left out, as some reuse codes.
      P298: ISO 3166-1 alpha-3 code   P41: flag image   P37: official language"""
    # Codes go into the query text, so only allow real codes
    codes = list(dict.fromkeys(c for c in iso3 if isinstance(c, str) and _ISO3.match(c)))
    values = " ".join(f'"{c}"' for c in codes)
    return f"""SELECT ?item ?iso3 ?article ?flag (GROUP_CONCAT(DISTINCT ?language; separator="|") AS ?languages)
WHERE {{
  VALUES ?iso3 {{ {values} }}
  ?item wdt:P298 ?iso3 .
  FILTER NOT EXISTS {{ ?item wdt:P576 ?dissolved }}
  OPTIONAL {{ ?item wdt:P41 ?flag }}
  OPTIONAL {{ ?article schema:about ?item ; schema:isPartOf <https://en.wikipedia.org/> }}
  OPTIONAL {{
    ?item wdt:P37 ?official .
    ?official rdfs:label ?language .
    FILTER(LANG(?language) = "en")
  }}
}}
GROUP BY ?item ?iso3 ?article ?flag"""


def empty_wikidata_countries() -> pd.DataFrame:
    return pd.DataFrame({c: pd.Series(dtype="object") for c in COLUMNS})


def fetch_wikidata_countries(iso3: Iterable[Optional[str]]) -> pd.DataFrame:
    """Languages, flag and Wikipedia URL for each of `iso3`: iso3, wikipedia,
    flag, languages. Countries Wikidata doesn't know are missing. The query
    can take tens of seconds, so callers should cache the result."""
    body = http.perform_json(
        WIKIDATA_SPARQL_URL,
        WIKIDATA_API_NAME,
        # POST: the list of codes makes the query too long for a URL
        method="POST",
        data={"query": wikidata_countries_query(iso3)},
        headers={"Accept": "application/sparql-results+json", "User-Agent": http.WIKIMEDIA_USER_AGENT},
        timeout=90,
    )
    return parse_wikidata_countries(body)


def format_languages(x: Optional[str]) -> Optional[str]:
    """"Spanish|Aymara" -> "Aymara, Spanish"; None when there are none."""
    languages = sorted({lang for lang in (x or "").split("|") if lang})
    return ", ".join(languages) if languages else None


def flag_thumbnail_url(url: Optional[str], width: int = 160) -> Optional[str]:
    """A flag as a 160px-wide PNG: Wikidata links each flag's SVG on
    Wikimedia Commons, whose Special:FilePath redirects to a thumbnail of any
    width. Plenty for a table icon and the profile."""
    if not url:
        return None
    return re.sub(r"^http://", "https://", url) + f"?width={width}"


def parse_wikidata_countries(body: Any) -> pd.DataFrame:
    """SPARQL JSON results -> one row per country. A country can come back
    more than once: with two flags, or when two items share a code (e.g.
    "State of Palestine" and "Palestinian territories"). Keep the item with
    the lowest Q-number, Wikidata's oldest and usually main item, and its
    first flag."""
    rows = ((body or {}).get("results") or {}).get("bindings") or []
    if not rows:
        return empty_wikidata_countries()

    def value(row: dict, field: str) -> Optional[str]:
        return row[field]["value"] if field in row else None

    out = pd.DataFrame(
        {
            "item": [int(re.sub(r"^.*/Q", "", value(r, "item"))) for r in rows],
            "iso3": [value(r, "iso3") for r in rows],
            "wikipedia": [value(r, "article") for r in rows],
            "flag": [flag_thumbnail_url(value(r, "flag")) for r in rows],
            "languages": [format_languages(value(r, "languages")) for r in rows],
        }
    )
    out = out.sort_values(["iso3", "item"], kind="stable").drop_duplicates("iso3")
    return out[COLUMNS].reset_index(drop=True)
