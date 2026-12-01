"""The Comparisons page: a bubble chart of two World Bank indicators across
the region's countries (the port of r-shiny/R/mod_indicators.R, the
Countries view)."""

from typing import Callable

import pandas as pd
import shiny_carbonite as sc
from htmltools import Tag, TagList, tags
from shiny import module, reactive, render, req, ui

from worlddata_core.errors import ApiError
from worlddata_core.pages import COMPARE, comparison, same_indicator_message
from worlddata_core.worldbank import indicator_choices

from .charts import output_chart, render_chart
from .indicators import empty_state_tile, source_caption, view_calc


def same_indicator_notice(key: str) -> Tag:
    """The warning shown over the chart when both axes show `key`."""
    return tags.div(
        sc.carbon_inline_notification(COMPARE["same_title"], same_indicator_message(key), kind="warning", close_button=False),
        class_="indicator-notice",
    )


@module.ui
def compare_ui() -> TagList:
    choices = indicator_choices()
    return TagList(
        sc.carbon_grid(
            sc.carbon_column(
                sc.carbon_tile(
                    tags.div(
                        sc.carbon_select("x", COMPARE["x_label"], choices=choices, selected=COMPARE["x_default"]),
                        sc.carbon_select("y", COMPARE["y_label"], choices=choices, selected=COMPARE["y_default"]),
                        class_="indicator-controls",
                    ),
                    ui.output_ui("status"),
                    # The same-indicator warning goes over the chart, so the
                    # tile keeps its size (.indicator-chart-area in styles.css)
                    tags.div(output_chart("chart", height="560px"), ui.output_ui("axes_notice"), class_="indicator-chart-area"),
                    ui.output_ui("caption"),
                ),
                width=16,
            )
        )
    )


@module.server
def compare_server(input, output, session, countries: Callable[[], pd.DataFrame], region: Callable[[], str]) -> None:
    """`countries`: the region's countries (a reactive); `region`: the
    header's region."""
    view = view_calc(input, region)

    @reactive.calc
    def same_indicator() -> bool:
        req(input.x(), input.y())
        return input.x() == input.y()

    @reactive.calc
    def result() -> dict:
        req(input.x(), input.y())
        try:
            return comparison(countries(), input.x(), input.y(), view=view())
        except ApiError as e:
            return {"figure": None, "caption": None, "empty": e.message}

    # Over the chart, which (with its caption) is made invisible but keeps its
    # space, so the tile doesn't change size
    @render.ui
    def axes_notice():
        req(same_indicator())
        return TagList(
            same_indicator_notice(input.x()),
            tags.style(f"#{session.ns('chart')}, #{session.ns('caption')} {{ visibility: hidden; }}"),
        )

    @render.ui
    def status():
        req(not same_indicator())
        message = result()["empty"]
        return empty_state_tile("No chart", message, icon="chart--bubble") if message else None

    @render_chart
    def chart():
        req(not same_indicator())
        return result()["figure"]

    # Still shown (invisibly) for the same indicator on both axes, so its
    # space is kept
    @render.ui
    def caption():
        text = result()["caption"]
        return source_caption(text) if text else None
