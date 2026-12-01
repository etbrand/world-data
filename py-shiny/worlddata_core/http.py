# Generated copy of py-common/worlddata_core/http.py: edit that file, then run
# `python scripts/sync_shared.py` from the repository root.
"""Requests that return parsed JSON or raise an ApiError with a message for
the UI (r-shiny/R/api_utils.R's perform_json())."""

from typing import Any, Optional

import httpx

from .errors import ApiError

# Wikimedia (Wikipedia, Wikidata) asks API clients to identify themselves
# with contact details
WIKIMEDIA_USER_AGENT = (
    "WorldDataDashboard/0.1 "
    "(https://github.com/etbrand/world-data; demo app for the carbonite packages)"
)

# Tests replace this with an httpx.MockTransport; None sends real requests
TRANSPORT: Optional[httpx.BaseTransport] = None


def _capitalize(source: str) -> str:
    return source[:1].upper() + source[1:]


def perform_json(
    url: str,
    source: str,
    *,
    method: str = "GET",
    params: Optional[dict] = None,
    data: Optional[dict] = None,
    headers: Optional[dict] = None,
    timeout: float = 10,
) -> Any:
    """Send a request and return its parsed JSON body. Failures raise an
    ApiError naming `source` (e.g. "the World Bank API"). `timeout` is in
    seconds."""
    try:
        with httpx.Client(transport=TRANSPORT, timeout=timeout, follow_redirects=True) as client:
            resp = client.request(method, url, params=params, data=data, headers=headers)
    except httpx.HTTPError as e:
        raise ApiError(f"Couldn't reach {source}. Check your connection and try again.") from e

    try:
        body = resp.json()
    except ValueError:
        body = None

    status = resp.status_code
    if status >= 400:
        # Either {errors: [{message}]} or {message}
        detail = None
        if isinstance(body, dict):
            errors = body.get("errors")
            if isinstance(errors, list) and errors and isinstance(errors[0], dict):
                detail = errors[0].get("message")
            else:
                detail = body.get("message")

        if status == 429:
            message = f"Too many requests to {source}. Wait a few seconds and try again."
        elif status in (401, 403):
            message = f"{_capitalize(source)} rejected the API key."
        elif isinstance(detail, str) and detail:
            message = detail
        else:
            message = f"{_capitalize(source)} returned an error (HTTP {status})."
        raise ApiError(message, status)

    # Not JSON, e.g. a maintenance page served while an API is down
    if body is None:
        raise ApiError(f"{_capitalize(source)} isn't responding normally right now. Try again later.", status)
    return body
