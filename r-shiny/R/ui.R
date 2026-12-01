ui <- function() {
  shiny::addResourcePath("www", system.file("www", package = "worlddata"))
  carbonite::carbon_page(
    title = content$app$title,
    logo = app_logo(),
    header_content = carbonite::carbon_select(
      inputId = "region",
      choices = region_choices,
      selected = world_region,
      size = "sm",
      `aria-label` = "Region",
      class = "header-region"
    ),
    # A link per page, in content.json's order, with its label and icon
    sidebar = do.call(
      carbonite::carbon_sidebar,
      lapply(content$pages, \(page) {
        carbonite::carbon_nav_item(page$route, page$nav, icon = page$icon)
      })
    ),
    carbonite::carbon_panel(
      "at-a-glance",
      htmltools::tags$head(
        htmltools::tags$link(rel = "stylesheet", href = "www/styles.css?v=18"),
        # Bump `v` when the icon changes
        htmltools::tags$link(
          rel = "shortcut icon",
          href = "www/favicon.svg?v=6"
        ),
        htmltools::tags$link(
          rel = "icon",
          type = "image/svg+xml",
          href = "www/favicon.svg?v=6"
        ),
        htmltools::tags$link(
          rel = "apple-touch-icon",
          href = "www/apple-touch-icon.png?v=6"
        )
      ),
      mod_data_status_ui("status_glance"),
      carbonite::carbon_grid(
        carbonite::carbon_column(
          width = 16,
          page_heading(page_title("at-a-glance"), page_lead("at-a-glance"))
        )
      ),
      # Its own grid: a grid inside a grid column would be indented
      mod_glance_ui("glance"),
      carbonite::carbon_grid(
        carbonite::carbon_column(
          width = 16,
          carbonite::carbon_tabs(
            "countries_tabs",
            carbonite::carbon_tab(
              "country_list",
              tab_label("Country list", "table"),
              # tab-content: space below the tabs (DESIGN.md)
              htmltools::div(
                class = "tab-content country-list-columns",
                # The country name is always the first column, so it isn't
                # an option here (see table_column_names())
                carbonite::carbon_multiselect(
                  inputId = "columns",
                  label = "Table columns",
                  choices = c(
                    "Capital" = "capital",
                    "Population" = "population",
                    "Area" = "area",
                    "Languages" = "languages",
                    "Gini index" = "gini",
                    # Last, so the flag is the right-most column
                    "Flag" = "flag"
                  ),
                  selected = c("capital", "population", "gini", "flag")
                )
              ),
              carbonite::carbon_table_output(
                "table",
                initial_columns = c(
                  "Name",
                  "Capital",
                  "Population",
                  "Gini index",
                  "Flag"
                ),
                size = "sm"
              )
            ),
            carbonite::carbon_tab(
              "languages",
              tab_label("Languages", "language"),
              htmltools::div(
                class = "tab-content",
                echarts4r::echarts4rOutput("language_cloud", height = "600px")
              )
            )
          )
        )
      )
    ),
    carbonite::carbon_panel(
      "social",
      mod_data_status_ui("status_social"),
      mod_social_ui("social")
    ),
    carbonite::carbon_panel(
      "economic",
      mod_data_status_ui("status_economic"),
      mod_economic_ui("economic")
    ),
    carbonite::carbon_panel(
      "compare",
      mod_data_status_ui("status_compare"),
      mod_indicators_ui("indicators")
    ),
    about_panel()
  )
}
