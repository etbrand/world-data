# Named aaa_ so it is sourced first: R sources a package's files in
# alphabetical order, and api_countries.R and others use `content` at load.

# Text shared with the Python versions of the app: inst/content.json, a copy
# of the repository's shared/content.json (edit that one, then run
# `python scripts/sync_shared.py` from the repository root).

# This version's framework, for {framework} in the text
content_framework <- "Shiny"

# `x` without its "_comment" (or any "_"-prefixed) entries, at any depth:
# notes for whoever edits the file, which the app never shows
drop_comments <- function(x) {
  if (!is.list(x)) {
    return(x)
  }
  if (!is.null(names(x))) {
    x <- x[!startsWith(names(x), "_")]
  }
  lapply(x, drop_comments)
}

# The parsed file. simplifyVector = FALSE keeps JSON's lists as lists, so a
# page is `content$pages[[i]]$title` whatever the fields hold.
content <- drop_comments(jsonlite::read_json(
  system.file("content.json", package = "worlddata"),
  simplifyVector = FALSE
))

# `text` with its placeholders filled in
content_text <- function(text) {
  gsub("{framework}", content_framework, text, fixed = TRUE)
}

# The page with route `route`
content_page <- function(route) {
  for (page in content$pages) {
    if (identical(page$route, route)) {
      return(page)
    }
  }
  stop(sprintf("No page with route \"%s\" in content.json.", route))
}

# A page's title and lead, with placeholders filled in
page_title <- function(route) content_text(content_page(route)$title)
page_lead <- function(route) content_text(content_page(route)$lead)
