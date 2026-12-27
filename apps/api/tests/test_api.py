import time

from app.config import Settings
from app.core.errors import AppError
from app.main import create_app
from fastapi.testclient import TestClient

from tests.conftest import FakeEngine

MEDIA = "/api/v1/media"
VIDEO_URL = "https://www.youtube.com/watch?v=abc123"


def _wait_for(
    client: TestClient, job_id: str, status: str, timeout: float = 5.0
) -> dict[str, object]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        body: dict[str, object] = client.get(f"{MEDIA}/jobs/{job_id}").json()
        if body.get("status") == status:
            return body
        time.sleep(0.02)
    raise AssertionError(f"job never reached {status!r}: {body}")


def test_health(client: TestClient) -> None:
    assert client.get("/api/health").json() == {"status": "ok"}


def test_inspect_returns_camel_case_media_info(client: TestClient, engine: FakeEngine) -> None:
    response = client.post(f"{MEDIA}/inspect", json={"url": f"Look at this {VIDEO_URL} wow"})
    assert response.status_code == 200
    body = response.json()
    assert engine.inspected == [VIDEO_URL]
    assert body["platform"] == {"id": "youtube", "name": "YouTube"}
    assert body["durationSeconds"] == 12.0
    assert body["videoOptions"][0]["id"] == "best"
    assert body["audioOptions"][0]["bitrateKbps"] == 320


def test_inspect_rejects_text_without_a_link(client: TestClient) -> None:
    response = client.post(f"{MEDIA}/inspect", json={"url": "hello"})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_url"


def test_inspect_passes_engine_errors_through_in_the_standard_shape(
    client: TestClient, engine: FakeEngine
) -> None:
    engine.fail_with = AppError(422, "login_required", "Private video.")
    response = client.post(f"{MEDIA}/inspect", json={"url": VIDEO_URL})
    assert response.status_code == 422
    assert response.json() == {"error": {"code": "login_required", "message": "Private video."}}


