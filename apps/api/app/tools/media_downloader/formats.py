"""Turn the engine's raw format list into choices a person can understand."""

from collections.abc import Mapping, Sequence
from typing import Any

from app.tools.media_downloader.schemas import (
    AUDIO_BITRATES_KBPS,
    AudioOption,
    VideoOption,
)

Format = Mapping[str, Any]

# Common quality steps. One option is offered per step, labelled with the real
# resolution that will be delivered (a 540p source shows as "540p", not "720p").
_QUALITY_STEPS: tuple[int, ...] = (4320, 2160, 1440, 1080, 720, 480, 360, 240, 144)
_BYTES_PER_KBPS_SECOND = 125  # 1 kbps for one second is 1000 bits, or 125 bytes.


def _positive_int(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return int(value) if value > 0 else None


def resolution_of(fmt: Format) -> int | None:
    """Return the "p" number of a format: its smaller side, as players label it."""
    width, height = _positive_int(fmt.get("width")), _positive_int(fmt.get("height"))
    if width and height:
        return min(width, height)
    return height


def has_video(fmt: Format) -> bool:
    """Whether a format carries a picture (storyboards and images excluded)."""
    return fmt.get("vcodec") != "none" and fmt.get("ext") not in ("mhtml", "jpg", "png", "webp")


def has_audio(fmt: Format) -> bool:
    """Whether a format carries sound. Unknown codecs count as "yes"."""
    return fmt.get("acodec") != "none"


def _formats_of(info: Mapping[str, Any]) -> Sequence[Format]:
    formats = info.get("formats")
    if isinstance(formats, list) and formats:
        return [fmt for fmt in formats if isinstance(fmt, Mapping)]
    return [info]  # A direct file: the entry itself is the only format.


def _size_of(fmt: Format, duration: float | None) -> int | None:
    size = _positive_int(fmt.get("filesize")) or _positive_int(fmt.get("filesize_approx"))
    if size:
        return size
    bitrate = fmt.get("tbr")
    if duration and isinstance(bitrate, (int, float)) and bitrate > 0:
        return int(bitrate * duration * _BYTES_PER_KBPS_SECOND)
    return None


def _bitrate_of(fmt: Format) -> float:
    for key in ("tbr", "abr", "vbr"):
        value = fmt.get(key)
        if isinstance(value, (int, float)) and value > 0:
            return float(value)
    return 0.0


def _estimate_video_bytes(
    candidates: Sequence[Format], audio_only: Sequence[Format], duration: float | None
) -> int | None:
    """Estimate the size of the best candidate plus a separate audio track if needed."""
    best = max(candidates, key=lambda fmt: (resolution_of(fmt) or 0, _bitrate_of(fmt)))
    size = _size_of(best, duration)
    if size is None:
        return None
    if not has_audio(best) and audio_only:
        audio_size = _size_of(max(audio_only, key=_bitrate_of), duration)
        if audio_size is None:
            return None
        size += audio_size
    return size


def build_video_options(info: Mapping[str, Any]) -> list[VideoOption]:
    """List the video qualities available, best first.

    The first option is always the original (highest) quality. Lower options
    appear only when the source really offers them: nothing is upscaled or
    re-encoded.
    """
    formats = _formats_of(info)
    video = [fmt for fmt in formats if has_video(fmt)]
    if not video:
        return []

    duration = info.get("duration") if isinstance(info.get("duration"), (int, float)) else None
    audio_only = [fmt for fmt in formats if not has_video(fmt) and has_audio(fmt)]
    resolutions = sorted({res for fmt in video if (res := resolution_of(fmt))}, reverse=True)
    top = resolutions[0] if resolutions else None

    options = [
        VideoOption(
            id="best",
            label=f"Original ({top}p)" if top else "Original",
            resolution=top,
            approx_bytes=_estimate_video_bytes(video, audio_only, duration),
        )
    ]
    if top is None:
        return options

    seen = {top}
    for step in _QUALITY_STEPS:
        # The best real resolution at or below this step.
        match = next((res for res in resolutions if res <= step), None)
        if match is None or match in seen or match < _QUALITY_STEPS[-1]:
            continue
        seen.add(match)
        candidates = [fmt for fmt in video if (resolution_of(fmt) or 0) == match]
        options.append(
            VideoOption(
                id=str(match),
                label=f"{match}p",
                resolution=match,
                approx_bytes=_estimate_video_bytes(candidates, audio_only, duration),
            )
        )
    return options


def build_audio_options(info: Mapping[str, Any]) -> list[AudioOption]:
    """List the MP3 qualities on offer, best first. Empty if there is no sound."""
    if not any(has_audio(fmt) for fmt in _formats_of(info)):
        return []
    duration = info.get("duration") if isinstance(info.get("duration"), (int, float)) else None
    return [
        AudioOption(
            id=str(bitrate),
            label=f"MP3 {bitrate} kbps",
            bitrate_kbps=bitrate,
            approx_bytes=int(duration * bitrate * _BYTES_PER_KBPS_SECOND) if duration else None,
        )
        for bitrate in AUDIO_BITRATES_KBPS
    ]


def video_selection(quality: str) -> dict[str, Any]:
    """Engine options that pick the requested video quality.

    ``best`` takes the highest quality the source has, whatever the codec.
    A numeric quality caps the resolution and prefers H.264 with AAC, the
    combination that plays everywhere, including older phones.
    """
    selection: dict[str, Any] = {"format": "bv*+ba/b", "merge_output_format": "mp4/webm/mkv"}
    if quality != "best":
        selection["format_sort"] = [f"res:{int(quality)}", "fps", "vcodec:h264", "acodec:m4a"]
    return selection


def audio_selection(quality: str) -> dict[str, Any]:
    """Engine options that produce an MP3 at the requested bitrate."""
    bitrate = max(AUDIO_BITRATES_KBPS) if quality == "best" else int(quality)
    return {
        "format": "ba/b",
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": str(bitrate),
            },
            {"key": "FFmpegMetadata"},
        ],
    }
