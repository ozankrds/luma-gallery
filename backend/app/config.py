import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


@dataclass(frozen=True)
class Settings:
    environment: str = os.getenv("APP_ENV", "cloud")
    frontend_origin: str = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
    local_data_dir: Path = Path(os.getenv("LOCAL_DATA_DIR", str(Path(__file__).resolve().parents[2] / ".local"))).resolve()
    project: str = os.getenv("GOOGLE_CLOUD_PROJECT", "")
    originals_bucket: str = os.getenv("ORIGINALS_BUCKET", "")
    thumbnails_bucket: str = os.getenv("THUMBNAILS_BUCKET", "")
    signing_service_account: str = os.getenv("SIGNING_SERVICE_ACCOUNT", "")
    tenant_id: str = os.getenv("ENTRA_TENANT_ID", "")
    api_client_id: str = os.getenv("ENTRA_API_CLIENT_ID", "")
    spa_client_id: str = os.getenv("ENTRA_SPA_CLIENT_ID", "")
    max_upload_bytes: int = 5 * 1024 * 1024

    def validate(self):
        if self.environment not in {"local", "cloud"}:
            raise ValueError("APP_ENV must be local or cloud")
        if self.environment == "cloud":
            required = ["project", "originals_bucket", "thumbnails_bucket",
                        "signing_service_account", "tenant_id", "api_client_id", "spa_client_id"]
            missing = [name for name in required if not getattr(self, name)]
            if missing:
                raise ValueError(f"Missing cloud configuration: {', '.join(missing)}")
            if not self.frontend_origin.startswith("https://"):
                raise ValueError("Cloud FRONTEND_ORIGIN must use HTTPS")


settings = Settings()
