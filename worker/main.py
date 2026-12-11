"""Cloud Run function: Cloud Storage finalized event -> thumbnail + Firestore status.

Deploy worker/ as the function source, with entry point process_photo.
The original and thumbnail buckets MUST be different to prevent trigger loops.
"""
import logging
import os

import functions_framework
import httpx
from google.cloud import firestore, secretmanager, storage
from image_processing import make_thumbnail

logger = logging.getLogger(__name__)
MAX_UPLOAD_BYTES = 5 * 1024 * 1024


def report_processing():
    """Optional aggregate analytics: never send names, IDs, titles or image data."""
    measurement_id = os.getenv("GA4_MEASUREMENT_ID")
    secret_version = os.getenv("GA4_API_SECRET_VERSION")
    if not measurement_id or not secret_version:
        return
    try:
        secret = secretmanager.SecretManagerServiceClient().access_secret_version(
            request={"name": secret_version}).payload.data.decode()
        # A random per-event identifier is unrelated to any signed-in user.
        from uuid import uuid4
        response = httpx.post("https://www.google-analytics.com/mp/collect",
                              params={"measurement_id": measurement_id, "api_secret": secret},
                              json={"client_id": str(uuid4()), "non_personalized_ads": True,
                                    "events": [{"name": "thumbnail_generated", "params": {"count": 1}}]},
                              timeout=5)
        response.raise_for_status()
    except Exception:
        # Do not log request URLs: they contain the Measurement Protocol secret.
        logger.warning("Optional aggregate analytics delivery failed")


@functions_framework.cloud_event
def process_photo(event):
    data = event.data
    if data.get("bucket") != os.environ["ORIGINALS_BUCKET"]:
        return
    key = data.get("name", "")
    parts = key.split("/")
    if len(parts) != 3 or parts[2] != "original":
        return
    owner, photo_id, _ = parts
    database = firestore.Client(project=os.environ["GOOGLE_CLOUD_PROJECT"])
    objects = storage.Client()
    reference = database.collection("photos").document(photo_id)
    snapshot = reference.get()
    if not snapshot.exists:
        return
    photo = snapshot.to_dict()
    if photo["owner"] != owner or photo["original_key"] != key:
        return
    original = objects.bucket(data["bucket"]).blob(key, generation=int(data["generation"]))
    if photo["status"] == "deleted":
        original.delete()
        return
    if photo["status"] in {"ready", "failed"}:
        return  # Eventarc can deliver the same event more than once.
    thumbnail = objects.bucket(os.environ["THUMBNAILS_BUCKET"]).blob(photo["thumbnail_key"])
    try:
        size = int(data.get("size", 0))
        if not 0 < size <= MAX_UPLOAD_BYTES or size != photo["size"]:
            raise ValueError("Photo exceeds 5 MB or does not match its declared size")
        if data.get("contentType") != photo["content_type"]:
            raise ValueError("Photo content type does not match the reservation")
        content = original.download_as_bytes()
        if len(content) != size:
            raise ValueError("Photo size does not match the uploaded object")
        preview, width, height = make_thumbnail(content)
        thumbnail.upload_from_string(preview, content_type="image/jpeg")

        @firestore.transactional
        def complete(transaction):
            current = reference.get(transaction=transaction)
            if not current.exists or current.get("status") == "deleted":
                return "deleted"
            if current.get("status") == "ready":
                return "duplicate"
            transaction.update(reference, {"status": "ready", "width": width, "height": height,
                                           "generation": data["generation"]})
            return "completed"

        result = complete(database.transaction())
        if result == "deleted":
            thumbnail.delete()
        elif result == "completed":
            report_processing()
    except ValueError as exc:
        message = str(exc)
        @firestore.transactional
        def fail(transaction):
            current = reference.get(transaction=transaction)
            if current.exists and current.get("status") not in {"deleted", "ready"}:
                transaction.update(reference, {"status": "failed", "error": message})

        fail(database.transaction())
        original.delete()
    # Transient GCP failures deliberately propagate so Eventarc retries the event.
