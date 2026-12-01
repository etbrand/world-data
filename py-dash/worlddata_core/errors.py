# Generated copy of py-common/worlddata_core/errors.py: edit that file, then run
# `python scripts/sync_shared.py` from the repository root.
"""Errors with messages for the UI (r-shiny/R/api_utils.R's api_error())."""

import logging
from contextlib import contextmanager
from typing import Iterator, Optional

log = logging.getLogger("worlddata_core")


class ApiError(Exception):
    """An API request failed. Its message is meant for the app's users, shown
    in a Carbon notification instead of a traceback. `status` is the HTTP
    status, when there is one."""

    def __init__(self, message: str, status: Optional[int] = None):
        super().__init__(message)
        self.message = message
        self.status = status


@contextmanager
def as_api_error(message: str) -> Iterator[None]:
    """Turn any error that isn't already an ApiError into one with `message`
    (logging the original), so a response in an unexpected shape shows a
    message in the UI rather than a traceback."""
    try:
        yield
    except ApiError:
        raise
    except Exception as e:
        log.warning("Unexpected error (%s): %s", message, e)
        raise ApiError(message) from e
