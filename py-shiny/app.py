"""World Data Dashboard in Shiny for Python. Run with `uv run shiny run app.py`."""

from pathlib import Path

from shiny import App, Inputs, Outputs, Session, reactive, req

from worlddata.glance import glance_server
from worlddata.compare import compare_server
from worlddata.indicators import indicators_server
from worlddata.ui import app_ui
from worlddata_core.countries import fetch_data
from worlddata_core.errors import ApiError


def server(input: Inputs, output: Outputs, session: Session) -> None:
    @reactive.calc
    def countries():
        """The region's countries. While they can't be loaded, whatever
        depends on them stops quietly (the pages' charts stay empty)."""
        req(input.region())
        try:
            return fetch_data(input.region())
        except ApiError:
            req(False)

    glance_server("glance", countries=countries, region=input.region)
    indicators_server("social", page="social", countries=countries, region=input.region)
    indicators_server("economic", page="economic", countries=countries, region=input.region)
    compare_server("compare", countries=countries, region=input.region)


# Static files at www/, the path the R version uses
app = App(app_ui(), server, static_assets={"/www": Path(__file__).parent / "www"})
