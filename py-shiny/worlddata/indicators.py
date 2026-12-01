"""The indicator pages (Social, Economic): four chart tiles each, drawn with
Plotly from the figures built in worlddata_core (the port of
r-shiny/R/mod_social.R, mod_economic.R and indicator_page.R, the Countries
view)."""

from typing import Callable

import pandas as pd
import shiny_carbonite as sc
from htmltools import Tag, TagList, tags
from shiny import module, reactive, render, ui

from worlddata_core.content import CHARTS, WORLD_REGION
from worlddata_core.errors import ApiError
from worlddata_core.pages import page_chart

from .charts import output_chart, render_chart

# Height of each chart before its data arrives (the ranked ones then grow to
# fit their rows), as in R
INITIAL_HEIGHTS = {
    "social": {"life": "400px", "internet": "400px", "fertility": "360px", "urban": "360px"},
    "economic": {"gdp": "400px", "inflation": "400px", "growth": "600px", "unemployment": "600px"},
}


def tile_title(text: str, icon: str, level: Callable = tags.h3) -> Tag:
    """A tile's title with a leading icon (r-shiny/R/utils.R's tile_title())."""
    return level(sc.carbon_icon(icon, size=20), tags.span(text), class_="tile-title with-icon cds--type-heading-03")


def empty_state_tile(title: str, message: str, icon: str = "information") -> Tag:
    """A message in place of a chart (r-shiny/R/utils.R's empty_state_tile())."""
    return sc.carbon_tile(tile_title(title, icon), tags.p(message, class_="cds--type-body-01"), class_="empty-state-tile")


def source_caption(text: str) -> Tag:
    """A chart caption: `text`, then the source."""
    return tags.p(
        f"{text} Source: ",
        tags.a("World Bank", href="https://data.worldbank.org", target="_blank", rel="noopener noreferrer"),
        ".",
        class_="chart-caption cds--type-helper-text-01",
    )


def _chart_tile(page: str, key: str) -> Tag:
    chart = CHARTS[page][key]
    return sc.carbon_tile(
        tile_title(chart["title"], chart["icon"]),
        tags.p(chart["question"], class_="indicator-chart__question cds--type-body-01"),
        ui.output_ui(f"{key}_status"),
        output_chart(f"{key}_chart", height=INITIAL_HEIGHTS[page][key]),
        ui.output_ui(f"{key}_caption"),
        class_="indicator-chart",
    )


@module.ui
def indicators_ui(page: str) -> TagList:
    """`page`'s tiles ("social" or "economic"), below its heading: two per
    row on large screens."""
    half = {"sm": 4, "md": 8, "lg": 8}
    return TagList(sc.carbon_grid(*[sc.carbon_column(_chart_tile(page, key), width=half) for key in CHARTS[page]], row_gap=7))


def view_calc(input, region: Callable[[], str]) -> Callable[[], str]:
    """The view a page's charts show (call from its module server): "regions"
    only while the region is World and the switcher (input `view`, see
    ui.view_switcher()) is on Regions. Picking a single region resets the
    switcher, so World starts with countries again (R's indicator_view())."""

    def switcher() -> str:
        return input.view() if "view" in input else "countries"

    @reactive.effect
    @reactive.event(region, ignore_init=True)
    def _reset():
        if region() != WORLD_REGION and switcher() == "regions":
            sc.update_carbon_content_switcher("view", "countries")

    @reactive.calc
    def view() -> str:
        return "regions" if region() == WORLD_REGION and switcher() == "regions" else "countries"

    return view


@module.server
def indicators_server(
    input, output, session, page: str, countries: Callable[[], pd.DataFrame], region: Callable[[], str]
) -> None:
    """`page`: "social" or "economic"; `countries`: the region's countries
    (a reactive); `region`: the header's region."""
    view = view_calc(input, region)

    def chart_outputs(key: str) -> None:
        @reactive.calc
        def result() -> dict:
            try:
                return page_chart(page, key, countries(), view=view())
            except ApiError as e:
                return {"figure": None, "caption": None, "empty": e.message}

        # Output ids from the chart key, so `output(id=)` rather than the
        # functions' names
        @output(id=f"{key}_status")
        @render.ui
        def _status():
            message = result()["empty"]
            return empty_state_tile("No chart", message, icon="chart--line") if message else None

        @output(id=f"{key}_chart")
        @render_chart
        def _chart():
            return result()["figure"]

        @output(id=f"{key}_caption")
        @render.ui
        def _caption():
            caption = result()["caption"]
            return source_caption(caption) if caption else None

    for key in CHARTS[page]:
        chart_outputs(key)
