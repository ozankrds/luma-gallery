import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .auth import current_user
from .config import settings
from worker.image_processing import make_thumbnail
from .repository import FirestoreRepository, LocalRepository

settings.validate()
logger = logging.getLogger(__name__)
app = FastAPI(title="Luma Gallery API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_origin],
                   allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
                   allow_headers=["Authorization", "Content-Type"])
repository = (LocalRepository(settings.local_data_dir) if settings.environment == "local"
              else FirestoreRepository(settings.project))
cloud_storage = None
if settings.environment == "cloud":
    from .storage import CloudStorage
    cloud_storage = CloudStorage(settings)


class UploadRequest(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    content_type: Literal["image/jpeg", "image/png", "image/webp"]
    size: int = Field(gt=0, le=5 * 1024 * 1024)


class RenameRequest(BaseModel):
    title: str = Field(min_length=1, max_length=100)


def owned_photo(photo_id, owner):
    photo = repository.get(photo_id)
    if not photo or photo["owner"] != owner or photo["status"] == "deleted":
        raise HTTPException(404, "Photo not found")
    return photo


def local_file(photo, thumbnail=False):
    key = photo["thumbnail_key"] if thumbnail else photo["original_key"]
    return settings.local_data_dir / "files" / key


def public_photo(photo):
    result = {key: value for key, value in photo.items()
              if key not in {"owner", "original_key", "thumbnail_key"}}
    if photo["status"] == "ready":
        if cloud_storage:
            result["thumbnail_url"] = cloud_storage.signed_url(photo["thumbnail_key"], thumbnail=True)
            result["original_url"] = cloud_storage.signed_url(photo["original_key"])
        else:
            result["thumbnail_url"] = f"/api/local/files/{photo['id']}?thumbnail=true"
            result["original_url"] = f"/api/local/files/{photo['id']}"
    return result


@app.get("/health")
def health():
    return {"status": "ok", "mode": settings.environment}


@app.get("/api/photos")
def list_photos(owner: str = Depends(current_user)):
    return {"photos": [public_photo(photo) for photo in repository.list(owner)]}


@app.post("/api/photos", status_code=201)
def create_photo(body: UploadRequest, owner: str = Depends(current_user)):
    title = body.title.strip()
    if not title:
        raise HTTPException(422, "A title is required")
    # A small assignment-sized gallery; prevents unbounded listing and signed URL requests.
    if len(repository.list(owner)) >= 100:
        raise HTTPException(409, "Gallery limit reached (100 photos). Delete a photo first.")
    photo_id = str(uuid4())
    photo = {"id": photo_id, "owner": owner, "title": title,
             "content_type": body.content_type, "size": body.size,
             "status": "pending", "created_at": datetime.now(timezone.utc).isoformat(),
             "original_key": f"{owner}/{photo_id}/original",
             "thumbnail_key": f"{owner}/{photo_id}/thumbnail.jpg"}
    url = (cloud_storage.signed_url(photo["original_key"], method="PUT", content_type=body.content_type)
           if cloud_storage else f"/api/local/uploads/{photo_id}")
    repository.create(photo)
    return {"photo": public_photo(photo), "upload_url": url}


@app.patch("/api/photos/{photo_id}")
def rename_photo(photo_id: str, body: RenameRequest, owner: str = Depends(current_user)):
    owned_photo(photo_id, owner)
    title = body.title.strip()
    if not title:
        raise HTTPException(422, "A title is required")
    repository.update(photo_id, {"title": title})
    return public_photo(owned_photo(photo_id, owner))


@app.delete("/api/photos/{photo_id}", status_code=204)
def delete_photo(photo_id: str, owner: str = Depends(current_user)):
    photo = owned_photo(photo_id, owner)
    repository.update(photo_id, {"status": "deleted"})
    if cloud_storage:
        cloud_storage.delete(photo)
    else:
        local_file(photo).unlink(missing_ok=True)
        local_file(photo, True).unlink(missing_ok=True)
    return Response(status_code=204)


def process_local(photo_id):
    photo = repository.get(photo_id)
    if not photo or photo["status"] == "deleted":
        return
    try:
        thumbnail, width, height = make_thumbnail(local_file(photo).read_bytes())
        target = local_file(photo, True)
        target.write_bytes(thumbnail)
        if not repository.update(photo_id, {"status": "ready", "width": width, "height": height}):
            target.unlink(missing_ok=True)
    except ValueError as exc:
        repository.update(photo_id, {"status": "failed", "error": str(exc)})
        local_file(photo).unlink(missing_ok=True)
    except Exception:
        logger.exception("Local image processing failed")
        repository.update(photo_id, {"status": "failed", "error": "Processing failed. Please retry."})


if settings.environment == "local":
    @app.put("/api/local/uploads/{photo_id}", status_code=202)
    async def local_upload(photo_id: str, request: Request, tasks: BackgroundTasks,
                           owner: str = Depends(current_user)):
        photo = owned_photo(photo_id, owner)
        if photo["status"] != "pending":
            raise HTTPException(409, "This upload has already been processed")
        if request.headers.get("content-type") != photo["content_type"]:
            raise HTTPException(415, "Content type does not match the upload")
        data = bytearray()
        async for chunk in request.stream():
            data.extend(chunk)
            if len(data) > settings.max_upload_bytes:
                raise HTTPException(413, "Photos must be 5 MB or smaller")
        if len(data) != photo["size"]:
            raise HTTPException(400, "File size does not match the upload")
        target = local_file(photo)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        repository.update(photo_id, {"status": "processing"})
        tasks.add_task(process_local, photo_id)
        return {"status": "processing"}

    @app.get("/api/local/files/{photo_id}")
    def local_download(photo_id: str, thumbnail: bool = False, owner: str = Depends(current_user)):
        photo = owned_photo(photo_id, owner)
        path: Path = local_file(photo, thumbnail)
        if photo["status"] != "ready" or not path.exists():
            raise HTTPException(404, "Photo is not ready")
        return FileResponse(path, media_type="image/jpeg" if thumbnail else photo["content_type"])
