from datetime import datetime, timedelta, timezone

import jwt


def build_test_token(
    secret: str,
    issuer: str,
    audience: str,
    scopes: list[str],
    subject: str = "test-user",
    expires_in: int = 3600,
    algorithm: str = "HS256",
) -> str:
    # Helper to build short-lived JWTs for integration/e2e tests.
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "iss": issuer,
        "aud": audience,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=expires_in)).timestamp()),
        "scope": " ".join(scopes),
    }
    return jwt.encode(payload, secret, algorithm=algorithm)
