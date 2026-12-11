import io
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from PIL import Image

from worker import main


@pytest.fixture
def cloud(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "test-project")
    monkeypatch.setenv("ORIGINALS_BUCKET", "originals")
    monkeypatch.setenv("THUMBNAILS_BUCKET", "thumbnails")
    monkeypatch.delenv("GA4_MEASUREMENT_ID", raising=False)
    content = io.BytesIO()
    Image.new("RGB", (1800, 900), "green").save(content, "JPEG")
    photo = {"owner": "owner", "id": "photo", "original_key": "owner/photo/original",
             "thumbnail_key": "owner/photo/thumbnail.jpg", "status": "pending",
             "size": len(content.getvalue()), "content_type": "image/jpeg"}
    snapshot = MagicMock(exists=True)
    snapshot.to_dict.side_effect = lambda: dict(photo)
    snapshot.get.side_effect = lambda key: photo[key]
    reference = MagicMock()
    reference.get.return_value = snapshot
    database = MagicMock()
    database.collection.return_value.document.return_value = reference
    database.transaction.return_value.update.side_effect = lambda ref, changes: photo.update(changes)
    objects = MagicMock()
    original = MagicMock()
    original.download_as_bytes.return_value = content.getvalue()
    thumbnail = MagicMock()
    objects.bucket.side_effect = lambda bucket: SimpleNamespace(blob=lambda *args, **kwargs: original if bucket == "originals" else thumbnail)
    monkeypatch.setattr(main.firestore, "Client", lambda **kwargs: database)
    monkeypatch.setattr(main.firestore, "transactional", lambda function: function)
    monkeypatch.setattr(main.storage, "Client", lambda: objects)
    event = SimpleNamespace(data={"bucket": "originals", "name": "owner/photo/original", "generation": "1",
                                  "size": str(photo["size"]), "contentType": "image/jpeg"})
    return SimpleNamespace(photo=photo, event=event, original=original, thumbnail=thumbnail, database=database)


def test_event_generates_thumbnail_and_duplicate_is_ignored(cloud):
    main.process_photo(cloud.event)
    assert cloud.photo["status"] == "ready"
    assert cloud.photo["width"] == 1800
    cloud.thumbnail.upload_from_string.assert_called_once()
    preview = cloud.thumbnail.upload_from_string.call_args.args[0]
    with Image.open(io.BytesIO(preview)) as image:
        assert image.size == (960, 480)
    main.process_photo(cloud.event)
    cloud.thumbnail.upload_from_string.assert_called_once()


def test_events_from_thumbnail_bucket_are_ignored(cloud):
    cloud.event.data["bucket"] = "thumbnails"
    main.process_photo(cloud.event)
    cloud.original.download_as_bytes.assert_not_called()


def test_oversized_event_marks_failure_and_deletes_original(cloud):
    cloud.event.data["size"] = str(6 * 1024 * 1024)
    main.process_photo(cloud.event)
    assert cloud.photo["status"] == "failed"
    cloud.original.delete.assert_called_once()
    cloud.original.download_as_bytes.assert_not_called()


def test_delete_during_processing_does_not_resurrect_record(cloud):
    cloud.thumbnail.upload_from_string.side_effect = lambda *args, **kwargs: cloud.photo.update(status="deleted")
    main.process_photo(cloud.event)
    assert cloud.photo["status"] == "deleted"
    cloud.thumbnail.delete.assert_called_once()


def test_transient_storage_error_is_retried(cloud):
    cloud.original.download_as_bytes.side_effect = RuntimeError("temporary outage")
    with pytest.raises(RuntimeError):
        main.process_photo(cloud.event)
    assert cloud.photo["status"] == "pending"
