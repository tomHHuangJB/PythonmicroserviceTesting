import argparse
import os
import shutil
import subprocess
import sys
import time

import httpx
import jwt


def _start_process(args, env):
    # Start a background process and return the Popen handle.
    return subprocess.Popen(args, env=env)


def _wait_for_health(url, timeout_seconds=30, headers=None):
    # Poll the health endpoint until it responds or timeout is reached.
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            resp = httpx.get(url, timeout=1.0, headers=headers)
            if resp.status_code == 200:
                print("orders-service ready")
                return
        except Exception:
            pass
        time.sleep(1)
    raise SystemExit("orders-service did not become ready")


def _terminate_process(proc):
    # Graceful stop (terminate) then force kill if needed.
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def _port_in_use(host: str, port: int) -> bool:
    # Check whether a TCP port is currently in use.
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def _kill_port_process(port: int) -> None:
    # Best-effort port cleanup for macOS/Linux (lsof) and Windows (netstat).
    if os.name == "nt":
        result = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True, check=False)
        for line in result.stdout.splitlines():
            parts = line.split()
            if len(parts) >= 5 and parts[1].endswith(f":{port}") and parts[3].upper() == "LISTENING":
                pid = parts[4]
                print(f"Stopping process on port {port} (PID {pid})")
                subprocess.run(["taskkill", "/PID", pid, "/F"], check=False)
                time.sleep(1)
                return
        raise RuntimeError(f"No process found listening on port {port}.")
    if not shutil.which("lsof"):
        raise RuntimeError("lsof is not available to find the PID.")
    result = subprocess.run(["lsof", "-ti", f":{port}"], capture_output=True, text=True, check=False)
    pid = result.stdout.strip()
    if pid:
        print(f"Stopping process on port {port} (PID {pid})")
        subprocess.run(["kill", pid], check=False)
        time.sleep(1)
        return
    raise RuntimeError(f"No process found listening on port {port}.")


def _build_test_token(secret: str, issuer: str, audience: str, algorithm: str) -> str:
    now = int(time.time())
    payload = {
        "sub": "perf-user",
        "iss": issuer,
        "aud": audience,
        "iat": now,
        "exp": now + 3600,
        "scope": "health:read orders:read orders:write",
    }
    return jwt.encode(payload, secret, algorithm=algorithm)


def main():
    parser = argparse.ArgumentParser(description="Run Locust locally with stub services.")
    parser.add_argument("--app-port", default=os.getenv("APP_PORT", "8001"))
    parser.add_argument("--inventory-port", default=os.getenv("INVENTORY_PORT", "9000"))
    parser.add_argument("--timeout", type=int, default=30, help="Health check timeout in seconds")
    parser.add_argument(
        "--database-url",
        default=os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg2://test_user:test_pass@localhost:5432/test_db",
        ),
        help="Database URL for orders service",
    )
    parser.add_argument(
        "--inventory-url",
        default=os.getenv("INVENTORY_URL"),
        help="Override inventory URL (otherwise uses localhost:inventory-port)",
    )
    parser.add_argument(
        "--kill-port",
        action="store_true",
        help="Attempt to kill any process holding the app port",
    )
    parser.add_argument(
        "locust_args",
        nargs=argparse.REMAINDER,
        help="Extra arguments passed to Locust (e.g., --headless -u 5 -r 1)",
    )
    args = parser.parse_args()

    # Define ports and URLs for the local perf stack.
    inv_port = str(args.inventory_port)
    app_port = str(args.app_port)
    base_url = f"http://localhost:{app_port}"

    # Optionally free the app port if it's already in use.
    if _port_in_use("127.0.0.1", int(app_port)):
        if args.kill_port:
            try:
                _kill_port_process(int(app_port))
            except RuntimeError as exc:
                print(str(exc), file=sys.stderr)
                raise SystemExit(1) from exc
        if _port_in_use("127.0.0.1", int(app_port)):
            print(f"Port {app_port} is already in use. Choose another port.", file=sys.stderr)
            raise SystemExit(1)

    # Env vars for the orders service.
    env = os.environ.copy()
    env["DATABASE_URL"] = args.database_url
    env["INVENTORY_URL"] = args.inventory_url or f"http://localhost:{inv_port}"
    env["JWT_SECRET"] = env.get("JWT_SECRET", "local-jwt-secret")
    env["JWT_ISSUER"] = env.get("JWT_ISSUER", "orders-service")
    env["JWT_AUDIENCE"] = env.get("JWT_AUDIENCE", "orders-clients")
    env["JWT_ALGORITHM"] = env.get("JWT_ALGORITHM", "HS256")
    env["RATE_LIMIT_MAX"] = env.get("RATE_LIMIT_MAX", "0")
    env["RATE_LIMIT_WINDOW"] = env.get("RATE_LIMIT_WINDOW", "60")

    # Start inventory stub service.
    inv_proc = _start_process(
        [sys.executable, "-m", "uvicorn", "tests.support.inventory_stub:app", "--host", "0.0.0.0", "--port", inv_port],
        env,
    )

    # Start orders service.
    app_proc = _start_process(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", app_port],
        env,
    )

    try:
        token = _build_test_token(
            env["JWT_SECRET"],
            env["JWT_ISSUER"],
            env["JWT_AUDIENCE"],
            env["JWT_ALGORITHM"],
        )
        _wait_for_health(
            f"{base_url}/health",
            timeout_seconds=args.timeout,
            headers={"Authorization": f"Bearer {token}"},
        )
        # Run Locust with BASE_URL pointing to the local service.
        test_env = env.copy()
        test_env["BASE_URL"] = base_url
        test_env["TEST_JWT"] = token
        cmd = [sys.executable, "-m", "locust", "-f", "tests/performance/locustfile.py"]
        locust_args = list(args.locust_args)
        if locust_args and locust_args[0] == "--":
            locust_args = locust_args[1:]
        if locust_args:
            cmd.extend(locust_args)
        result = subprocess.call(cmd, env=test_env)
        raise SystemExit(result)
    finally:
        _terminate_process(app_proc)
        _terminate_process(inv_proc)


if __name__ == "__main__":
    main()
