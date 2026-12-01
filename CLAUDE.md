# CLAUDE.md

## Project Overview
A demo application showcasing IBM Carbon Design System components (via our custom carbonite bindings packages) by building an interactive explorer of the world's countries. The same app is built three times, in folders named like the carbonite monorepo's packages (`../carbonite/r-shiny`, `py-shiny`, `py-dash`):
- `r-shiny/` — Shiny for R with `carbonite`: the complete app, and the reference the other two follow
- `py-shiny/` — Shiny for Python with `shiny-carbonite` (same function names as R, `id` for `inputId`)
- `py-dash/` — Dash with `dash-carbonite` (Dash components and conventions: `dc.Page`, `dc.Select(options=)`, callbacks)

Being ported: the Python versions have the page shell, the data layer (`py-common/`) and every page: At a glance, Social, Economic, Comparisons (with the Countries/Regions view) and About.
- **R Stack:** R, `shiny`, `carbonite`, `httr2`, `jsonlite`, `testthat`, `shinytest2`
- **Python Stack:** Python, `uv`, `shiny` + `shiny-carbonite` or `dash` + `dash-carbonite`, `pytest`. Until the packages are on PyPI, each `pyproject.toml` takes them from a local clone at `../carbonite` (`[tool.uv.sources]`).
- **External APIs (no keys needed):** World Bank Indicators API v2 (country list, regions and all indicators), Wikidata SPARQL (languages, flags, Wikipedia links), Wikipedia Action API (country summaries)

