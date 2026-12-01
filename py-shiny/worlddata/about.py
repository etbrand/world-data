"""The About page, below its heading (the port of r-shiny/R/about.R): link
tiles, "Using the app" (an accordion) and "About the data" (a structured
list of sources and tiles). The text is about.md and content.json's
`about`, read by worlddata_core.about."""

import re

import shiny_carbonite as sc
from htmltools import HTML, Tag, TagList, tags
from shiny import ui

from worlddata_core.about import ABOUT, about_links, about_text

from .content import FRAMEWORK
from .indicators import tile_title

HALF = {"sm": 4, "md": 8, "lg": 8}
THIRD = {"sm": 4, "md": 8, "lg": 5}
# The data tiles' widths, in order: the last one has the most text
TILE_WIDTHS = [THIRD, THIRD, {"sm": 4, "md": 8, "lg": 6}]


def page_tag() -> Tag:
    """The tag under the page's title."""
    return sc.carbon_tag(ABOUT["tag"], type="blue")


def about_markdown(text: str, class_: str | None = None) -> Tag:
    """Markdown as HTML, in a div that spaces its paragraphs and lists
    (.about-text in styles.css). Every link opens in a new tab."""
    html = re.sub(r"<a href=", '<a target="_blank" rel="noopener noreferrer" href=', str(ui.markdown(text)))
    return tags.div(HTML(html), class_=" ".join(filter(None, ["about-text", class_])))


def page_section(*columns: Tag) -> Tag:
    """A section of a page: columns in their own grid, spaced from what's
    above (r-shiny/R/utils.R's page_section())."""
    return tags.div(sc.carbon_grid(*columns), class_="page-section")


def section_heading(text: str) -> Tag:
    return tags.h2(text, class_="section-heading cds--type-heading-05")


def external_link(text: str, href: str) -> Tag:
    return tags.a(text, href=href, target="_blank", rel="noopener noreferrer")


def link_tile(link: dict) -> Tag:
    """A clickable tile linking to an external site."""
    return sc.carbon_tile(
        tile_title(link["title"], link["icon"]),
        tags.p(link["description"]),
        tags.p(
            tags.span(link["href"].removeprefix("https://")),
            sc.carbon_icon("launch", title=ABOUT["new_tab"]),
            class_="about-tile-link with-icon",
        ),
        href=link["href"],
        target="_blank",
        rel="noopener noreferrer",
        class_="about-tile",
    )


def about_ui() -> TagList:
    sections = ABOUT["sections"]
    text = about_text(FRAMEWORK)
    usage, data = text[sections["usage"]], text[sections["data"]]
    sources = [
        {
            "source": external_link(s["source"], s["href"]),
            "provides": s["provides"],
            "updates": s["updates"],
        }
        for s in ABOUT["sources"]
    ]
    # Each part has its own grid, so section spacing and the gap between
    # tile rows don't add up (DESIGN.md)
    return TagList(
        sc.carbon_grid(*[sc.carbon_column(link_tile(link), width=HALF) for link in about_links(FRAMEWORK)], row_gap=7),
        page_section(
            sc.carbon_column(
                section_heading(sections["usage"]),
                sc.carbon_accordion(
                    *[
                        sc.carbon_accordion_item(item["title"], about_markdown(item["body"]), open=i == 0)
                        for i, item in enumerate(usage["items"])
                    ]
                ),
                width=16,
            )
        ),
        page_section(
            sc.carbon_column(
                section_heading(sections["data"]),
                about_markdown(data["intro"], class_="prose"),
                tags.h3(sections["sources"], class_="subsection-heading cds--type-heading-03"),
                sc.carbon_structured_list(sources, columns=ABOUT["source_columns"]),
                width=16,
            )
        ),
        # A group within the section: a row of tiles below the list
        sc.carbon_grid(
            *[
                sc.carbon_column(
                    sc.carbon_tile(
                        tile_title(item["title"], ABOUT["tiles"][item["title"]]),
                        about_markdown(item["body"]),
                        class_="about-tile",
                    ),
                    width=width,
                )
                for item, width in zip(data["items"], TILE_WIDTHS)
            ],
            row_gap=7,
            class_="page-group",
        ),
    )
