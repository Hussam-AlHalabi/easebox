import pytest
from app.tools.media_downloader.platforms import OTHER, detect_platform


@pytest.mark.parametrize(
    ("hostname", "expected"),
    [
        ("www.youtube.com", "youtube"),
        ("youtu.be", "youtube"),
        ("m.youtube.com", "youtube"),
        ("www.instagram.com", "instagram"),
        ("vm.tiktok.com", "tiktok"),
        ("www.tiktok.com", "tiktok"),
        ("fb.watch", "facebook"),
        ("m.facebook.com", "facebook"),
        ("www.linkedin.com", "linkedin"),
        ("lnkd.in", "linkedin"),
        ("www.snapchat.com", "snapchat"),
        ("story.snapchat.com", "snapchat"),
        ("x.com", "x"),
        ("twitter.com", "x"),
        ("WWW.YOUTUBE.COM.", "youtube"),
    ],
)
def test_known_platforms_are_detected(hostname: str, expected: str) -> None:
    assert detect_platform(hostname).id == expected


@pytest.mark.parametrize(
    "hostname", ["example.com", "notyoutube.com", "youtube.com.evil.example", ""]
)
def test_lookalike_and_unknown_hosts_are_other(hostname: str) -> None:
    assert detect_platform(hostname) is OTHER
