import io
from unittest.mock import patch

import pytest

import app as app_module


@pytest.fixture
def client(tmp_path, monkeypatch):
    uploads = tmp_path / "uploads"
    outputs = tmp_path / "outputs"
    uploads.mkdir()
    outputs.mkdir()

    monkeypatch.setattr(app_module, "UPLOAD_FOLDER", str(uploads))
    monkeypatch.setattr(app_module, "OUTPUT_FOLDER", str(outputs))
    monkeypatch.setitem(app_module.app.config, "TESTING", True)
    monkeypatch.setitem(app_module.app.config, "MAX_CONTENT_LENGTH", 1024)

    with app_module.app.test_client() as test_client:
        yield test_client, uploads


def test_oversized_upload_returns_json_without_saving(client):
    test_client, uploads = client

    with patch.object(app_module, "get_video_duration") as duration:
        response = test_client.post(
            "/upload",
            data={"video": (io.BytesIO(b"x" * 2048), "large.mp4")},
            content_type="multipart/form-data",
        )

    assert response.status_code == 413
    assert response.is_json
    assert "Upload too large" in response.get_json()["error"]
    assert list(uploads.iterdir()) == []
    duration.assert_not_called()


def test_small_upload_still_processes(client):
    test_client, uploads = client

    with (
        patch.object(
            app_module, "get_video_duration", side_effect=[10.0, 8.0]
        ),
        patch.object(
            app_module, "detect_silences", return_value=[(4.0, 6.0)]
        ),
        patch.object(app_module, "cut_and_concat") as process,
    ):
        response = test_client.post(
            "/upload",
            data={"video": (io.BytesIO(b"small test video"), "small.mp4")},
            content_type="multipart/form-data",
        )

    assert response.status_code == 200
    assert response.get_json()["success"] is True
    assert response.get_json()["time_saved"] == 2.0
    process.assert_called_once()
    assert list(uploads.iterdir()) == []