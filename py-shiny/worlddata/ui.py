"""The page shell: header with the Region select, side navigation, and a
panel per page with its heading and, for the pages ported so far, content."""

from htmltools import Tag, tags

import shiny_carbonite as sc
from shiny import ui

from .content import APP_TITLE, PAGES, REGION_CHOICES, WORLD_REGION
from .glance import glance_ui
from .social import social_ui

# Each ported page's content below its heading, by route
PAGE_CONTENT = {
    "at-a-glance": lambda: [glance_ui("glance")],
    "social": lambda: [social_ui("social")],
}

# Bump `v` when styles.css or the icon changes, or browsers keep old copies
STYLES = "www/styles.css?v=19"
FAVICON = "www/favicon.svg?v=6"


def page_heading(title: str, lead: str) -> Tag:
    """A page's title and lead (intro paragraph), styled per DESIGN.md, in a
    full-width grid column (r-shiny/R/utils.R's page_heading())."""
    return sc.carbon_grid(
        sc.carbon_column(
            tags.div(
                tags.h1(title, class_="page-title cds--type-heading-06"),
                tags.p(lead, class_="page-lead cds--type-body-02"),
                class_="page-heading",
            ),
            width=16,
        )
    )


def app_ui() -> Tag:
    return sc.carbon_page(
        # carbon_page() only takes panels and tags; the head links go to the
        # document's <head>
        ui.head_content(
            tags.link(rel="stylesheet", href=STYLES),
            tags.link(rel="icon", type="image/svg+xml", href=FAVICON),
            tags.link(rel="apple-touch-icon", href="www/apple-touch-icon.png?v=6"),
        ),
        *[
            sc.carbon_panel(page["route"], page_heading(page["title"], page["lead"]), *PAGE_CONTENT.get(page["route"], list)())
            for page in PAGES
        ],
        title=APP_TITLE,
        # The app's mark, the same drawing as the favicon
        logo=tags.img(src=FAVICON, width="20", height="20", alt=""),
        header_content=sc.carbon_select(
            "region",
            choices=REGION_CHOICES,
            selected=WORLD_REGION,
            size="sm",
            aria_label="Region",
            class_="header-region",
        ),
        sidebar=sc.carbon_sidebar(
            *[sc.carbon_nav_item(page["route"], page["nav"], icon=page["icon"]) for page in PAGES]
        ),
    )
