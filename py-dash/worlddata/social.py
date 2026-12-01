"""The Social indicators page: four chart tiles, drawn with Plotly from the
figures built in worlddata_core (the port of r-shiny/R/mod_social.R, the
Countries view)."""

import dash_carbonite as dc
from dash import Input, Output, callback, clientside_callback, dcc, html

from worlddata_core.content import CHARTS
from worlddata_core.countries import fetch_data
from worlddata_core.errors import ApiError
from worlddata_core.pages import social_chart

# Height of each chart before its data arrives (the ranked ones then grow to
# fit their rows), as in R
INITIAL_HEIGHTS = {"life": "400px", "internet": "400px", "fertility": "360px", "urban": "360px"}


def tile_title(text: str, icon: str, level=html.H3) -> html.H3:
    """A tile's title with a leading icon (r-shiny/R/utils.R's tile_title())."""
    return level([dc.Icon(icon=dc.icon(icon, size=20)), html.Span(text)], className="tile-title with-icon cds--type-heading-03")


def empty_state_tile(title: str, message: str, icon: str = "information") -> dc.Tile:
    """A message in place of a chart (r-shiny/R/utils.R's empty_state_tile())."""
    return dc.Tile([tile_title(title, icon), html.P(message, className="cds--type-body-01")], className="empty-state-tile")


def source_caption(text: str) -> html.P:
    """A chart caption: `text`, then the source."""
    return html.P(
        [f"{text} Source: ", html.A("World Bank", href="https://data.worldbank.org", target="_blank", rel="noopener noreferrer"), "."],
        className="chart-caption cds--type-helper-text-01",
    )


def chart_tile(key: str) -> dc.Tile:
    chart = CHARTS["social"][key]
    return dc.Tile(
        [
            tile_title(chart["title"], chart["icon"]),
            html.P(chart["question"], className="indicator-chart__question cds--type-body-01"),
            html.Div(id=f"{key}-status"),
            # The figure as built in Python; the clientside callback below
            # resolves its theme colors and hands it to the chart
            dcc.Store(id=f"{key}-figure"),
            dcc.Graph(id=f"{key}-chart", config={"displayModeBar": False, "responsive": True}, style={"height": INITIAL_HEIGHTS[key]}),
            html.Div(id=f"{key}-caption"),
        ],
        className="indicator-chart",
    )


def content() -> list:
    """The page's tiles, below its heading: two per row on large screens."""
    half = {"sm": 4, "md": 8, "lg": 8}
    return [dc.Grid([dc.Column(chart_tile(key), width=half) for key in CHARTS["social"]], row_gap=7)]


def _register(key: str) -> None:
    @callback(
        Output(f"{key}-figure", "data"),
        Output(f"{key}-caption", "children"),
        Output(f"{key}-status", "children"),
        Input("region", "value"),
    )
    def update(region):
        try:
            result = social_chart(key, fetch_data(region))
        except ApiError as e:
            return None, None, empty_state_tile("No chart", e.message, icon="chart--line")
        if result["figure"] is None:
            return None, None, empty_state_tile("No chart", result["empty"], icon="chart--line")
        return result["figure"], source_caption(result["caption"]), None

    # In the browser: real colors for the current theme (shared/js/charts.js),
    # the chart's height for its rows, and tracking, to redraw it in the other
    # theme's colors if the system's setting changes. No figure: no chart.
    clientside_callback(
        f"""function (figure) {{
          if (!figure) return [{{ data: [], layout: {{}} }}, {{ display: 'none' }}];
          setTimeout(() => window.worlddataCharts.track(document.querySelector('#{key}-chart .js-plotly-plot'), figure), 0);
          return [window.worlddataCharts.resolveColors(figure), {{ height: figure.layout.height + 'px' }}];
        }}""",
        Output(f"{key}-chart", "figure"),
        Output(f"{key}-chart", "style"),
        Input(f"{key}-figure", "data"),
    )


for _key in CHARTS["social"]:
    _register(_key)
