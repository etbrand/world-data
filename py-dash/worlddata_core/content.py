# Generated copy of py-common/worlddata_core/content.py: edit that file, then run
# `python scripts/sync_shared.py` from the repository root.
"""The app's text and settings, shared with the R version: content.json is a
copy of the repository's shared/content.json (edit that one, then run
`python scripts/sync_shared.py` from the repository root). The R version
reads it in r-shiny/R/aaa_content.R."""

import json
from pathlib import Path
from typing import Any


def _drop_comments(x: Any) -> Any:
    """`x` without its "_comment" (or any "_"-prefixed) keys, at any depth:
    notes for whoever edits the file, which the app never shows."""
    if isinstance(x, dict):
        return {k: _drop_comments(v) for k, v in x.items() if not k.startswith("_")}
    if isinstance(x, list):
        return [_drop_comments(v) for v in x]
    return x


CONTENT: dict = _drop_comments(json.loads((Path(__file__).parent / "content.json").read_text(encoding="utf-8")))

APP_TITLE: str = CONTENT["app"]["title"]

# The Region select's value for every country (no region filter)
WORLD_REGION: str = CONTENT["regions"]["world"]
# World Bank regions' full names and short names (for the header), by code.
# The codes are also those of the World Bank's regional aggregates.
WB_REGIONS: dict[str, str] = {r["code"]: r["name"] for r in CONTENT["regions"]["list"]}
REGION_SHORT_NAMES: dict[str, str] = {r["code"]: r["short"] for r in CONTENT["regions"]["list"]}
REGION_GROUP_LABEL: str = CONTENT["regions"]["group_label"]

# World Bank indicators, by key: id, label, log and, for some, scatter=False
INDICATORS: dict[str, dict] = CONTENT["indicators"]

# Common English names by ISO3 code, for economies with formal World Bank names
COUNTRY_NAMES: dict[str, str] = CONTENT["country_names"]

# Each chart tile's indicator, title, question and icon, by page and chart key
CHARTS: dict[str, dict] = CONTENT["charts"]


def fill(text: str, framework: str) -> str:
    """`text` with its placeholders filled in for `framework`."""
    return text.replace("{framework}", framework)


def pages(framework: str) -> list[dict]:
    """Each page: route, nav label, icon, title and lead, with placeholders
    filled in for `framework` ("Shiny for Python", "Dash")."""
    return [{**page, "title": fill(page["title"], framework), "lead": fill(page["lead"], framework)} for page in CONTENT["pages"]]
