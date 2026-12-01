"""The app's names and page text, as in the R version (r-shiny/R/).
The same as py-shiny/worlddata/content.py: keep them in step."""

APP_TITLE = "World Data Dashboard"

# The header's Region select: "World" set apart from the World Bank's
# regions, by code (r-shiny/R/api_countries.R)
WORLD_REGION = "World"
REGION_CHOICES = {
    WORLD_REGION: WORLD_REGION,
    "Regions": {
        "EAS": "East Asia & Pacific",
        "ECS": "Europe & Central Asia",
        "LCN": "Latin America & Caribbean",
        "MEA": "Middle East & North Africa",
        "NAC": "North America",
        "SAS": "South Asia",
        "SSF": "Sub-Saharan Africa",
    },
}

# Each page: its route, its name in the side nav and its icon, and the
# heading and lead at its top
PAGES = [
    {
        "route": "at-a-glance",
        "nav": "At a glance",
        "icon": "earth",
        "title": "At a glance",
        "lead": (
            "Headline figures for the region, a table of countries and territories, "
            "and a word cloud of official languages."
        ),
    },
    {
        "route": "social",
        "nav": "Social indicators",
        "icon": "events",
        "title": "Social indicators",
        "lead": (
            "Life expectancy, fertility, internet use, and urbanization across countries "
            "in the region. Data from the World Bank."
        ),
    },
    {
        "route": "economic",
        "nav": "Economic indicators",
        "icon": "finance",
        "title": "Economic indicators",
        "lead": (
            "GDP, inflation, economic growth, and unemployment across countries in the "
            "region. Data from the World Bank."
        ),
    },
    {
        "route": "compare",
        "nav": "Comparisons",
        "icon": "chart--bubble",
        "title": "Comparisons",
        "lead": (
            "Pick two World Bank indicators to see how they relate across the "
            "countries in the region. Each bubble is a country (or for "
            "the whole world, one of the World Bank's regions), sized by its "
            "population."
        ),
    },
    {
        "route": "about",
        "nav": "About",
        "icon": "information",
        "title": APP_TITLE,
        "lead": (
            "World Data Dashboard is a demo app that shows what the carbonite "
            "package can do. carbonite brings IBM's Carbon Design System to "
            "Shiny, and every input, tab, table, chart container, tile and "
            "accordion in this app is a carbonite component. The data comes "
            "from the World Bank, Wikidata and Wikipedia."
        ),
    },
]
