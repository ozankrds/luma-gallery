from dataclasses import replace
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException

from backend.app import auth


@pytest.fixture
def tokens(monkeypatch):
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    monkeypatch.setattr(auth, "settings", replace(auth.settings, environment="cloud", tenant_id="test-tenant",
                                                api_client_id="test-api", spa_client_id="test-spa"))
    monkeypatch.setattr(auth, "jwks_client", lambda: SimpleNamespace(
        get_signing_key_from_jwt=lambda token: SimpleNamespace(key=private.public_key())))
    now = datetime.now(timezone.utc)
    claims = {"iss": "https://login.microsoftonline.com/test-tenant/v2.0", "aud": "test-api",
              "tid": "test-tenant", "oid": "user-one", "azp": "test-spa", "scp": "Photos.ReadWrite",
              "iat": now, "nbf": now, "exp": now + timedelta(minutes=10)}
    return private, claims


def test_valid_access_token_has_stable_anonymous_owner(tokens):
    private, claims = tokens
    owner = auth.validate_access_token(jwt.encode(claims, private, algorithm="RS256"))
    assert len(owner) == 64 and "user-one" not in owner
    assert auth.validate_access_token(jwt.encode(claims, private, algorithm="RS256")) == owner


@pytest.mark.parametrize("changes", [
    {"aud": "another-api"}, {"iss": "https://attacker.example"}, {"tid": "another-tenant"},
    {"azp": "another-client"}, {"scp": "openid profile"}, {"exp": 1},
    {"nbf": 9999999999}, {"scp": ""},
])
def test_wrong_audience_issuer_tenant_scope_client_and_time_rejected(tokens, changes):
    private, claims = tokens
    with pytest.raises(HTTPException) as error:
        auth.validate_access_token(jwt.encode(claims | changes, private, algorithm="RS256"))
    assert error.value.status_code == 401


def test_missing_claim_and_forged_signature_rejected(tokens):
    private, claims = tokens
    del claims["oid"]
    with pytest.raises(HTTPException):
        auth.validate_access_token(jwt.encode(claims, private, algorithm="RS256"))
    claims["oid"] = "user-one"
    different_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    with pytest.raises(HTTPException):
        auth.validate_access_token(jwt.encode(claims, different_key, algorithm="RS256"))


def test_cloud_mode_requires_bearer_token(tokens):
    with pytest.raises(HTTPException) as error:
        auth.current_user(None)
    assert error.value.status_code == 401
