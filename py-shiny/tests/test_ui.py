from worlddata.content import APP_TITLE, PAGES
from worlddata.ui import app_ui


def rendered() -> str:
    return str(app_ui())


def test_the_tab_shows_the_app_name():
    assert f"<title>{APP_TITLE}</title>" in rendered()


def test_every_page_has_a_nav_item_and_a_panel_with_its_heading():
    html = rendered()
    for page in PAGES:
        assert f'href="#{page["route"]}"' in html
        assert f'id="{page["route"]}"' in html
        assert page["title"] in html


def test_the_first_page_is_shown_first():
    assert 'id="at-a-glance" class="carbon-panel active"' in rendered().replace("\n", " ")


def test_the_header_has_the_region_select_with_world_selected():
    html = rendered()
    assert 'id="region"' in html
    assert "East Asia &amp; Pacific" in html


def test_framework_placeholder_is_filled_in():
    about = next(p for p in PAGES if p["route"] == "about")
    assert "Carbon Design System to Shiny for Python," in about["lead"]
    assert "{" not in about["lead"]


def test_the_about_page_renders_its_markdown():
    html = rendered()
    assert "<strong>World</strong>" in html
    assert "Select the button next to a country&#39;s name" in html or "Select the button next to a country's name" in html
    assert '<a target="_blank" rel="noopener noreferrer" href="https://data.worldbank.org">World Bank</a>' in html
    assert "bindings for Shiny for Python that" in html
    assert "page-group" in html
