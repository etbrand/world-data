"""The About page, below its heading (the port of r-shiny/R/about.R): link
tiles, "Using the app" (an accordion) and "About the data" (a structured
list of sources and tiles). The text is about.md and content.json's
`about`, read by worlddata_core.about; dcc.Markdown renders the Markdown."""

import dash_carbonite as dc
from dash import dcc, html

from worlddata_core.about import ABOUT, about_links, about_text

from .content import FRAMEWORK
from .indicators import tile_title

HALF = {"sm": 4, "md": 8, "lg": 8}
THIRD = {"sm": 4, "md": 8, "lg": 5}
# The data tiles' widths, in order: the last one has the most text
TILE_WIDTHS = [THIRD, THIRD, {"sm": 4, "md": 8, "lg": 6}]


def page_tag() -> dc.Tag:
    """The tag under the page's title."""
    return dc.Tag(ABOUT["tag"], type="blue")


def about_markdown(text: str, class_name: str = "") -> dcc.Markdown:
    """Markdown in a div that spaces its paragraphs and lists (.about-text in
    styles.css). Every link opens in a new tab."""
    return dcc.Markdown(text, link_target="_blank", className=f"about-text {class_name}".strip())


def page_section(*columns) -> html.Div:
    """A section of a page: columns in their own grid, spaced from what's
    above (r-shiny/R/utils.R's page_section())."""
    return html.Div(dc.Grid(list(columns)), className="page-section")


def section_heading(text: str) -> html.H2:
    return html.H2(text, className="section-heading cds--type-heading-05")


def link_tile(link: dict) -> dc.Tile:
    """A clickable tile linking to an external site."""
    return dc.Tile(
        [
            tile_title(link["title"], link["icon"]),
            html.P(link["description"]),
            html.P(
                [html.Span(link["href"].removeprefix("https://")), dc.Icon(icon=dc.icon("launch"), title=ABOUT["new_tab"])],
                className="about-tile-link with-icon",
            ),
        ],
        href=link["href"],
        target="_blank",
        className="about-tile",
    )


def content() -> list:
    sections = ABOUT["sections"]
    text = about_text(FRAMEWORK)
    usage, data = text[sections["usage"]], text[sections["data"]]
    sources = [
        {
            "source": html.A(s["source"], href=s["href"], target="_blank", rel="noopener noreferrer"),
            "provides": s["provides"],
            "updates": s["updates"],
        }
        for s in ABOUT["sources"]
    ]
    # Each part has its own grid, so section spacing and the gap between
    # tile rows don't add up (DESIGN.md)
    return [
        dc.Grid([dc.Column(link_tile(link), width=HALF) for link in about_links(FRAMEWORK)], row_gap=7),
        page_section(
            dc.Column(
                [
                    section_heading(sections["usage"]),
                    dc.Accordion(
                        [
                            dc.AccordionItem(about_markdown(item["body"]), title=item["title"], open=i == 0)
                            for i, item in enumerate(usage["items"])
                        ]
                    ),
                ],
                width=16,
            )
        ),
        page_section(
            dc.Column(
                [
                    section_heading(sections["data"]),
                    about_markdown(data["intro"], "prose"),
                    html.H3(sections["sources"], className="subsection-heading cds--type-heading-03"),
                    dc.StructuredList(data=sources, columns=ABOUT["source_columns"]),
                ],
                width=16,
            )
        ),
        # A group within the section: a row of tiles below the list
        dc.Grid(
            [
                dc.Column(
                    dc.Tile(
                        [tile_title(item["title"], ABOUT["tiles"][item["title"]]), about_markdown(item["body"])],
                        className="about-tile",
                    ),
                    width=width,
                )
                for item, width in zip(data["items"], TILE_WIDTHS)
            ],
            row_gap=7,
            className="page-group",
        ),
    ]
