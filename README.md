# worlddata

World Data Dashboard: a demo app for
[carbonite](https://github.com/etbrand/carbonite), which brings IBM's Carbon
Design System to Shiny and Dash. The same app is built three times, one per
carbonite package, in folders named like carbonite's:

| Folder | Framework | carbonite package | Run it (from the folder) |
|---|---|---|---|
| [`r-shiny/`](r-shiny/) | Shiny for R | `carbonite` | `Rscript -e "shiny::runApp()"` |
| [`py-shiny/`](py-shiny/) | Shiny for Python | `shiny-carbonite` | `uv run shiny run app.py` |
| [`py-dash/`](py-dash/) | Dash | `dash-carbonite` | `uv run python app.py` |

The R version is the complete app. The Python versions so far have the
page shell (header, Region select, side navigation and each page's heading)
and their shared data layer, [`py-common/`](py-common/); the pages' content
is being ported. Text and static files all three share live in
[`shared/`](shared/), copied into each app by `python scripts/sync_shared.py`.

Until the Python packages are on PyPI, the Python versions use a local clone
of the carbonite repository next to this one (`../carbonite`).
