"""World Data Dashboard in Shiny for Python. Run with `uv run shiny run app.py`."""

from pathlib import Path

from shiny import App, Inputs, Outputs, Session

from worlddata.ui import app_ui


def server(input: Inputs, output: Outputs, session: Session) -> None:
    pass


# Static files at www/, the path the R version uses
app = App(app_ui(), server, static_assets={"/www": Path(__file__).parent / "www"})
