import dash

from worlddata.content import PAGES, WORLD_REGION
from worlddata.layout import path, region_options


def test_every_page_is_registered_in_order_with_its_icon():
    # Importing the app registers the pages
    import app  # noqa: F401

    registered = sorted(dash.page_registry.values(), key=lambda p: p["order"])
    assert [p["name"] for p in registered] == [p["nav"] for p in PAGES]
    assert [p["path"] for p in registered] == ["/", "/social", "/economic", "/compare", "/about"]
    assert [p["icon"] for p in registered] == [p["icon"] for p in PAGES]


def test_the_first_page_is_the_root():
    assert path(PAGES[0]["route"]) == "/"
    assert path("about") == "/about"


def test_region_options_put_world_first_then_the_regions_as_a_group():
    options = region_options()
    assert options[0] == {"label": WORLD_REGION, "value": WORLD_REGION}
    assert options[1]["label"] == "Regions"
    assert {"label": "East Asia & Pacific", "value": "EAS"} in options[1]["options"]
    assert len(options[1]["options"]) == 7


def test_framework_placeholder_is_filled_in():
    about = next(p for p in PAGES if p["route"] == "about")
    assert "Carbon Design System to Dash," in about["lead"]
    assert "{" not in about["lead"]
