import hashlib
from functools import lru_cache

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .config import settings

bearer = HTTPBearer(auto_error=False)


@lru_cache
def jwks_client():
    return jwt.PyJWKClient(
        f"https://login.microsoftonline.com/{settings.tenant_id}/discovery/v2.0/keys",
        cache_keys=True, lifespan=3600, timeout=10,
    )


def validate_access_token(token: str) -> str:
    try:
        key = jwks_client().get_signing_key_from_jwt(token).key
        claims = jwt.decode(
            token, key, algorithms=["RS256"], audience=settings.api_client_id,
            issuer=f"https://login.microsoftonline.com/{settings.tenant_id}/v2.0",
            options={"require": ["exp", "iat", "nbf", "aud", "iss", "tid", "oid"]},
        )
        if claims["tid"] != settings.tenant_id:
            raise jwt.InvalidTokenError("Wrong tenant")
        if claims.get("azp") != settings.spa_client_id:
            raise jwt.InvalidTokenError("Wrong client")
        if "Photos.ReadWrite" not in claims.get("scp", "").split():
            raise jwt.InvalidTokenError("Missing delegated scope")
        return hashlib.sha256(f"{claims['tid']}:{claims['oid']}".encode()).hexdigest()
    except (jwt.PyJWTError, jwt.PyJWKClientError, ValueError) as exc:
        raise HTTPException(401, "Invalid or expired access token",
                            headers={"WWW-Authenticate": "Bearer"}) from exc


def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
    # This bypass exists only when an operator explicitly sets APP_ENV=local.
    if settings.environment == "local":
        return "local-demo-user"
    if credentials is None:
        raise HTTPException(401, "Sign in to continue", headers={"WWW-Authenticate": "Bearer"})
    return validate_access_token(credentials.credentials)
