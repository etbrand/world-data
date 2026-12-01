"""The page shell: header with the Region select, side navigation, and a
panel per page with its heading and, for the pages ported so far, content."""

from htmltools import Tag, tags

import shiny_carbonite as sc
from shiny import ui
from shiny.module import ResolvedId

from .about import about_ui, page_tag
from .compare import compare_ui
from .content import APP_TITLE, PAGES, REGION_CHOICES, VIEW, WORLD_REGION
from .glance import glance_ui
from .indicators import indicators_ui

# Each ported page's content below its heading, by route
PAGE_CONTENT = {
    "at-a-glance": lambda: [glance_ui("glance")],
    "social": lambda: [indicators_ui("social", "social")],
    "economic": lambda: [indicators_ui("economic", "economic")],
    "compare": lambda: [compare_ui("compare")],
    "about": lambda: [about_ui()],
}

# Tags under a page's title, by route
PAGE_TAGS = {"about": page_tag}

# Bump `v` when styles.css or the icon changes, or browsers keep old copies
STYLES = "www/styles.css?v=21"
FAVICON = "www/favicon.svg?v=6"


# Pages with the Countries/Regions switcher; each one's module id is its route
VIEW_PAGES = ("social", "economic", "compare")


def view_switcher(module_id: str) -> Tag:
    """The switcher between comparing countries and comparing the World Bank's
    regions (input `<module_id>-view`), shown only while the region is World
    (r-shiny/R/indicator_page.R's indicator_page_heading())."""
    return ui.panel_conditional(
        f"input.region === '{WORLD_REGION}'",
        # The class on a div of its own: Shiny's conditional panel doesn't
        # take margins or a width
        tags.div(
            sc.carbon_content_switcher(
                # The module's namespaced id, built outside it
                ResolvedId(module_id)("view"),
                sc.carbon_switch("countries", VIEW["countries"]),
                sc.carbon_switch("regions", VIEW["regions"]),
                size="sm",
            ),
            class_="view-switcher",
        ),
    )


def page_heading(title: str, lead: str, *extra: Tag, page_tags: Tag | None = None) -> Tag:
    """A page's title and lead (intro paragraph), styled per DESIGN.md, in a
    full-width grid column (r-shiny/R/utils.R's page_heading()); `extra`
    below the lead, `page_tags` (e.g. a carbon_tag()) between the title and
    the lead."""
    return sc.carbon_grid(
        sc.carbon_column(
            tags.div(
                tags.h1(title, class_="page-title cds--type-heading-06"),
                tags.div(page_tags, class_="page-heading__tags") if page_tags is not None else None,
                tags.p(lead, class_="page-lead cds--type-body-02"),
                *extra,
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
            sc.carbon_panel(
                page["route"],
                page_heading(
                    page["title"],
                    page["lead"],
                    *([view_switcher(page["route"])] if page["route"] in VIEW_PAGES else []),
                    page_tags=PAGE_TAGS[page["route"]]() if page["route"] in PAGE_TAGS else None,
                ),
                *PAGE_CONTENT.get(page["route"], list)(),
            )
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
            # Named for screen readers, not shown: the header has no room
            label="Region",
            hide_label=True,
            class_="header-region",
        ),
        sidebar=sc.carbon_sidebar(
            *[sc.carbon_nav_item(page["route"], page["nav"], icon=page["icon"]) for page in PAGES]
        ),
    )
