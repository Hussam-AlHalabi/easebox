#!/usr/bin/env python3
"""Smoke-test a built Docker image.

Boots the image locked down (read-only file system, no extra privileges) and
runs a real download through the HTTP API against a short clip served from
this machine. No internet access is needed.

Usage:
    python scripts/smoke_test.py <image>
"""

import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

APP_PORT = 18000
MEDIA_PORT = 18765
BASE = f"http://127.0.0.1:{APP_PORT}"
CLIP_URL = f"http://127.0.0.1:{MEDIA_PORT}/clip.mp4"
CONTAINERS = ("smoke-app", "smoke-media")


def docker(*args: str, capture: bool = False) -> str:
    result = subprocess.run(
        ["docker", *args], check=True, text=True, capture_output=capture
    )
    return result.stdout if capture else ""


def call(
    method: str, path: str, body: dict[str, str] | None = None
) -> tuple[int, bytes]:
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"} if data else {}
    request = urllib.request.Request(
        f"{BASE}{path}", data=data, headers=headers, method=method
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def wait_until_healthy() -> None:
    for _ in range(60):
        try:
            if call("GET", "/api/health")[0] == 200:
                return
        except OSError:
            pass
        time.sleep(1)
    raise SystemExit("The app never became healthy.")


def run_job(kind: str, quality: str) -> int:
    status, body = call(
        "POST",
        "/api/v1/media/jobs",
        {"url": CLIP_URL, "kind": kind, "quality": quality},
    )
    assert status == 202, (status, body)
    job = json.loads(body)
    for _ in range(120):
        _, body = call("GET", f"/api/v1/media/jobs/{job['id']}")
        job = json.loads(body)
        if job["status"] in ("ready", "failed", "cancelled"):
            break
        time.sleep(0.5)
    assert job["status"] == "ready", job
    status, content = call("GET", job["downloadUrl"])
    assert status == 200 and len(content) > 1000, (status, len(content))
    assert call("DELETE", f"/api/v1/media/jobs/{job['id']}")[0] == 204
    return len(content)


def main(image: str) -> None:
    with tempfile.TemporaryDirectory() as workdir:
        Path(workdir).chmod(0o755)
        user = f"{os.getuid()}:{os.getgid()}"
        try:
            print("Creating a test clip with the image's ffmpeg")
            docker(
                "run", "--rm", "--user", user, "-v", f"{workdir}:/out", "--entrypoint", "ffmpeg",
                image, "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "testsrc=duration=3:size=320x240:rate=15",
                "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", "/out/clip.mp4",
            )  # fmt: skip

            print("Checking the JavaScript runtime")
            print(
                " ",
                docker(
                    "run",
                    "--rm",
                    "--entrypoint",
                    "deno",
                    image,
                    "--version",
                    capture=True,
                ).splitlines()[0],
            )

            docker(
                "run", "-d", "--name", "smoke-media", "--network", "host", "-v", f"{workdir}:/srv:ro",
                "--entrypoint", "python", image,
                "-m", "http.server", str(MEDIA_PORT), "--bind", "127.0.0.1", "--directory", "/srv",
            )  # fmt: skip
            docker(
                "run", "-d", "--name", "smoke-app", "--network", "host",
                "--read-only", "--tmpfs", "/tmp", "--tmpfs", "/data/work:mode=1777",
                "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true",
                "-e", "APP_ALLOW_GENERIC_EXTRACTOR=true", "-e", "APP_ALLOW_PRIVATE_HOSTS=true",
                image,
                "uvicorn", "app.main:create_app", "--factory", "--host", "127.0.0.1", "--port", str(APP_PORT),
            )  # fmt: skip
            wait_until_healthy()

            status, page = call("GET", "/")
            assert status == 200 and b'<div id="root">' in page, (
                "The site is not being served."
            )
            assert call("GET", "/tools/video-downloader")[0] == 200
            assert call("GET", "/manifest.webmanifest")[0] == 200
            assert call("GET", "/sw.js")[0] == 200
            print("Site, manifest, and service worker are served")

            status, body = call("POST", "/api/v1/media/inspect", {"url": CLIP_URL})
            assert status == 200, (status, body)
            print("Lookup works:", json.loads(body)["title"])

            print("Video download works:", run_job("video", "best"), "bytes")
            print("MP3 conversion works:", run_job("audio", "192"), "bytes")
            print("Smoke test passed")
        except BaseException:
            for name in CONTAINERS:
                subprocess.run(["docker", "logs", "--tail", "60", name], check=False)
            raise
        finally:
            subprocess.run(
                ["docker", "rm", "-f", *CONTAINERS], check=False, capture_output=True
            )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
