# Generated copy of py-common/worlddata_core/about.py: edit that file, then run
# `python scripts/sync_shared.py` from the repository root.
"""The About page's text: its prose from about.md (Markdown) and its
structured parts from content.json's `about`, both copies of the
repository's shared/ files. The R version reads them in r-shiny/R/about.R.
Each app renders the Markdown itself (py-shiny: `ui.markdown()`, Dash:
`dcc.Markdown`)."""

import re
from pathlib import Path

from .content import CONTENT, fill

ABOUT: dict = CONTENT["about"]

_TEXT = (Path(__file__).parent / "about.md").read_text(encoding="utf-8")


def parse_about(text: str) -> dict[str, dict]:
    """about.md's parts, by "# " heading: {"intro": Markdown before the first
    "## ", "items": [{"title", "body"}]}, without HTML comments. As R's
    parse_about()."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    parts: dict[str, dict] = {}
    part = item = None
    lines: list[str] = []

    def flush() -> None:
        body = "\n".join(lines).strip()
        if item is not None:
            parts[part]["items"].append({"title": item, "body": body})
        elif part is not None:
            parts[part]["intro"] = body

    for line in text.splitlines():
        if line.startswith("# ") or line.startswith("## "):
            flush()
            lines = []
            if line.startswith("# "):
                part, item = line[2:].strip(), None
                parts[part] = {"intro": "", "items": []}
            else:
                item = line[3:].strip()
        else:
            lines.append(line)
    flush()
    return parts


def about_text(framework: str) -> dict[str, dict]:
    """about.md's parts (parse_about()), filled in for `framework`."""
    return {
        name: {
            "intro": fill(part["intro"], framework),
            "items": [{"title": i["title"], "body": fill(i["body"], framework)} for i in part["items"]],
        }
        for name, part in parse_about(_TEXT).items()
    }


def about_links(framework: str) -> list[dict]:
    """The link tiles: title, icon, description (filled in) and href."""
    return [{**link, "description": fill(link["description"], framework)} for link in ABOUT["links"]]
