"""Serve public build files from a private S3 bucket through an HTTPS Lambda URL."""
import base64
import mimetypes
import os
from pathlib import PurePosixPath
from urllib.parse import unquote

import boto3
from botocore.exceptions import ClientError

s3 = boto3.client("s3")
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


def handler(event, context):
    method = event.get("requestContext", {}).get("http", {}).get("method", "GET")
    headers = {**SECURITY_HEADERS, "Cache-Control": "no-store"}
    if method not in {"GET", "HEAD"}:
        return {"statusCode": 405, "headers": {**headers, "Allow": "GET, HEAD"}, "body": "Method not allowed"}
    path = unquote(event.get("rawPath", "/"))
    key = path.lstrip("/") or "index.html"
    # Only public build assets are served. Never accept configuration files or path traversal.
    if (".." in PurePosixPath(key).parts or "\\" in key or "\x00" in key
            or not (key == "index.html" or key == "favicon.svg" or key.startswith("assets/"))):
        return {"statusCode": 404, "headers": headers, "body": "Not found"}
    try:
        result = s3.get_object(Bucket=os.environ["FRONTEND_BUCKET"], Key=key)
        content = result["Body"].read()
    except ClientError as exc:
        code = exc.response["Error"]["Code"]
        status = 404 if code in {"NoSuchKey", "AccessDenied", "404", "403"} else 503
        return {"statusCode": status, "headers": headers, "body": "Not found" if status == 404 else "Website temporarily unavailable"}
    headers["Content-Type"] = result.get("ContentType") or mimetypes.guess_type(key)[0] or "application/octet-stream"
    headers["Cache-Control"] = "public, max-age=31536000, immutable" if key.startswith("assets/") else "no-cache"
    return {"statusCode": 200, "headers": headers, "isBase64Encoded": True,
            "body": base64.b64encode(content).decode("ascii") if method == "GET" else ""}
