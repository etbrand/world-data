"""World Data Dashboard in Dash. Run with `uv run python app.py`."""

from dash import Dash

from worlddata.content import APP_TITLE
from worlddata.layout import app_layout, register_pages

# Pages are registered in code (pages_folder=""); assets/ (styles.css and
# the icons) is served at /assets and its CSS loaded on every page
# suppress_callback_exceptions: a page's components only exist while it's shown
app = Dash(__name__, use_pages=True, pages_folder="", title=APP_TITLE, suppress_callback_exceptions=True)
register_pages()
app.layout = app_layout()
server = app.server

if __name__ == "__main__":
    app.run(debug=True, port=8772)
