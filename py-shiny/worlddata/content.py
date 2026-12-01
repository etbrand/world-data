"""Text shared with the other versions of the app: content.json here is a
copy of the repository's shared/content.json (edit that one, then run
`python scripts/sync_shared.py` from the repository root)."""

import json
from pathlib import Path

# This version's framework, for {framework} in the text
FRAMEWORK = "Shiny for Python"

CONTENT = json.loads((Path(__file__).parent / "content.json").read_text(encoding="utf-8"))


def text(value: str) -> str:
    """`value` with its placeholders filled in."""
    return value.replace("{framework}", FRAMEWORK)


APP_TITLE: str = CONTENT["app"]["title"]

# The header's Region select: "World" set apart from the World Bank's
# regions, by code, with the short names that fit the header
WORLD_REGION: str = CONTENT["regions"]["world"]
REGION_CHOICES: dict = {
    WORLD_REGION: WORLD_REGION,
    CONTENT["regions"]["group_label"]: {r["code"]: r["short"] for r in CONTENT["regions"]["list"]},
}

# Each page: route, nav label, icon, and its title and lead
PAGES: list[dict] = [{**page, "title": text(page["title"]), "lead": text(page["lead"])} for page in CONTENT["pages"]]