def test_validation_errors_use_the_standard_shape(client: TestClient) -> None:
    response = client.post(f"{MEDIA}/jobs", json={"url": VIDEO_URL, "kind": "gif"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_request"


def test_full_video_job_flow(client: TestClient, engine: FakeEngine) -> None:
    created = client.post(
        f"{MEDIA}/jobs", json={"url": VIDEO_URL, "kind": "video", "quality": "720"}
    )
    assert created.status_code == 202
    job_id = created.json()["id"]

    ready = _wait_for(client, job_id, "ready")
    assert ready["progress"] == 1.0
    assert ready["fileName"] == "A test video.mp4"
    assert ready["fileSize"] == 10
    assert ready["downloadUrl"] == f"{MEDIA}/jobs/{job_id}/file"
    assert engine.downloads[0].quality == "720"

    file_response = client.get(str(ready["downloadUrl"]))
    assert file_response.status_code == 200
    assert file_response.content == b"0123456789"
    assert "attachment" in file_response.headers["content-disposition"]
    assert file_response.headers["cache-control"] == "no-store"

    assert client.delete(f"{MEDIA}/jobs/{job_id}").status_code == 204
    assert client.get(f"{MEDIA}/jobs/{job_id}").status_code == 404
    assert client.get(f"{MEDIA}/jobs/{job_id}/file").status_code == 404


def test_audio_job_validates_bitrate(client: TestClient) -> None:
    bad = client.post(f"{MEDIA}/jobs", json={"url": VIDEO_URL, "kind": "audio", "quality": "999"})
    assert bad.status_code == 422
    good = client.post(f"{MEDIA}/jobs", json={"url": VIDEO_URL, "kind": "audio", "quality": "320"})
    assert good.status_code == 202
    assert _wait_for(client, good.json()["id"], "ready")["fileName"] == "A test video.mp3"


def test_failed_job_reports_the_reason(client: TestClient, engine: FakeEngine) -> None:
    engine.fail_with = AppError(422, "too_large", "Too big.")
    job_id = client.post(f"{MEDIA}/jobs", json={"url": VIDEO_URL, "kind": "video"}).json()["id"]
    failed = _wait_for(client, job_id, "failed")
    assert failed["error"] == {"code": "too_large", "message": "Too big."}
    assert failed["downloadUrl"] is None


def test_cancel_stops_a_running_job(client: TestClient, engine: FakeEngine) -> None:
    engine.release.clear()
    job_id = client.post(f"{MEDIA}/jobs", json={"url": VIDEO_URL, "kind": "video"}).json()["id"]
    running = _wait_for(client, job_id, "downloading")
    assert running["progress"] == 0.5
    assert client.delete(f"{MEDIA}/jobs/{job_id}").status_code == 204
    _wait_for(client, job_id, "cancelled")


def test_per_client_and_global_capacity_limits(client: TestClient, engine: FakeEngine) -> None:
    engine.release.clear()
    body = {"url": VIDEO_URL, "kind": "video"}
    first = client.post(f"{MEDIA}/jobs", json=body)
    second = client.post(f"{MEDIA}/jobs", json=body)
    assert (first.status_code, second.status_code) == (202, 202)

    third = client.post(f"{MEDIA}/jobs", json=body)
    assert third.status_code == 429
    assert third.json()["error"]["code"] == "too_many_downloads"
    engine.release.set()


def test_unknown_or_malformed_job_ids(client: TestClient) -> None:
    assert client.get(f"{MEDIA}/jobs/{'a' * 24}").status_code == 404
    assert client.get(f"{MEDIA}/jobs/short").status_code == 422
    assert client.delete(f"{MEDIA}/jobs/{'a' * 24}").status_code == 404


def test_rate_limit_returns_429_with_retry_after(settings: Settings, engine: FakeEngine) -> None:
    limited = settings.model_copy(update={"inspect_requests_per_minute": 2})
    with TestClient(create_app(limited, media_engine=engine)) as client:
        codes = [
            client.post(f"{MEDIA}/inspect", json={"url": VIDEO_URL}).status_code for _ in range(3)
        ]
        assert codes == [200, 200, 429]
        last = client.post(f"{MEDIA}/inspect", json={"url": VIDEO_URL})
        assert last.json()["error"]["code"] == "rate_limited"
        assert int(last.headers["retry-after"]) >= 1


def test_private_hosts_are_blocked_by_default(settings: Settings, engine: FakeEngine) -> None:
    locked_down = settings.model_copy(update={"allow_private_hosts": False})
    with TestClient(create_app(locked_down, media_engine=engine)) as client:
        response = client.post(f"{MEDIA}/inspect", json={"url": "http://127.0.0.1/admin"})
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "blocked_host"
        assert engine.inspected == []


def test_security_headers_are_present(client: TestClient) -> None:
    headers = client.get("/api/health").headers
    assert "default-src 'self'" in headers["content-security-policy"]
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["referrer-policy"] == "no-referrer"
    assert headers["x-frame-options"] == "DENY"


def test_site_is_served_with_spa_fallback(client: TestClient) -> None:
    home = client.get("/")
    assert home.status_code == 200
    assert "site" in home.text
    assert home.headers["cache-control"] == "no-cache"

    deep_link = client.get("/tools/video-downloader")
    assert deep_link.status_code == 200
    assert "site" in deep_link.text

    asset = client.get("/assets/app-abc123.js")
    assert asset.status_code == 200
    assert "immutable" in asset.headers["cache-control"]


def test_site_does_not_serve_files_outside_its_folder(client: TestClient) -> None:
    for path in ("/../secret.txt", "/%2e%2e/secret.txt", "/assets/../../secret.txt"):
        response = client.get(path)
        assert "do not serve" not in response.text
    assert client.get("/missing.png").status_code == 404
    assert client.get("/api/nope").status_code == 404
    assert client.get("/api/nope").json()["error"]["code"] == "http_404"


def test_docs_are_off_in_production(settings: Settings, engine: FakeEngine) -> None:
    production = settings.model_copy(update={"environment": "production"})
    with TestClient(create_app(production, media_engine=engine)) as client:
        assert client.get("/api/openapi.json").status_code == 404
