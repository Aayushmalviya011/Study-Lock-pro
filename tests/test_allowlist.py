import pytest

from studylock.allowlist import host_of, is_domain_allowed
from studylock.config import DEFAULT_ALLOWED_DOMAINS

ALLOWED = DEFAULT_ALLOWED_DOMAINS


@pytest.mark.parametrize("url", [
    "https://pw.live/",
    "https://www.pw.live/course",
    "https://www.physicswallah.com/",
    "https://gemini.google.com/app",
    "https://accounts.google.com/signin",
])
def test_allowed_urls(url):
    assert is_domain_allowed(url, ALLOWED)


@pytest.mark.parametrize("url", [
    "https://www.youtube.com/watch?v=1",
    "https://www.instagram.com/",
    "https://www.google.com/search?q=games",
    "https://pw.live.evil.com/",          # allowed name used as a prefix
    "https://evilpw.live/",               # no dot before the allowed name
    "https://pw.live@evil.com/",          # credentials trick: real host is evil.com
    "http://pw.live/",                    # plain http is refused
    "javascript:alert(1)",
    "https://[invalid/",                  # malformed address must not crash
    "",
])
def test_blocked_urls(url):
    assert not is_domain_allowed(url, ALLOWED)


def test_host_of_normalises_case_and_trailing_dot():
    assert host_of("https://WWW.PW.LIVE./x") == "www.pw.live"


def test_empty_allowlist_blocks_everything():
    assert not is_domain_allowed("https://pw.live/", [])
