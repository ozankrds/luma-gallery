import importlib
import io
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from botocore.exceptions import ClientError


@pytest.fixture
def site(monkeypatch):
    client = Mock()
    monkeypatch.setitem(sys.modules, "boto3", SimpleNamespace(client=lambda _: client))
    monkeypatch.setenv("FRONTEND_BUCKET", "private-build-files")
    sys.modules.pop("hosting.handler", None)
    module = importlib.import_module("hosting.handler")
    return module, client


def test_index_and_assets_have_correct_security_and_cache_headers(site):
    module, client = site
    client.get_object.return_value = {"Body": io.BytesIO(b"<html>gallery</html>"), "ContentType": "text/html"}
    response = module.handler({"rawPath": "/"}, None)
    assert response["statusCode"] == 200
    assert response["headers"]["Content-Type"] == "text/html"
    assert response["headers"]["Cache-Control"] == "no-cache"
    assert response["headers"]["X-Content-Type-Options"] == "nosniff"
    client.get_object.assert_called_once_with(Bucket="private-build-files", Key="index.html")
    client.get_object.return_value = {"Body": io.BytesIO(b"js"), "ContentType": "text/javascript"}
    assert "immutable" in module.handler({"rawPath": "/assets/app-abc.js"}, None)["headers"]["Cache-Control"]


@pytest.mark.parametrize("path", ["/.env", "/../index.html", "/assets/%2e%2e/secret", "/assets/a%00", "/assets/a%5cb"])
def test_private_paths_and_traversal_never_reach_s3(site, path):
    module, client = site
    assert module.handler({"rawPath": path}, None)["statusCode"] == 404
    client.get_object.assert_not_called()


def test_missing_asset_is_not_replaced_with_index_or_aws_error(site):
    module, client = site
    client.get_object.side_effect = ClientError({"Error": {"Code": "AccessDenied", "Message": "private internals"}}, "GetObject")
    response = module.handler({"rawPath": "/assets/missing.js"}, None)
    assert response["statusCode"] == 404
    assert response["body"] == "Not found"


def test_reject_writes_and_head_has_no_body(site):
    module, client = site
    assert module.handler({"requestContext": {"http": {"method": "PUT"}}}, None)["statusCode"] == 405
    client.get_object.assert_not_called()
    client.get_object.return_value = {"Body": io.BytesIO(b"html"), "ContentType": "text/html"}
    assert module.handler({"requestContext": {"http": {"method": "HEAD"}}}, None)["body"] == ""
