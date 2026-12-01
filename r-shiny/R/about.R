# The About page. Its prose is inst/about.md (Markdown) and its structured
# parts content$about, copies of the repository's shared/ files (edit those,
# then run `python scripts/sync_shared.py` from the repository root). The
# Python versions read them in py-common's worlddata_core/about.py.

about_content <- content$about

# about.md's parts, by "# " heading: list(intro = Markdown before the first
# "## ", items = list(list(title, body), ...)), without HTML comments. As
# Python's parse_about().
parse_about <- function(text) {
  text <- gsub("(?s)<!--.*?-->", "", paste(text, collapse = "\n"), perl = TRUE)
  parts <- list()
  part <- NULL
  item <- NULL
  lines <- character()
  flush <- function() {
    body <- trimws(paste(lines, collapse = "\n"))
    if (!is.null(item)) {
      parts[[part]]$items[[length(parts[[part]]$items) + 1]] <<- list(title = item, body = body)
    } else if (!is.null(part)) {
      parts[[part]]$intro <<- body
    }
  }
  for (line in strsplit(text, "\n", fixed = TRUE)[[1]]) {
    if (startsWith(line, "# ") || startsWith(line, "## ")) {
      flush()
      lines <- character()
      if (startsWith(line, "# ")) {
        part <- trimws(substring(line, 3))
        item <- NULL
        parts[[part]] <- list(intro = "", items = list())
      } else {
        item <- trimws(substring(line, 4))
      }
    } else {
      lines <- c(lines, line)
    }
  }
  flush()
  parts
}

# about.md's parts (parse_about()), filled in
about_text <- function() {
  path <- system.file("about.md", package = "worlddata")
  parts <- parse_about(readLines(path, encoding = "UTF-8", warn = FALSE))
  lapply(parts, function(part) {
    list(
      intro = content_text(part$intro),
      items = lapply(part$items, function(i) list(title = i$title, body = content_text(i$body)))
    )
  })
}

# Markdown as HTML, in a div that spaces its paragraphs and lists
# (.about-text in styles.css). Every link opens in a new tab.
about_markdown <- function(text, class = NULL) {
  html <- as.character(shiny::markdown(text))
  html <- gsub(
    "<a href=", "<a target=\"_blank\" rel=\"noopener noreferrer\" href=",
    html,
    fixed = TRUE
  )
  htmltools::div(class = paste(c("about-text", class), collapse = " "), htmltools::HTML(html))
}

# Clickable tile linking to an external site
about_link_tile <- function(title, icon, description, href) {
  carbonite::carbon_tile(
    tile_title(title, icon, level = "h3"),
    htmltools::p(description),
    htmltools::p(
      class = "about-tile-link with-icon",
      htmltools::span(sub("^https://", "", href)),
      carbonite::carbon_icon("launch", title = about_content$new_tab)
    ),
    href = href,
    target = "_blank",
    rel = "noopener noreferrer",
    class = "about-tile"
  )
}

external_link <- function(text, href) {
  htmltools::a(
    text,
    href = href,
    target = "_blank",
    rel = "noopener noreferrer"
  )
}

# The APIs the app calls, for the structured list on the About page
data_sources <- function() {
  sources <- about_content$sources
  data.frame(
    source = I(lapply(sources, function(s) external_link(s$source, s$href))),
    provides = vapply(sources, `[[`, "", "provides"),
    updates = vapply(sources, `[[`, "", "updates")
  )
}

# Static tile describing one aspect of the data
about_info_tile <- function(title, icon, ...) {
  carbonite::carbon_tile(
    tile_title(title, icon, level = "h3"),
    ...,
    class = "about-tile"
  )
}

about_panel <- function() {
  half <- c(sm = 4, md = 8, lg = 8)
  third <- c(sm = 4, md = 8, lg = 5)
  # The data tiles' widths, in order: the last one has the most text
  tile_widths <- list(third, third, c(sm = 4, md = 8, lg = 6))
  sections <- about_content$sections
  text <- about_text()
  usage <- text[[sections$usage]]
  data <- text[[sections$data]]

  # Each part has its own grid, so section spacing and the gap between tile
  # rows don't add up (DESIGN.md)
  carbonite::carbon_panel(
    "about",
    # Intro -------------------------------------------------------------------
    carbonite::carbon_grid(
      carbonite::carbon_column(
        width = 16,
        page_heading(
          page_title("about"),
          page_lead("about"),
          tags = carbonite::carbon_tag(about_content$tag, type = "blue")
        )
      )
    ),
    carbonite::carbon_grid(
      row_gap = 7,
      lapply(about_content$links, function(link) {
        carbonite::carbon_column(
          width = half,
          about_link_tile(link$title, link$icon, content_text(link$description), link$href)
        )
      })
    ),

    # Using the app -----------------------------------------------------------
    page_section(
      carbonite::carbon_column(
        width = 16,
        section_heading(sections$usage),
        do.call(
          carbonite::carbon_accordion,
          lapply(seq_along(usage$items), function(i) {
            item <- usage$items[[i]]
            carbonite::carbon_accordion_item(
              item$title,
              open = i == 1,
              about_markdown(item$body)
            )
          })
        )
      )
    ),

    # About the data ----------------------------------------------------------
    page_section(
      carbonite::carbon_column(
        width = 16,
        section_heading(sections$data),
        about_markdown(data$intro, class = "prose"),
        htmltools::h3(
          sections$sources,
          class = "subsection-heading cds--type-heading-03"
        ),
        carbonite::carbon_structured_list(
          data_sources(),
          columns = unlist(about_content$source_columns)
        )
      )
    ),
    # A group within the section: a row of tiles below the list
    carbonite::carbon_grid(
      row_gap = 7,
      class = "page-group",
      lapply(seq_along(data$items), function(i) {
        item <- data$items[[i]]
        carbonite::carbon_column(
          width = tile_widths[[i]],
          about_info_tile(item$title, about_content$tiles[[item$title]], about_markdown(item$body))
        )
      })
    )
  )
}
