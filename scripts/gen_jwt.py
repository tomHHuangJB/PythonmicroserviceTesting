import os
import time

import jwt


def main() -> None:
    secret = os.getenv("JWT_SECRET", "local-jwt-secret")
    issuer = os.getenv("JWT_ISSUER", "orders-service")
    audience = os.getenv("JWT_AUDIENCE", "orders-clients")
    algorithm = os.getenv("JWT_ALGORITHM", "HS256")
    now = int(time.time())

    payload = {
        "sub": os.getenv("JWT_SUBJECT", "postman-user"),
        "iss": issuer,
        "aud": audience,
        "iat": now,
        "exp": now + int(os.getenv("JWT_EXPIRES_IN", "3600")),
        "scope": os.getenv(
            "JWT_SCOPES", "health:read orders:read orders:write"
        ),
    }

    token = jwt.encode(payload, secret, algorithm=algorithm)
    print(token)


if __name__ == "__main__":
    main()
