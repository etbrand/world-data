# world-data

World Data Dashboard: a demo app for
[carbonite](https://github.com/etbrand/carbonite), which brings IBM's Carbon
Design System to Shiny and Dash. The same app is built three times, one per
carbonite package, in folders named like carbonite's:

| Folder | Framework | carbonite package | Run it (from the folder) |
|---|---|---|---|
| [`r-shiny/`](r-shiny/) | Shiny for R | `carbonite` | `Rscript -e "shiny::runApp()"` |
| [`py-shiny/`](py-shiny/) | Shiny for Python | `shiny-carbonite` | `uv run shiny run app.py` |
| [`py-dash/`](py-dash/) | Dash | `dash-carbonite` | `uv run python app.py` |

All three have the same pages and show the same data. The R version came
first, and the Python versions follow it. Until the Python packages are on
PyPI, the Python versions install them from
[carbonite's releases on GitHub](https://github.com/etbrand/carbonite/releases).

## How the versions share text and code

The three versions share a lot: the app's text (page titles, chart
questions, the About page), its stylesheet and icons, and, for the two
Python versions, the code that fetches and prepares the data. Each shared
piece is written once, then copied into each app that uses it.

Copying, rather than having the apps reach into a common folder, is
deliberate. Each app is deployed on its own from its folder, so everything
it needs has to be inside that folder.

```
shared/                    written once, used by all three
├── content.json           the app's text and settings
├── about.md               the About page
├── www/                   stylesheet and icons
└── js/                    chart script for the Python versions

py-common/                 the Python versions' data code, with its tests
└── worlddata_core/        (gets its own copy of content.json and about.md)

r-shiny/                   Shiny for R
├── inst/                  ← content.json, about.md
└── www/                   ← www/

py-shiny/                  Shiny for Python
├── worlddata_core/        ← py-common/worlddata_core/
└── www/                   ← www/, js/

py-dash/                   Dash
├── worlddata_core/        ← py-common/worlddata_core/
└── assets/                ← www/, js/
```

(`←` marks a copy and where it comes from.)

### Changing shared text or code

1. Edit the original, in `shared/` or `py-common/`, never a copy. Copied
   Python files start with a note saying where their original is.
2. From the repository root, run:

   ```
   python scripts/sync_shared.py
   ```

   This updates every copy.
3. Commit the originals and the copies together.

If a copy falls out of step with its original, an automatic check on pull
requests fails, naming the copy. Run the script and commit again.

### What isn't shared

Each version's own code is not shared. That includes how it lays out pages,
draws charts (ECharts in R, Plotly in Python) and responds to clicks. The R
version's data code also stays its own, written in R. The Python data code
in `py-common/` follows it closely, so all three versions show the same
numbers.
