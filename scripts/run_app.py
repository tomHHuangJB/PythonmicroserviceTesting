import argparse
import os
import socket
import subprocess
import sys
import time

import jwt


def _port_in_use(host: str, port: int) -> bool:
    # Try to bind to the port to see if it's already in use.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def main():
    parser = argparse.ArgumentParser(description="Run the orders service locally.")
    parser.add_argument("--port", type=int, default=int(os.getenv("PORT", "8001")))
    parser.add_argument("--host", default="0.0.0.0")
    args = parser.parse_args()

    # Check if the port is already in use.
    if _port_in_use("127.0.0.1", args.port):
        print(f"Port {args.port} is already in use. Choose another port.", file=sys.stderr)
        raise SystemExit(1)

    env = os.environ.copy()
    env.setdefault("JWT_SECRET", "local-jwt-secret")
    env.setdefault("JWT_ISSUER", "orders-service")
    env.setdefault("JWT_AUDIENCE", "orders-clients")
    env.setdefault("JWT_ALGORITHM", "HS256")
    env.setdefault("RATE_LIMIT_MAX", "0")
    env.setdefault("RATE_LIMIT_WINDOW", "60")

    now = int(time.time())
    payload = {
        "sub": "local-dev",
        "iss": env["JWT_ISSUER"],
        "aud": env["JWT_AUDIENCE"],
        "iat": now,
        "exp": now + 3600,
        "scope": "health:read orders:read orders:write",
    }
    token = jwt.encode(payload, env["JWT_SECRET"], algorithm=env["JWT_ALGORITHM"])
    print("Local JWT for testing:")
    print(f"Authorization: Bearer {token}")
    cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        args.host,
        "--port",
        str(args.port),
    ]
    try:
        raise SystemExit(subprocess.call(cmd, env=env))
    except KeyboardInterrupt:
        # Clean exit when Ctrl+C is pressed.
        raise SystemExit(0)


if __name__ == "__main__":
    main()
