"""World Data Dashboard's data layer, shared by its Python versions
(py-shiny/ and py-dash/): the port of r-shiny/R/api_*.R.

- content: the app's text and settings (content.json, a copy of shared/)
- worldbank, wikidata, wikipedia: a client for each API
- countries: the country list (World Bank economies with Wikidata details)
- cache, http, errors: caching, requests, and errors with messages for the UI
"""
