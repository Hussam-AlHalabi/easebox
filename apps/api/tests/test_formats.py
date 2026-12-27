from typing import Any

from app.tools.media_downloader.formats import (
    audio_selection,
    build_audio_options,
    build_video_options,
    resolution_of,
    video_selection,
)


def _video(
    height: int, *, width: int | None = None, audio: bool = False, **extra: Any
) -> dict[str, Any]:
    return {
        "format_id": f"v{height}",
        "ext": "mp4",
        "vcodec": "avc1",
        "acodec": "mp4a" if audio else "none",
        "height": height,
        "width": width or height * 16 // 9,
        **extra,
    }


_AUDIO = {
    "format_id": "a",
    "ext": "m4a",
    "vcodec": "none",
    "acodec": "mp4a",
    "abr": 128,
    "filesize": 1000,
}
_STORYBOARD = {"format_id": "sb0", "ext": "mhtml", "vcodec": "none", "acodec": "none"}


def test_resolution_uses_the_smaller_side_for_vertical_video() -> None:
    assert resolution_of({"width": 1080, "height": 1920}) == 1080
    assert resolution_of({"width": 1920, "height": 1080}) == 1080
    assert resolution_of({"height": 720}) == 720
    assert resolution_of({}) is None


def test_video_options_list_original_first_then_real_lower_qualities() -> None:
    info = {
        "duration": 60,
        "formats": [_STORYBOARD, _AUDIO, _video(360), _video(720), _video(1080), _video(2160)],
    }
    options = build_video_options(info)
    assert [option.id for option in options] == ["best", "1080", "720", "360"]
    assert options[0].label == "Original (2160p)"
    assert options[1].label == "1080p"


def test_odd_resolutions_are_labelled_truthfully() -> None:
    options = build_video_options({"formats": [_video(540), _video(1080), _video(270)]})
    assert [option.label for option in options] == ["Original (1080p)", "540p", "270p"]


def test_a_single_quality_source_offers_only_the_original() -> None:
    info = {"formats": [_video(1920, width=1080, audio=True), _video(1920, width=1080, audio=True)]}
    options = build_video_options(info)
    assert [option.id for option in options] == ["best"]
    assert options[0].resolution == 1080


def test_size_estimate_adds_the_separate_audio_track() -> None:
    info = {"formats": [_AUDIO, _video(720, filesize=5000)]}
    assert build_video_options(info)[0].approx_bytes == 6000


def test_size_estimate_is_absent_when_unknown() -> None:
    assert build_video_options({"formats": [_video(720)]})[0].approx_bytes is None


def test_a_direct_file_without_a_format_list_still_gets_an_option() -> None:
    options = build_video_options({"url": "https://cdn.example/a.mp4", "ext": "mp4"})
    assert [option.label for option in options] == ["Original"]


def test_audio_only_sources_have_no_video_options() -> None:
    info = {"duration": 100, "formats": [_AUDIO]}
    assert build_video_options(info) == []
    audio = build_audio_options(info)
    assert [option.bitrate_kbps for option in audio] == [320, 256, 192, 128]
    assert audio[0].approx_bytes == 100 * 320 * 125


def test_silent_video_has_no_audio_options() -> None:
    assert build_audio_options({"formats": [_video(720)]}) == []


def test_video_selection_caps_resolution_and_prefers_compatible_codecs() -> None:
    assert "format_sort" not in video_selection("best")
    assert video_selection("720")["format_sort"][0] == "res:720"
    assert "vcodec:h264" in video_selection("720")["format_sort"]


def test_audio_selection_converts_to_mp3_at_the_requested_bitrate() -> None:
    extract = audio_selection("192")["postprocessors"][0]
    assert extract["preferredcodec"] == "mp3"
    assert extract["preferredquality"] == "192"
    assert audio_selection("best")["postprocessors"][0]["preferredquality"] == "320"
