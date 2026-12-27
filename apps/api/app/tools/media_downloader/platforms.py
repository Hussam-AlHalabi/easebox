"""Recognise which platform a link belongs to.

Detection is only used for display ("Looks like a TikTok link"). The download
engine decides on its own which extractor to use, so an unknown platform here
does not mean a link is unsupported.
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Platform:
    """A site the downloader knows by name."""

    id: str
    name: str
    domains: tuple[str, ...] = ()


OTHER = Platform("other", "Other")

PLATFORMS: tuple[Platform, ...] = (
    Platform("youtube", "YouTube", ("youtube.com", "youtu.be", "youtube-nocookie.com")),
    Platform("instagram", "Instagram", ("instagram.com", "instagr.am")),
    Platform("tiktok", "TikTok", ("tiktok.com",)),
    Platform("facebook", "Facebook", ("facebook.com", "fb.watch", "fb.com")),
    Platform("linkedin", "LinkedIn", ("linkedin.com", "lnkd.in")),
    Platform("snapchat", "Snapchat", ("snapchat.com",)),
    Platform("x", "X", ("x.com", "twitter.com", "t.co")),
    Platform("threads", "Threads", ("threads.net", "threads.com")),
    Platform("reddit", "Reddit", ("reddit.com", "redd.it")),
    Platform("pinterest", "Pinterest", ("pinterest.com", "pin.it")),
    Platform("vimeo", "Vimeo", ("vimeo.com",)),
    Platform("twitch", "Twitch", ("twitch.tv",)),
    Platform("dailymotion", "Dailymotion", ("dailymotion.com", "dai.ly")),
    Platform("soundcloud", "SoundCloud", ("soundcloud.com",)),
)


def detect_platform(hostname: str) -> Platform:
    """Return the platform that owns ``hostname``, or ``OTHER``."""
    host = hostname.lower().rstrip(".")
    for platform in PLATFORMS:
        if any(host == domain or host.endswith(f".{domain}") for domain in platform.domains):
            return platform
    return OTHER
