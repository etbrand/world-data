# World Bank Indicators API (https://datahelpdesk.worldbank.org): yearly
# development indicators per country. No key needed.
#
# Each indicator is fetched for all countries at once (one cached request
# covers every region) and joined to the country list (R/api_countries.R)
# by ISO3 code. The responses include the World Bank's aggregates (regions,
# income groups, "WLD" for the world), which the joins leave out.

worldbank_api_url <- "https://api.worldbank.org/v2"
worldbank_api_name <- "the World Bank API"

# Indicators the app uses, by key: id (the World Bank's code), label, log (a
# log-scale axis, for indicators spanning orders of magnitude) and, for
# those left out of the Comparisons selects, scatter = FALSE. From the text
# shared with the Python versions (shared/content.json, R/aaa_content.R).
wb_indicators <- content$indicators

# Named vector for the scatter's select inputs: label = key
wb_indicator_choices <- function() {
  shown <- Filter(\(x) !isFALSE(x$scatter), wb_indicators)
  stats::setNames(names(shown), vapply(shown, `[[`, "", "label"))
}

# The API answers with HTTP 200 even for errors, as [{message: [...]}];
# data comes as [metadata, rows]. Signals an api_error for the former.
check_wb_body <- function(body) {
  # Anything but [{page info}, [rows]] is an error, including a body that
  # isn't a list at all
  header <- if (is.list(body) && length(body) >= 1 && is.list(body[[1]])) body[[1]]
  if (length(body) < 2 || !is.list(header) || !is.null(header$message)) {
    detail <- if (is.list(header$message) && is.list(header$message[[1]])) header$message[[1]]$value
    stop(api_error(paste0(
      "The World Bank API returned an error",
      if (!is.null(detail)) paste0(": ", detail) else "."
    )))
  }
  invisible(body)
}

parse_wb_indicator <- function(body) {
  check_wb_body(body)

  # Missing values are JSON null (or an empty object)
  field <- function(x, default) if (length(x) == 0) default else x
  rows <- body[[2]]
  out <- data.frame(
    iso3 = vapply(rows, \(x) field(x$countryiso3code, ""), ""),
    year = vapply(rows, \(x) as.integer(x$date), integer(1)),
    value = vapply(rows, \(x) as.numeric(field(x$value, NA_real_)), numeric(1))
  )
  # Aggregates like "Arab World" sometimes have no code
  out[nzchar(out$iso3) & !is.na(out$value), , drop = FALSE]
}

# Most recent available value of indicator `key` (a name of wb_indicators)
# for every country: data frame of iso3, year, value
fetch_wb_indicator <- function(key) {
  indicator <- wb_indicators[[key]]
  if (is.null(indicator)) {
    stop(api_error(sprintf("Unknown indicator \"%s\".", key)))
  }

  cached(paste("worldbank", indicator$id), cache = wb_cache, function() {
    # mrnev = most recent non-empty value per country: ~270 countries and
    # aggregates. But for some indicators (GDP) the API ignores it when
    # per_page is 1000, returning aggregates' whole history (~17,500 rows
    # over 18 pages, so the world's figure was never fetched); with bigger
    # pages it doesn't. Ask for big pages, fetch any further ones, and keep
    # each country's latest value either way.
    request_page <- function(page) {
      httr2::request(worldbank_api_url) |>
        httr2::req_url_path_append("country", "all", "indicator", indicator$id) |>
        httr2::req_url_query(format = "json", mrnev = 1, per_page = 20000, page = page) |>
        perform_json(worldbank_api_name, timeout = worldbank_timeout)
    }

    as_api_error({
      first <- request_page(1)
      pages <- c(list(first), lapply(seq_len(max(0, wb_page_count(first) - 1)) + 1, request_page))
      out <- latest_values(do.call(rbind, lapply(pages, parse_wb_indicator)))
      rownames(out) <- NULL
      out
    }, wb_unreadable_message)
  })
}

# Seconds to wait for a World Bank response: a request the API hasn't
# answered recently can take tens of seconds (27s seen)
worldbank_timeout <- 60

# For a World Bank response in a shape the app can't read
wb_unreadable_message <- "The World Bank API sent data the app couldn't read. Try again later."

# Yearly values of indicator `key` for every country from `start` to `end`:
# data frame of iso3, year, value (only years with a value). About 7,000
# rows for 2000-2025, which fit on one page; any further pages are fetched
# too.
fetch_wb_history <- function(key, start = 2000, end = as.integer(format(Sys.Date(), "%Y"))) {
  indicator <- wb_indicators[[key]]
  if (is.null(indicator)) {
    stop(api_error(sprintf("Unknown indicator \"%s\".", key)))
  }

  cached(paste("worldbank history", indicator$id, start, end), cache = wb_cache, function() {
    request_page <- function(page) {
      httr2::request(worldbank_api_url) |>
        httr2::req_url_path_append("country", "all", "indicator", indicator$id) |>
        httr2::req_url_query(
          format = "json",
          date = paste0(start, ":", end),
          per_page = 20000,
          page = page
        ) |>
        perform_json(worldbank_api_name, timeout = worldbank_timeout)
    }

    as_api_error({
      first <- request_page(1)
      pages <- c(list(first), lapply(seq_len(max(0, wb_page_count(first) - 1)) + 1, request_page))
      do.call(rbind, lapply(pages, parse_wb_indicator))
    }, wb_unreadable_message)
  })
}

# Number of pages in a World Bank response, from its metadata
wb_page_count <- function(body) {
  pages <- suppressWarnings(as.integer(body[[1]]$pages))
  if (length(pages) == 1 && !is.na(pages)) pages else 1L
}

# Join two indicators to `countries` (which needs name, iso3 and population).
# Keeps every country with an ISO3 code, in name order, with NA where an
# indicator is missing: the chart's points then stay in the same order when
# the indicators change, so ECharts can animate each one to its new place.
indicator_scatter_data <- function(countries, x, y) {
  names(x) <- c("iso3", "x_year", "x")
  names(y) <- c("iso3", "y_year", "y")

  out <- countries[!is.na(countries$iso3), c("name", "iso3", "population"), drop = FALSE]
  out <- merge(out, x, by = "iso3", all.x = TRUE)
  out <- merge(out, y, by = "iso3", all.x = TRUE)
  out <- out[order(out$name), , drop = FALSE]
  rownames(out) <- NULL
  out
}

# Rows with both indicators, i.e. the points that are drawn
has_both <- function(data) {
  !is.na(data$x) & !is.na(data$y)
}
