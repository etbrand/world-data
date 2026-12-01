"""The app's text, from worlddata_core (shared with the other versions)."""

from worlddata_core.content import APP_TITLE, CONTENT, REGION_GROUP_LABEL, REGION_SHORT_NAMES, WORLD_REGION, pages

# This version's framework, for {framework} in the text
FRAMEWORK = "Shiny for Python"

__all__ = ["APP_TITLE", "WORLD_REGION", "REGION_CHOICES", "PAGES", "VIEW"]

# The header's Region select: "World" set apart from the World Bank's
# regions, by code, with the short names that fit the header
REGION_CHOICES: dict = {WORLD_REGION: WORLD_REGION, REGION_GROUP_LABEL: REGION_SHORT_NAMES}

# Each page: route, nav label, icon, and its title and lead
PAGES: list[dict] = pages(FRAMEWORK)

# The Countries/Regions switcher's labels
VIEW: dict = CONTENT["view"]
