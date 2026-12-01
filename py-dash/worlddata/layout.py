"""The page shell: header with the Region select, side navigation, and a page
per section with its heading, routed by URL path with Dash Pages. The pages'
content comes in later steps."""

import dash
import dash_carbonite as dc
from dash import html

from . import glance, social
from .content import APP_TITLE, PAGES, REGION_CHOICES, WORLD_REGION

FAVICON = "/assets/favicon.svg"

# Each ported page's content below its heading, by route
PAGE_CONTENT = {"at-a-glance": glance.content, "social": social.content}


def path(route: str) -> str:
    """The URL path of a page: the first is the app's root."""
    return "/" if route == PAGES[0]["route"] else f"/{route}"


def page_heading(title: str, lead: str) -> dc.Grid:
    """A page's title and lead (intro paragraph), styled per DESIGN.md, in a
    full-width grid column (r-shiny/R/utils.R's page_heading())."""
    return dc.Grid(
        dc.Column(
            html.Div(
                [
                    html.H1(title, className="page-title cds--type-heading-06"),
                    html.P(lead, className="page-lead cds--type-body-02"),
                ],
                className="page-heading",
            ),
            width=16,
        )
    )


def region_options() -> list[dict]:
    """REGION_CHOICES in Select's form: "World", then a group of regions."""
    options = []
    for value, label in REGION_CHOICES.items():
        if isinstance(label, dict):
            options.append({"label": value, "options": [{"label": l, "value": v} for v, l in label.items()]})
        else:
            options.append({"label": label, "value": value})
    return options


def register_pages() -> None:
    """A Dash page per section, in the side nav's order. Each module name
    is only a key: there's no pages/ folder."""
    for order, page in enumerate(PAGES):
        dash.register_page(
            f"pages.{page['route'].replace('-', '_')}",
            path=path(page["route"]),
            name=page["nav"],
            title=APP_TITLE,
            icon=page["icon"],
            order=order,
            layout=[page_heading(page["title"], page["lead"]), *PAGE_CONTENT.get(page["route"], list)()],
        )


def app_layout() -> dc.Page:
    return dc.Page(
        dash.page_container,
        title=APP_TITLE,
        # The app's mark, the same drawing as the favicon
        logo=html.Img(src=FAVICON, height=20, alt=""),
        header_content=dc.Select(
            id="region",
            options=region_options(),
            value=WORLD_REGION,
            size="sm",
            className="header-region",
        ),
        sidebar=dc.SideNav(dc.page_nav_items()),
    )
