"""The Comparisons page: a bubble chart of two World Bank indicators across
the region's countries (the port of r-shiny/R/mod_indicators.R, the
Countries view)."""

import dash_carbonite as dc
from dash import Input, Output, callback, clientside_callback, dcc, html, no_update

from worlddata_core.countries import fetch_data
from worlddata_core.errors import ApiError
from worlddata_core.pages import COMPARE, comparison, same_indicator_message
from worlddata_core.worldbank import indicator_choices

from .indicators import empty_state_tile, source_caption
from .views import view


@callback(
    Output("compare-figure", "data"),
    Output("compare-caption", "children"),
    Output("compare-status", "children"),
    Output("compare-notice", "children"),
    Output("compare-area", "className"),
    Input("region", "value"),
    Input("compare-x", "value"),
    Input("compare-y", "value"),
    Input("compare-view", "value"),
)
def update(region, x, y, switcher):
    if x and x == y:
        # The warning over the chart, which (with its caption) is made
        # invisible but keeps its space, so the tile doesn't change size
        notice = html.Div(
            dc.InlineNotification(title=COMPARE["same_title"], subtitle=same_indicator_message(x), kind="warning", close_button=False),
            className="indicator-notice",
        )
        # The chart and caption stay as they were (no_update), hidden by the
        # --same class
        return no_update, no_update, None, notice, "indicator-chart-area indicator-chart-area--same"
    try:
        result = comparison(fetch_data(region), x, y, view=view(region, switcher))
    except ApiError as e:
        return None, None, empty_state_tile("No chart", e.message, icon="chart--bubble"), None, "indicator-chart-area"
    if result["figure"] is None:
        return None, None, empty_state_tile("No chart", result["empty"], icon="chart--bubble"), None, "indicator-chart-area"
    return result["figure"], source_caption(result["caption"]), None, None, "indicator-chart-area"


# In the browser: real colors for the current theme (shared/js/charts.js),
# and tracking, to redraw in the other theme's colors. No figure (the same
# indicator twice): the chart keeps its last figure, hidden by the CSS.
clientside_callback(
    """function (figure) {
      if (!figure) return window.dash_clientside.no_update;
      setTimeout(() => window.worlddataCharts.track(document.querySelector('#compare-chart .js-plotly-plot'), figure), 0);
      return window.worlddataCharts.resolveColors(figure);
    }""",
    Output("compare-chart", "figure"),
    Input("compare-figure", "data"),
)


def content() -> list:
    choices = indicator_choices()
    return [
        dc.Grid(
            dc.Column(
                dc.Tile(
                    [
                        html.Div(
                            [
                                dc.Select(id="compare-x", label=COMPARE["x_label"], options=choices, value=COMPARE["x_default"]),
                                dc.Select(id="compare-y", label=COMPARE["y_label"], options=choices, value=COMPARE["y_default"]),
                            ],
                            className="indicator-controls",
                        ),
                        html.Div(id="compare-status"),
                        html.Div(
                            [
                                dcc.Store(id="compare-figure"),
                                dcc.Graph(id="compare-chart", config={"displayModeBar": False, "responsive": True}, style={"height": "560px"}),
                                html.Div(id="compare-notice"),
                            ],
                            id="compare-area",
                            className="indicator-chart-area",
                        ),
                        html.Div(id="compare-caption"),
                    ]
                ),
                width=16,
            )
        )
    ]