## Common Commands
Run each version's commands from its folder.
### `r-shiny/` (its `.Rprofile` activates renv)
- **Run the Shiny app locally:** `Rscript -e "shiny::runApp()"`
- **Install/update the carbonite dependency:** `Rscript -e "renv::restore()"` (the lockfile installs carbonite from GitHub's `r-shiny` subfolder)
- **Run all tests:** `Rscript -e "testthat::test_local()"` (devtools isn't in the project library)
- **Run end-to-end UI tests:** `Rscript -e "shinytest2::test_app()"`
- **Format R code:** `Rscript -e "styler::style_dir()"`
- After moving the project folder, run `renv::restore()`: renv's library links into its cache, and a move breaks them (packages then look uninstalled).
### `py-shiny/`
- **Install:** `uv sync` · **Run:** `uv run shiny run app.py` · **Tests:** `uv run pytest`
- **Checking a page in a browser:** use Playwright (a dev dependency; `p.chromium.launch(channel="chrome")` uses the installed Chrome, no browser download) and wait for the outputs to arrive (e.g. for `.js-plotly-plot` elements). Not headless Chrome's command line: its `--virtual-time-budget` doesn't wait for WebSocket messages, so a Shiny page (R or Python) is captured before any output arrives and looks broken when it isn't. (Dash, which fetches over HTTP, works either way.)
### `py-dash/`
- **Install:** `uv sync` (needs `../carbonite/py-dash` built: `npm run build` there) · **Run:** `uv run python app.py` (port 8772) · **Tests:** `uv run pytest`

## Architecture & Directory Structure
- `DESIGN.md`, this file and `README.md` — shared by all three versions
- `.github/workflows/r-shiny-deploy-check.yml` — checks `r-shiny/manifest.json` (Posit Connect Cloud) on pull requests that touch `r-shiny/`. Regenerate it after adding, removing or changing files in `r-shiny/` (`rsconnect::writeManifest(appDir = ".", appPrimaryDoc = "app.R")` from `r-shiny/`, with rsconnect installed by `renv::install("rsconnect")`, not snapshotted)
- `shared/` — what all three versions share, kept as one source and **copied** into each app (Posit Connect Cloud deploys one folder, so each app must be self-contained). Edit `shared/`, never the copies, then run `python scripts/sync_shared.py` from the repo root; `.github/workflows/shared-sync-check.yml` fails pull requests whose copies are stale (`--check`). `scripts/sync_shared.py`'s `TARGETS` lists each copy.
  - `shared/content.json` — the app's text and settings: app title, regions (code, full name, short name for the header), World Bank indicators (`indicators`: id, label, log, scatter), common country names by ISO3 (`country_names`), each page's route, nav label, icon, title and lead, the At a glance page's tabs, table columns, column picker, callout labels and search placeholder (`glance`), the country profile's labels (`profile`), the Wikipedia summary's text (`wikipedia`), the chart tiles (`charts`), the Countries/Regions switcher and its messages (`view`), and the Comparisons page's labels (`compare`). `{framework}` is filled in by each app (`Shiny`, `Shiny for Python`, `Dash`); `{name}` (in `wikipedia.missing`) is the country's name. Keys starting with `_` are notes for editors, dropped by both loaders. Copies: `r-shiny/inst/content.json` and `py-common/worlddata_core/content.json` (the Python apps read it through `worlddata_core.content`). Move fixed text here as pages are ported (chart titles and questions, error messages); text built from data (captions with counts) stays in code, with tests in each version checking it reads the same.
  - `shared/about.md` — the About page's prose (Markdown): each `# ` heading is a part of the page, each `## ` an accordion item or a tile; `<!-- -->` comments are dropped. Its structured parts (link tiles, data sources, tile icons) are `content.json`'s `about`. Copies: `r-shiny/inst/about.md` and `py-common/worlddata_core/about.md`. Parsed by `parse_about()` in `r-shiny/R/about.R` and `worlddata_core/about.py` (keep them alike); rendered by `shiny::markdown()`, py-shiny's `ui.markdown()` (both with links set to open in a new tab) and Dash's `dcc.Markdown(link_target="_blank")`, in a `.about-text` div that styles.css spaces.
  - `shared/www/` — `styles.css` and the icons. Copies: `r-shiny/www/`, `py-shiny/www/`, `py-dash/assets/`.
### `r-shiny/`
- `R/_disable_autoload.R` — turns off Shiny's autoload of `R/`: `runApp()` would otherwise source every `R/` file as a plain script before `app.R` runs `load_all()`, where `system.file()` can't find `inst/` files, and the app wouldn't start. Keep it; top-level code in `R/` may only run inside the package. The tests can't see this (they use `load_all()`), so after changing top-level code in `R/`, also start the app (`test-content.R` checks the autoload step).
- `R/aaa_content.R` — reads `inst/content.json` into `content`, with `page_title()`/`page_lead()`; named `aaa_` so it's sourced first (R sources files alphabetically and others use `content` at load). `world_region`, `wb_regions`, `region_choices`, `common_names` (`R/api_countries.R`) and `wb_indicators` (`R/api_worldbank.R`) are built from it.
- `app.R` — Main application entry point assembling the Carbon UI shell (`cds-header`, side nav, grid layout) and top-level server logic
- `R/api_countries.R` — the country list (World Bank economies joined with Wikidata details) and region filtering
- `R/api_worldbank.R`, `R/api_wikidata.R`, `R/api_wikipedia.R` — `httr2` clients for each API; `R/api_utils.R` — shared caching and error handling
- `R/mod_*.R` — Modular Shiny UI and server pairs (e.g., `mod_social.R`, `mod_indicators.R`, `mod_data_status.R`)
- `www/` — Custom app-specific static assets, favicons, or minor layout overrides. Link to them as `www/<file>` (the resource path `ui()` registers), never `<file>` at the root: Shiny only serves `www/` at the root when started on the app folder, so root links break when the app runs from an IDE or an app object.
- `tests/testthat/` — Unit tests for API response parsing, reactive module logic (`shiny::testServer()`), and `shinytest2` browser tests
### `py-shiny/` and `py-dash/`
- `app.py` — the entry point; `worlddata/` — the app's modules (`content.py`: `APP_TITLE`, `WORLD_REGION`, `REGION_CHOICES` and `PAGES` from `worlddata_core.content`, filling in `{framework}`; `ui.py` / `layout.py`: the page shell); `tests/` — pytest
- `worlddata/content.py` is the same in both apps apart from `FRAMEWORK`.
### `py-common/` — `worlddata_core`, the Python versions' data layer
The port of `r-shiny/R/api_*.R`, used by both Python apps (a uv path dependency, `../py-common`). Keep it in step with the R version: same requests, caching, error messages and results (on live data the country lists match R's exactly, names and order). **Install:** `uv sync` · **Tests:** `uv run pytest` (no network: `conftest.py` mocks HTTP and gives each test empty caches and its own disk cache folder; CI: `.github/workflows/py-common-tests.yml`).
- `content.py` — `content.json` (synced from `shared/`): `WORLD_REGION`, `WB_REGIONS`, `REGION_SHORT_NAMES`, `INDICATORS`, `COUNTRY_NAMES`, `pages(framework)`
- `http.py` — `perform_json()`: httpx requests that return parsed JSON or raise `ApiError` with R's messages; tests swap `http.TRANSPORT` for an `httpx.MockTransport`. `errors.py` — `ApiError(message, status)` and `as_api_error(message)` (a context manager). `cache.py` — `api_cache` (1h) and `wb_cache` (1 day) in memory (thread-safe, as Dash uses threads), `cached()`, and `cached_daily()` on disk (`WORLDDATA_CACHE_DIR`, else the user cache folder; pickles, written atomically)
- `worldbank.py`, `wikidata.py`, `wikipedia.py`, `countries.py` — the clients, like R's, returning pandas data frames with R's columns. Missing text is `None`, not `NaN` (`text.none_for_missing()`); names sort like R's locale-aware `order()`, accents ignored (`text.sort_by_name()`), so "Côte d'Ivoire" follows "Costa Rica".
- `social.py` — the Social page's data (`ranked_latest()`, so far) and caption text (`indicator_caption()`, `ranked_note()`, `year_span()`), as in `r-shiny/R/social.R` and `indicator_page.R`.
- `charts.py` — **Plotly** figures for the Python versions (R keeps ECharts; ECharts in Python was tried and dropped: dash-echartsx 0.2.1 can't draw scatter or markLine). Figures are plain dicts, not `plotly.graph_objects`, because theme colors are `var(--cds-...)` / `light-dark(#light, #dark)` strings that Plotly's Python validation rejects; the browser resolves them with `RESOLVE_COLORS_JS` before Plotly draws (Dash: a clientside callback from a `dcc.Store`, see `py-dash/worlddata/social.py`). No post-render JavaScript: the height is `layout.height` (`rows_chart_height()`), the Highest/Lowest headings are annotations, and the median line and torn-paper break are layout shapes placed in rows and fractions of the plot width. A separate Carbon Charts package may replace this later.
- `glance.py` — the At a glance page's data: the callouts (`glance_callouts()`, as R's `R/glance.R`; on live data R's and Python's match exactly), the table's helpers (`table_title()`, `table_column_names()`, `format_number()`, `country_facts()`) and the language word cloud (`language_cloud_words()`: Plotly has no word cloud, so the apps draw it as sized HTML words, `.language-cloud` in `styles.css`).
- Dash's `DataTable` cells hold values (numbers stay numbers, so they sort as numbers), shown through each column's `format` (`dash_table`'s `Format`, whose `nully` gives the missing-value dash), or components (the flags).
- `economic.py` / `charts_economic.py` — the Economic page's data (`gdp_shares()`, `yearly_spread()`, `yearly_grid()`, `growth_ranking()`, `growth_note()`) and its Plotly figures (`gdp_treemap()`, `growth_heatmap()`, `ranked_bar_chart()`; inflation reuses `charts.spread_band_chart()`), as R's `economic.R` and `plots_economic.R`.
- `charts_compare.py` — the Comparisons bubble chart (`indicator_scatter_chart()`, as R's indicator scatter in `plots.R`): bubbles keyed by ISO3 (`ids`) with an 800ms transition, so they move to their new places when the indicators change; log axes tick at powers of ten. `pages.comparison(countries, x, y)` gives its figure, caption or empty message; the same-indicator warning (`pages.same_indicator_message()`) lies over the chart, which keeps its space (`.indicator-chart-area` in `styles.css`; Dash adds `--same`).
- `pages.py` — what each chart tile shows (R's `specs` in `mod_social.R` and `mod_economic.R`): `page_chart(page, key, countries, view=)` gives the figure, the caption's text and an empty-state message, so each app only lays out tiles. Both apps' `worlddata/indicators.py` is one module for the Social and Economic pages (`content(page)` in Dash; `indicators_ui/server(id, page)` in py-shiny).
- `regions.py` — the Regions view (R's `indicator_page.R`): the World Bank's regional aggregates and the World (`region_aggregates()`, `region_trends()`, `region_caption()`). The switcher shows only while the region is World, and picking a single region resets it to Countries: py-shiny's `ui.view_switcher()` (a `panel_conditional`, with the `.view-switcher` class on an inner div, since the conditional panel takes no margin or width) and `indicators.view_calc()`; Dash's `worlddata/views.py` (`<page>-view`).
- In the browser, `shared/js/charts.js` (synced to `py-shiny/www/js/` and `py-dash/assets/js/`) resolves a figure's theme colors (`worlddataCharts.resolveColors()`) and redraws charts when the system's light/dark setting changes. Dash: a clientside callback per chart passes the figure from a `dcc.Store` through it to `dcc.Graph`. py-shiny: `worlddata/charts.py`'s `render_chart` / `output_chart()`, an output bound by `charts.js`, drawing with the Plotly.js bundled in the `plotly` package.
- Deploying: the apps install it by relative path. Whether Posit Connect Cloud's GitHub deploy can do that (it needs the whole repo, not just the app's folder) is untested; if not, sync copies into each app like `shared/`.
- Routing: py-shiny uses `carbon_panel()`s routed by `#hash`, like R; py-dash uses Dash Pages registered in code (`register_pages()`, no `pages/` folder), with the first page at `/` and the others at `/<route>`.
- Static files: `py-shiny/www/` (served at `www/`, like R) and `py-dash/assets/` (Dash serves it at `/assets` and loads its CSS itself), both copies of `shared/www/`.

## Code Style & Conventions
### Carbon UI & Shiny Modules
- **Package-First UI:** Always use components from `carbonite` (e.g., Carbon inputs, dropdowns, data tables, tiles, notifications, and modals) rather than raw `shiny::*` inputs or Bootstrap elements.
- **Modularize Features:** Structure UI and server sections as Shiny modules (`mod_<name>_ui()` and `mod_<name>_server()`) using `shiny::NS()`.
- **Carbon Grid Layout:** Use Carbon's 16-column grid classes/wrappers for responsive page layout.
- **Design rules:** Follow `DESIGN.md` for typography and spacing (Carbon type and spacing tokens) whenever changing UI code or `shared/www/styles.css`.

### API (`httr2`) Conventions
- **Join by ISO3 code:** Countries are identified by ISO 3166-1 alpha-3 code (`iso3`) across the World Bank, Wikidata and the app. Regions are World Bank region codes (`EAS`, `SSF`, ...), which are also the codes of the World Bank's regional aggregates.
- **World Bank errors arrive as HTTP 200:** The World Bank API returns `[{message: ...}]` with status 200 on errors; check bodies with `check_wb_body()`. Fetch indicators for `country/all` (one request covers every region) and filter locally.
- **Go through `perform_json()`:** It catches HTTP errors (`httr2::req_error(is_error = \(resp) FALSE)`) and turns failures into `api_error` conditions with user-facing messages. Wikimedia APIs need `wikimedia_user_agent`.
- **Surface Errors in Carbon UI:** Display API timeouts, network failures, or empty search states using Carbon inline notifications or empty-state tiles instead of raw R error text.
- **Cache API Responses:** The country list is kept on disk for a day with `cached_daily()` (which keeps serving the old copy if a refresh fails); other responses use the in-memory `cachem` caches, so filter changes do not trigger redundant network requests.

## Workflow & Verification Rules
1. Never hardcode absolute local file paths; use `here::here()` or relative paths from the app root.
2. Keep API data-fetching and JSON-parsing logic in the `R/api_*.R` files (and their Python counterparts) as pure functions so they can be unit-tested without starting a server.
3. When adding a new filter or view, add a corresponding `testthat` test mocking the `httr2` response (or testing `shiny::testServer()`) to verify reactive updates.
4. Do not commit `.Renviron`, `rsconnect/` deployment secrets, or local cache files.
