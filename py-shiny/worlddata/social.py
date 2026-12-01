"""The Social indicators page: four chart tiles, drawn with Plotly from the
figures built in worlddata_core (the port of r-shiny/R/mod_social.R, the
Countries view)."""

from typing import Callable

import pandas as pd
import shiny_carbonite as sc
from htmltools import Tag, TagList, tags
from shiny import module, reactive, render, ui

from worlddata_core.content import CHARTS
from worlddata_core.errors import ApiError
from worlddata_core.pages import social_chart

from .charts import output_chart, render_chart

# Height of each chart before its data arrives (the ranked ones then grow to
# fit their rows), as in R
INITIAL_HEIGHTS = {"life": "400px", "internet": "400px", "fertility": "360px", "urban": "360px"}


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


def _chart_tile(key: str) -> Tag:
    chart = CHARTS["social"][key]
    return sc.carbon_tile(
        tile_title(chart["title"], chart["icon"]),
        tags.p(chart["question"], class_="indicator-chart__question cds--type-body-01"),
        ui.output_ui(f"{key}_status"),
        output_chart(f"{key}_chart", height=INITIAL_HEIGHTS[key]),
        ui.output_ui(f"{key}_caption"),
        class_="indicator-chart",
    )


@module.ui
def social_ui() -> TagList:
    """The page's tiles, below its heading: two per row on large screens."""
    half = {"sm": 4, "md": 8, "lg": 8}
    return TagList(sc.carbon_grid(*[sc.carbon_column(_chart_tile(key), width=half) for key in CHARTS["social"]], row_gap=7))


@module.server
def social_server(input, output, session, countries: Callable[[], pd.DataFrame]) -> None:
    """`countries`: the region's countries (a reactive)."""

    def chart_outputs(key: str) -> None:
        @reactive.calc
        def result() -> dict:
            try:
                return social_chart(key, countries())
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

    for key in CHARTS["social"]:
        chart_outputs(key)
