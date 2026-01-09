from fastapi import Depends, HTTPException, Request, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
import jwt

from app.config import settings
from app.rate_limit import RateLimiter


bearer_scheme = HTTPBearer(auto_error=False)
rate_limiter = RateLimiter(settings.rate_limit_max, settings.rate_limit_window)


def _decode_token(token: str) -> dict:
    if not settings.jwt_secret:
        raise HTTPException(status_code=500, detail="JWT not configured")

    options = {"verify_aud": bool(settings.jwt_audience)}
    try:
        return jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
            audience=settings.jwt_audience or None,
            issuer=settings.jwt_issuer or None,
            options=options,
        )
    except InvalidTokenError as exc:
        raise HTTPException(status_code=401, detail="invalid token") from exc


def require_auth(
    credentials: HTTPAuthorizationCredentials | None = Security(bearer_scheme),
) -> dict:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="missing bearer token")
    return _decode_token(credentials.credentials)


def require_scopes(*scopes: str):
    def _checker(request: Request, claims: dict = Depends(require_auth)) -> dict:
        token_scopes = set(str(claims.get("scope", "")).split())
        missing = [scope for scope in scopes if scope not in token_scopes]
        if missing:
            raise HTTPException(status_code=403, detail="forbidden")
        if settings.rate_limit_max > 0:
            key = str(claims.get("sub") or request.client.host or "unknown")
            rate_limiter.check(key)
        return claims

    return _checker
