# Country profile, shown in a modal when a country's name is clicked in the
# Country list table. A first version: key facts, the flag and the Wikipedia
# summary. Charts can come later.

# Key facts for one country (a one-row data frame from fetch_data()), as
# label/value rows. Missing values show as a dash, like the table.
country_facts <- function(country) {
  facts <- c(
    region = format_missing(country$region),
    capital = format_missing(country$capital),
    population = format_number(country$population),
    area = if (is.na(country$area)) {
      missing_label
    } else {
      paste(format_number(country$area), "km²")
    },
    languages = format_missing(country$languages),
    gini = format_missing(country$gini)
  )
  # The facts' names (shared/content.json)
  labels <- unlist(content$profile$facts)
  data.frame(fact = unname(labels[names(facts)]), value = unname(facts))
}

country_profile_modal <- function(country) {
  summary <- tryCatch(
    fetch_wikipedia_summaries(wikipedia_title(country$wikipedia)),
    api_error = function(e) NULL
  )

  text <- content$profile
  carbonite::carbon_modal(
    title = country$name,
    label = text$label,
    size = "md",
    footer = carbonite::carbon_modal_close_button(text$close, kind = "primary"),
    htmltools::div(
      class = "country-profile",
      if (!is.na(country$flag)) {
        htmltools::img(
          class = "country-profile__flag",
          src = country$flag,
          alt = sprintf("Flag of %s", country$name)
        )
      },
      carbonite::carbon_structured_list(
        country_facts(country),
        columns = c(fact = text$facts_heading, value = ""),
        condensed = TRUE
      ),
      htmltools::h3(
        text$overview,
        class = "country-profile__heading cds--type-heading-02"
      ),
      wikipedia_details(summary, country$name)
    )
  )
}
