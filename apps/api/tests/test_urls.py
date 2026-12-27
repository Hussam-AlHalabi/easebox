import socket

import pytest
from app.core.errors import AppError
from app.core.urls import ensure_public_host, extract_url, normalize_url


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("https://youtu.be/abc123", "https://youtu.be/abc123"),
        ("  https://www.tiktok.com/@a/video/1  ", "https://www.tiktok.com/@a/video/1"),
        ("Check this out! https://vm.tiktok.com/ZM123/ so good", "https://vm.tiktok.com/ZM123/"),
        ("Watch (https://example.com/v/1).", "https://example.com/v/1"),
        ("youtu.be/abc123", "https://youtu.be/abc123"),
    ],
)
def test_extract_url_finds_the_link(text: str, expected: str) -> None:
    assert extract_url(text) == expected


@pytest.mark.parametrize("text", ["", "   ", "hello there", "not a link at all"])
def test_extract_url_rejects_text_without_a_link(text: str) -> None:
    with pytest.raises(AppError) as error:
        extract_url(text)
    assert error.value.code == "invalid_url"


def test_normalize_url_drops_fragment_and_lowercases_scheme() -> None:
    assert normalize_url("HTTPS://Example.com/watch?v=1#t=10") == "https://Example.com/watch?v=1"


@pytest.mark.parametrize(
    "url",
    [
        "ftp://example.com/file.mp4",
        "file:///etc/passwd",
        "javascript:alert(1)",
        "https://user:secret@example.com/video",
        "https://example.com:8443/video",
        "https://" + "a" * 3000 + ".com",
    ],
)
def test_normalize_url_rejects_unsafe_links(url: str) -> None:
    with pytest.raises(AppError) as error:
        normalize_url(url)
    assert error.value.status_code == 400


def test_custom_ports_are_allowed_only_in_test_mode() -> None:
    assert normalize_url("http://127.0.0.1:9000/a.mp4", allow_private_hosts=True)


@pytest.mark.parametrize(
    "address",
    [
        "127.0.0.1",
        "10.0.0.5",
        "192.168.1.10",
        "169.254.169.254",
        "::1",
        "::ffff:10.0.0.1",
        "0.0.0.0",
    ],
)
def test_private_and_reserved_addresses_are_blocked(
    address: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    family = socket.AF_INET6 if ":" in address else socket.AF_INET
    monkeypatch.setattr(
        socket, "getaddrinfo", lambda *_, **__: [(family, socket.SOCK_STREAM, 6, "", (address, 0))]
    )
    with pytest.raises(AppError) as error:
        ensure_public_host("internal.example")
    assert error.value.code == "blocked_host"


def test_a_host_with_any_private_address_is_blocked(monkeypatch: pytest.MonkeyPatch) -> None:
    answers = [
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0)),
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.1", 0)),
    ]
    monkeypatch.setattr(socket, "getaddrinfo", lambda *_, **__: answers)
    with pytest.raises(AppError):
        ensure_public_host("rebind.example")


def test_public_addresses_pass(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *_, **__: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0))],
    )
    ensure_public_host("example.com")


def test_unresolvable_hosts_get_a_clear_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*_: object, **__: object) -> None:
        raise socket.gaierror

    monkeypatch.setattr(socket, "getaddrinfo", fail)
    with pytest.raises(AppError) as error:
        ensure_public_host("nope.invalid")
    assert error.value.code == "unknown_host"
