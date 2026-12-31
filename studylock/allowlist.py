"""Decides whether a web address is allowed during lockdown."""

from urllib.parse import urlsplit


def host_of(url: str) -> str | None:
    """Return the lowercase host name of an https URL, or None if the URL is not acceptable."""
    try:
        parts = urlsplit(url.strip())
        host = (parts.hostname or "").lower().rstrip(".")
    except ValueError:
        return None
    if parts.scheme != "https" or not host:
        return None
    return host


def is_domain_allowed(url: str, allowed_domains: list[str]) -> bool:
    """True if the URL's host equals an allowed domain or is a subdomain of one.

    "pw.live.evil.com" and "evilpw.live" are rejected, because only a real
    dot-separated suffix counts as a subdomain.
    """
    host = host_of(url)
    if host is None:
        return False
    for entry in allowed_domains:
        domain = entry.lower().strip().rstrip(".")
        if domain and (host == domain or host.endswith("." + domain)):
            return True
    return False
