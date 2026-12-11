import io
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from backend.app import main
from backend.app.auth import current_user
from backend.app.repository import LocalRepository


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "settings", replace(main.settings, local_data_dir=tmp_path))
    monkeypatch.setattr(main, "repository", LocalRepository(tmp_path))
    main.app.dependency_overrides.clear()
    with TestClient(main.app) as session:
        yield session
    main.app.dependency_overrides.clear()


def image_bytes():
    output = io.BytesIO()
    Image.new("RGBA", (1400, 1000), (50, 120, 80, 140)).save(output, "PNG")
    return output.getvalue()


def reserve(client, content=None, title="A quiet morning"):
    content = image_bytes() if content is None else content
    response = client.post("/api/photos", json={"title": title, "content_type": "image/png", "size": len(content)})
    assert response.status_code == 201
    return response.json(), content


def test_upload_process_rename_persist_and_delete(client):
    reservation, content = reserve(client)
    response = client.put(reservation["upload_url"], content=content, headers={"Content-Type": "image/png"})
    assert response.status_code == 202
    photos = client.get("/api/photos").json()["photos"]
    assert len(photos) == 1
    photo = photos[0]
    assert photo["status"] == "ready"
    assert photo["width"] == 1400 and photo["height"] == 1000
    assert "owner" not in photo and "original_key" not in photo
    thumbnail = client.get(photo["thumbnail_url"])
    with Image.open(io.BytesIO(thumbnail.content)) as preview:
        assert preview.format == "JPEG" and max(preview.size) == 960
        assert preview.mode == "RGB" and not preview.getexif()
    photo_id = photo["id"]
    assert client.patch(f"/api/photos/{photo_id}", json={"title": "  New title  "}).json()["title"] == "New title"
    reopened = LocalRepository(main.settings.local_data_dir)
    assert reopened.get(photo_id)["title"] == "New title"
    assert client.delete(f"/api/photos/{photo_id}").status_code == 204
    assert client.get(photo["original_url"]).status_code == 404
    assert client.get("/api/photos").json()["photos"] == []


def test_other_user_cannot_read_change_or_delete_photo(client):
    reservation, _ = reserve(client)
    photo_id = reservation["photo"]["id"]
    main.app.dependency_overrides[current_user] = lambda: "another-user"
    assert client.get("/api/photos").json()["photos"] == []
    assert client.get(f"/api/local/files/{photo_id}").status_code == 404
    assert client.put(reservation["upload_url"], content=b"bad").status_code == 404
    assert client.patch(f"/api/photos/{photo_id}", json={"title": "stolen"}).status_code == 404
    assert client.delete(f"/api/photos/{photo_id}").status_code == 404


@pytest.mark.parametrize("changes", [{"title": " "}, {"size": 0}, {"size": 5242881},
                                      {"content_type": "image/svg+xml"}, {"title": "x" * 101}])
def test_invalid_reservation_rejected(client, changes):
    body = {"title": "Photo", "content_type": "image/png", "size": 30} | changes
    assert client.post("/api/photos", json=body).status_code == 422


def test_fake_image_becomes_failed_and_file_is_removed(client):
    reservation, content = reserve(client, b"not actually a PNG")
    assert client.put(reservation["upload_url"], content=content, headers={"Content-Type": "image/png"}).status_code == 202
    photo = client.get("/api/photos").json()["photos"][0]
    assert photo["status"] == "failed"
    stored = main.repository.get(photo["id"])
    assert not main.local_file(stored).exists()
    assert client.get(f"/api/local/files/{photo['id']}").status_code == 404


def test_size_type_and_replay_protection(client):
    reservation, content = reserve(client)
    url = reservation["upload_url"]
    assert client.put(url, content=content, headers={"Content-Type": "image/jpeg"}).status_code == 415
    assert client.put(url, content=b"short", headers={"Content-Type": "image/png"}).status_code == 400
    assert client.put(url, content=b"x" * 5242881, headers={"Content-Type": "image/png"}).status_code == 413
    assert client.put(url, content=content, headers={"Content-Type": "image/png"}).status_code == 202
    assert client.put(url, content=content, headers={"Content-Type": "image/png"}).status_code == 409


def test_deleted_record_cannot_be_resurrected(client):
    reservation, _ = reserve(client)
    photo_id = reservation["photo"]["id"]
    client.delete(f"/api/photos/{photo_id}")
    assert main.repository.update(photo_id, {"status": "ready"}) is False
    main.process_local(photo_id)
    assert main.repository.get(photo_id)["status"] == "deleted"
