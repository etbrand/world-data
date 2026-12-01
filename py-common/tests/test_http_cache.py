import pickle
import time

import httpx
import pytest

from worlddata_core import cache
from worlddata_core.cache import MemoryCache, cached, cached_daily, disk_cache_dir
from worlddata_core.errors import ApiError, as_api_error
from worlddata_core.http import perform_json

URL = "https://api.example.com/things"
SOURCE = "the Example API"


# perform_json -----------------------------------------------------------------


def test_returns_the_parsed_body(respond):
    respond(lambda r: {"a": 1})
    assert perform_json(URL, SOURCE) == {"a": 1}


def test_api_error_messages_are_passed_on(respond):
    respond(lambda r: httpx.Response(400, json={"errors": [{"message": "Bad region."}]}))
    with pytest.raises(ApiError, match="Bad region.") as e:
        perform_json(URL, SOURCE)
    assert e.value.status == 400


def test_rate_limits_and_rejected_keys_get_friendly_messages(respond):
    respond(lambda r: httpx.Response(429))
    with pytest.raises(ApiError, match="Too many requests to the Example API"):
        perform_json(URL, SOURCE)

    respond(lambda r: httpx.Response(401))
    with pytest.raises(ApiError, match="The Example API rejected the API key"):
        perform_json(URL, SOURCE)


def test_other_http_errors_say_which_api_and_status(respond):
    respond(lambda r: httpx.Response(503))
    with pytest.raises(ApiError, match=r"The Example API returned an error \(HTTP 503\)") as e:
        perform_json(URL, SOURCE)
    assert e.value.status == 503


def test_a_page_that_isnt_json_is_an_api_error(respond):
    respond(lambda r: httpx.Response(200, text="<html><body>Down for maintenance</body></html>"))
    with pytest.raises(ApiError, match="The Example API isn't responding normally right now."):
        perform_json(URL, SOURCE)


def test_network_failures_are_api_errors(respond):
    def fail(request):
        raise httpx.ConnectError("refused", request=request)

    respond(fail)
    with pytest.raises(ApiError, match="Couldn't reach the Example API. Check your connection"):
        perform_json(URL, SOURCE)


def test_as_api_error_turns_unexpected_errors_into_api_errors(caplog):
    with pytest.raises(ApiError, match="^Couldn't read it.$"):
        with as_api_error("Couldn't read it."):
            raise IndexError("subscript out of bounds")
    assert "subscript out of bounds" in caplog.text

    # ApiErrors keep their own message
    with pytest.raises(ApiError, match="^Busy.$"):
        with as_api_error("Couldn't read it."):
            raise ApiError("Busy.")


# Memory cache -------------------------------------------------------------------


def test_cached_fetches_once_then_returns_the_cached_value():
    calls = []

    def fetch():
        calls.append(1)
        return "value"

    assert cached("thing", fetch) == "value"
    assert cached("thing", fetch) == "value"
    assert len(calls) == 1


def test_errors_are_not_cached_so_the_next_call_tries_again():
    fail = True

    def fetch():
        if fail:
            raise ApiError("down")
        return "value"

    with pytest.raises(ApiError):
        cached("thing", fetch)
    fail = False
    assert cached("thing", fetch) == "value"


def test_entries_expire(monkeypatch):
    c = MemoryCache(max_age=10)
    now = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    c.set("k", "v")
    now[0] += 5
    assert c.get("k") == "v"
    now[0] += 6
    assert c.get("k", None) is None


# Daily disk cache -----------------------------------------------------------------


def store_copy(value, hours: float):
    """A copy of "thing" fetched `hours` ago."""
    path = cache._disk_path("thing")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pickle.dumps({"fetched_at": time.time() - hours * 3600, "value": value}))


def test_a_fresh_copy_is_used_without_fetching():
    store_copy("old", hours=1)
    assert cached_daily("thing", lambda: pytest.fail("fetched")) == "old"


def test_a_copy_older_than_a_day_is_refreshed():
    store_copy("old", hours=25)
    assert cached_daily("thing", lambda: "new") == "new"
    # And the new copy is kept
    assert cached_daily("thing", lambda: pytest.fail("fetched")) == "new"


def test_a_failed_refresh_keeps_using_the_old_copy(caplog):
    store_copy("old", hours=25)

    def fail():
        raise ApiError("down")

    assert cached_daily("thing", fail) == "old"
    assert "Couldn't refresh cached data (down)" in caplog.text


def test_with_no_copy_a_failure_is_raised():
    def fail():
        raise ApiError("down")

    with pytest.raises(ApiError, match="down"):
        cached_daily("thing", fail)


def test_the_disk_cache_folder_follows_the_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("WORLDDATA_CACHE_DIR", str(tmp_path / "elsewhere"))
    assert disk_cache_dir() == tmp_path / "elsewhere"
