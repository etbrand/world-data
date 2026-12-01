# CLAUDE.md

## Project Overview
A demo application showcasing IBM Carbon Design System components (via our custom carbonite bindings packages) by building an interactive explorer of the world's countries. The same app is built three times, in folders named like the carbonite monorepo's packages (`../carbonite/r-shiny`, `py-shiny`, `py-dash`):
- `r-shiny/` — Shiny for R with `carbonite`: the complete app, and the reference the other two follow
- `py-shiny/` — Shiny for Python with `shiny-carbonite` (same function names as R, `id` for `inputId`)
- `py-dash/` — Dash with `dash-carbonite` (Dash components and conventions: `dc.Page`, `dc.Select(options=)`, callbacks)

Being ported: so far the Python versions have the page shell (header, Region select, side nav, each page's heading).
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
### `py-dash/`
- **Install:** `uv sync` (needs `../carbonite/py-dash` built: `npm run build` there) · **Run:** `uv run python app.py` (port 8772) · **Tests:** `uv run pytest`

## Architecture & Directory Structure
- `DESIGN.md`, this file and `README.md` — shared by all three versions
- `.github/workflows/r-shiny-deploy-check.yml` — checks `r-shiny/manifest.json` (Posit Connect Cloud) on pull requests that touch `r-shiny/`. Regenerate it after adding, removing or changing files in `r-shiny/` (`rsconnect::writeManifest(appDir = ".", appPrimaryDoc = "app.R")` from `r-shiny/`, with rsconnect installed by `renv::install("rsconnect")`, not snapshotted)
- `shared/` — what all three versions share, kept as one source and **copied** into each app (Posit Connect Cloud deploys one folder, so each app must be self-contained). Edit `shared/`, never the copies, then run `python scripts/sync_shared.py` from the repo root; `.github/workflows/shared-sync-check.yml` fails pull requests whose copies are stale (`--check`). `scripts/sync_shared.py`'s `TARGETS` lists each copy.
  - `shared/content.json` — the app's text: app title, regions (code, full name, short name for the header), and each page's route, nav label, icon, title and lead. `{framework}` is filled in by each app (`Shiny`, `Shiny for Python`, `Dash`). Copies: `r-shiny/inst/content.json`, `py-*/worlddata/content.json`. Move fixed text here as pages are ported (chart titles and questions, error messages); text built from data (captions with counts) stays in code, with tests in each version checking it reads the same.
  - `shared/www/` — `styles.css` and the icons. Copies: `r-shiny/www/`, `py-shiny/www/`, `py-dash/assets/`.
### `r-shiny/`
- `R/aaa_content.R` — reads `inst/content.json` into `content`, with `page_title()`/`page_lead()`; named `aaa_` so it's sourced first (R sources files alphabetically and others use `content` at load). `world_region`, `wb_regions` and `region_choices` (`R/api_countries.R`) are built from it.
- `app.R` — Main application entry point assembling the Carbon UI shell (`cds-header`, side nav, grid layout) and top-level server logic
- `R/api_countries.R` — the country list (World Bank economies joined with Wikidata details) and region filtering
- `R/api_worldbank.R`, `R/api_wikidata.R`, `R/api_wikipedia.R` — `httr2` clients for each API; `R/api_utils.R` — shared caching and error handling
- `R/mod_*.R` — Modular Shiny UI and server pairs (e.g., `mod_social.R`, `mod_indicators.R`, `mod_data_status.R`)
- `www/` — Custom app-specific static assets, favicons, or minor layout overrides. Link to them as `www/<file>` (the resource path `ui()` registers), never `<file>` at the root: Shiny only serves `www/` at the root when started on the app folder, so root links break when the app runs from an IDE or an app object.
- `tests/testthat/` — Unit tests for API response parsing, reactive module logic (`shiny::testServer()`), and `shinytest2` browser tests
### `py-shiny/` and `py-dash/`
- `app.py` — the entry point; `worlddata/` — the app's modules (`content.py`: reads `content.json` into `APP_TITLE`, `WORLD_REGION`, `REGION_CHOICES` and `PAGES`, filling in `{framework}`; `ui.py` / `layout.py`: the page shell); `tests/` — pytest
- `worlddata/content.py` is the same in both apps apart from `FRAMEWORK`. No other Python code is shared yet: when the API layer is ported, decide between a `py-common/` package installed by relative path (if Connect Cloud's GitHub deploy has the whole repo) or synced copies like `shared/`.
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
