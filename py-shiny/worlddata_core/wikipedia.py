# Generated copy of py-common/worlddata_core/wikipedia.py: edit that file, then run
# `python scripts/sync_shared.py` from the repository root.
"""Wikipedia summaries (intro text) for country profiles and the table's
expandable rows. Wikidata gives each country's English Wikipedia URL, so
there's no guessing article titles from country names. The port of
r-shiny/R/api_wikipedia.R.

Uses the MediaWiki Action API, which returns up to 20 articles' intros per
request, rather than one request per country. Wikipedia text is CC BY-SA, so
the UI links back to each article."""

import re
from typing import Any, Optional, Sequence
from urllib.parse import quote, unquote

import pandas as pd

from . import http
from .cache import api_cache
from .text import none_for_missing

WIKIPEDIA_API_URL = "https://en.wikipedia.org/w/api.php"
WIKIPEDIA_API_NAME = "Wikipedia"

COLUMNS = ["title", "page_title", "extract", "url"]
_BATCH = 20
_MISSING = object()


def wikipedia_title(url: Optional[str]) -> Optional[str]:
    """The article title from a Wikipedia URL, e.g.
    ".../wiki/C%C3%B4te_d%27Ivoire" -> "Côte d'Ivoire"; None if it isn't one."""
    if not isinstance(url, str) or "/wiki/" not in url:
        return None
    return unquote(re.sub(r"^.*/wiki/", "", url)).replace("_", " ")


def _row(title: Optional[str]) -> dict:
    return {"title": title, "page_title": None, "extract": None, "url": None}


def parse_wikipedia_summaries(body: Any, titles: Sequence[str]) -> pd.DataFrame:
    """One row per requested title (in order), following Wikipedia's title
    normalisation and redirects (e.g. "Côte d'Ivoire" -> "Ivory Coast").
    Titles without an article get None."""
    rows = [_row(t) for t in titles]
    query = (body or {}).get("query") or {}
    pages = query.get("pages")
    if not pages:
        return none_for_missing(pd.DataFrame(rows, columns=COLUMNS), COLUMNS)

    # requested title -> final page title
    final = {t: t for t in titles}
    for step in (query.get("normalized") or [], query.get("redirects") or []):
        for m in step:
            for t, current in final.items():
                if current == m["from"]:
                    final[t] = m["to"]

    by_title = {p.get("title"): p for p in pages}
    for row in rows:
        page = by_title.get(final[row["title"]])
        if page is None or page.get("missing") or not page.get("extract"):
            continue
        row["page_title"] = page["title"]
        row["extract"] = page["extract"]
        row["url"] = "https://en.wikipedia.org/wiki/" + quote(page["title"].replace(" ", "_"), safe="/:@!$&'()*+,;=")
    return none_for_missing(pd.DataFrame(rows, columns=COLUMNS), COLUMNS)


def _request(titles: Sequence[str]) -> Any:
    return http.perform_json(
        WIKIPEDIA_API_URL,
        WIKIPEDIA_API_NAME,
        params={
            "action": "query",
            "format": "json",
            "formatversion": 2,
            "redirects": 1,
            "prop": "extracts",
            # Plain-text intro, cut to a few sentences
            "exintro": 1,
            "explaintext": 1,
            "exsentences": 3,
            "exlimit": _BATCH,
            "titles": "|".join(titles),
        },
        headers={"User-Agent": http.WIKIMEDIA_USER_AGENT},
    )


def fetch_wikipedia_summaries(titles: Sequence[Optional[str]]) -> pd.DataFrame:
    """Summaries for `titles` (None allowed), one row each in the same order:
    title, page_title, extract, url. Each title is cached on its own, so
    another region or a re-render only fetches what isn't cached yet, 20
    titles per request."""
    wanted = list(dict.fromkeys(t for t in titles if t))
    key = lambda t: f"wikipedia {t}"  # noqa: E731
    missing = [t for t in wanted if api_cache.get(key(t), _MISSING) is _MISSING]

    for i in range(0, len(missing), _BATCH):
        batch = missing[i : i + _BATCH]
        summaries = parse_wikipedia_summaries(_request(batch), batch)
        for record in summaries.to_dict("records"):
            api_cache.set(key(record["title"]), record)

    rows = []
    for t in titles:
        cached_row = api_cache.get(key(t), _MISSING) if t else _MISSING
        rows.append(dict(cached_row) if cached_row is not _MISSING else _row(t))
    return none_for_missing(pd.DataFrame(rows, columns=COLUMNS), COLUMNS)
