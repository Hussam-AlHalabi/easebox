"""Validation of links that users submit.

The server fetches whatever address it is given, so this module is the first
line of defence against server-side request forgery (SSRF): only plain web
links to public hosts are accepted.
"""

import ipaddress
import re
import socket
from urllib.parse import urlsplit, urlunsplit

from app.core.errors import AppError

MAX_URL_LENGTH = 2048
_ALLOWED_SCHEMES = frozenset({"http", "https"})
_ALLOWED_PORTS = frozenset({80, 443})
_URL_IN_TEXT = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
_HAS_SCHEME = re.compile(r"^[a-z][a-z0-9+.\-]*:(?!\d)", re.IGNORECASE)
_TRAILING_PUNCTUATION = ".,;:!?)]}'\""


def _invalid(message: str = "That doesn't look like a link. Paste the full address.") -> AppError:
    return AppError(400, "invalid_url", message)


def extract_url(text: str) -> str:
    """Find the web address inside pasted or shared text.

    Share sheets often send a sentence plus a link ("Check this out
    https://..."), so the first address in the text wins. A bare host such as
    ``youtu.be/abc`` is accepted and treated as ``https``.

    Raises:
        AppError: If the text contains nothing that looks like a link.
    """
    candidate = text.strip()
    match = _URL_IN_TEXT.search(candidate)
    if match:
        return match.group(0).rstrip(_TRAILING_PUNCTUATION)
    is_bare_host = "." in candidate and not any(char.isspace() for char in candidate)
    if is_bare_host and not _HAS_SCHEME.match(candidate):
        return f"https://{candidate}"
    raise _invalid()


def normalize_url(text: str, *, allow_private_hosts: bool = False) -> str:
    """Return a cleaned-up ``http(s)`` link, or raise if the input is unsafe.

    Raises:
        AppError: If the link is malformed, too long, or uses a disallowed
            scheme, port, or embedded credentials.
    """
    url = extract_url(text)
    if len(url) > MAX_URL_LENGTH:
        raise _invalid("That link is too long.")

    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError as exc:
        raise _invalid() from exc

    scheme = parts.scheme.lower()
    if scheme not in _ALLOWED_SCHEMES or not parts.hostname:
        raise _invalid()
    if parts.username is not None or parts.password is not None:
        raise _invalid("Links with a username or password are not accepted.")
    if port is not None and port not in _ALLOWED_PORTS and not allow_private_hosts:
        raise _invalid("Links with a custom port are not accepted.")

    # Fragments never reach the server, so drop them.
    return urlunsplit((scheme, parts.netloc, parts.path, parts.query, ""))


def hostname_of(url: str) -> str:
    """Return the lower-cased host of a link, or an empty string."""
    return (urlsplit(url).hostname or "").lower()


def _is_public_address(raw_address: str) -> bool:
    address = ipaddress.ip_address(raw_address.split("%", 1)[0])
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
        address = address.ipv4_mapped
    return address.is_global


def ensure_public_host(hostname: str) -> None:
    """Reject hosts that resolve to private, loopback, or reserved addresses.

    This performs a blocking DNS lookup, so call it from a worker thread.

    Raises:
        AppError: If the host cannot be resolved or is not publicly routable.
    """
    try:
        results = socket.getaddrinfo(hostname, None, type=socket.SOCK_STREAM)
    except (socket.gaierror, UnicodeError) as exc:
        raise AppError(
            400, "unknown_host", "We couldn't find that website. Check the link and try again."
        ) from exc

    addresses = {str(result[4][0]) for result in results}
    if not addresses or not all(_is_public_address(address) for address in addresses):
        raise AppError(400, "blocked_host", "That address can't be used here.")
