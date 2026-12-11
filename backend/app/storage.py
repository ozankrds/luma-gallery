from datetime import timedelta

import google.auth
from google.auth.transport.requests import Request
from google.cloud import storage


class CloudStorage:
    def __init__(self, settings):
        self.settings = settings
        self.credentials, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
        self.client = storage.Client(project=settings.project, credentials=self.credentials)

    def signed_url(self, key, *, thumbnail=False, method="GET", content_type=None):
        # Cloud Run has no private key; IAM signBlob signs using the runtime identity.
        if not self.credentials.valid:
            self.credentials.refresh(Request())
        bucket = self.settings.thumbnails_bucket if thumbnail else self.settings.originals_bucket
        return self.client.bucket(bucket).blob(key).generate_signed_url(
            version="v4", expiration=timedelta(minutes=10), method=method,
            content_type=content_type, service_account_email=self.settings.signing_service_account,
            access_token=self.credentials.token,
            headers={"x-goog-if-generation-match": "0"} if method == "PUT" else None,
        )

    def delete(self, photo):
        from google.api_core.exceptions import NotFound
        for bucket, key in [(self.settings.originals_bucket, photo["original_key"]),
                            (self.settings.thumbnails_bucket, photo["thumbnail_key"])]:
            try:
                self.client.bucket(bucket).blob(key).delete()
            except NotFound:
                pass
