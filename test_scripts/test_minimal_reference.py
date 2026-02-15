from __future__ import annotations

import subprocess
import sys
import time
from dataclasses import dataclass
from typing import Callable

import httpx


@dataclass
class ManagedProcess:
    name: str
    process: subprocess.Popen


def start_process(name: str, args: list[str]) -> ManagedProcess:
    process = subprocess.Popen(args)
    return ManagedProcess(name=name, process=process)


def stop_processes(processes: list[ManagedProcess]) -> None:
    for item in reversed(processes):
        proc = item.process
        if proc.poll() is not None:
            continue
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def wait_until_ready(url: str, timeout_s: float = 20.0) -> None:
    deadline = time.time() + timeout_s
    last_error = ""
    while time.time() < deadline:
        try:
            response = httpx.get(url, timeout=2.0)
            if response.status_code < 500:
                return
        except Exception as exc:  # pragma: no cover
            last_error = str(exc)
        time.sleep(0.5)
    raise RuntimeError(f"Service not ready: {url}. Last error: {last_error}")


def assert_true(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def run_test_step(name: str, fn: Callable[[], None]) -> None:
    print(f"[TEST] {name}")
    fn()
    print(f"[OK]   {name}")


def main() -> None:
    processes: list[ManagedProcess] = []
    try:
        print("Starting minimal_reference MCP server and API...")
        processes.append(
            start_process(
                "mcp_server",
                [sys.executable, "-m", "minimal_reference.server.mcp_server"],
            )
        )
        processes.append(
            start_process(
                "api",
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "minimal_reference.api.app:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "9000",
                ],
            )
        )

        wait_until_ready("http://127.0.0.1:9000/health")

        def health_check() -> None:
            response = httpx.get("http://127.0.0.1:9000/health", timeout=5.0)
            response.raise_for_status()
            body = response.json()
            assert_true(body.get("status") == "ok", f"Unexpected /health response: {body}")

        def ping_check() -> None:
            response = httpx.post("http://127.0.0.1:9000/tool/ping", timeout=10.0)
            response.raise_for_status()
            body = response.json()
            assert_true(body.get("ok") is True, f"Unexpected /tool/ping response: {body}")
            assert_true(body.get("data", {}).get("status") == "ok", f"Unexpected ping data: {body}")

        def add_check() -> None:
            response = httpx.post(
                "http://127.0.0.1:9000/tool/add",
                json={"a": 2, "b": 3},
                timeout=10.0,
            )
            response.raise_for_status()
            body = response.json()
            assert_true(body.get("ok") is True, f"Unexpected /tool/add response: {body}")
            assert_true(body.get("data", {}).get("result") == 5, f"Unexpected add result: {body}")

        def chat_check() -> None:
            response = httpx.post(
                "http://127.0.0.1:9000/chat",
                json={"message": "reply with one short line", "history": []},
                timeout=20.0,
            )
            response.raise_for_status()
            body = response.json()
            answer = str(body.get("answer", "")).strip()
            assert_true(bool(answer), f"Empty /chat answer: {body}")

        run_test_step("Health endpoint", health_check)
        run_test_step("Ping tool", ping_check)
        run_test_step("Add tool", add_check)
        run_test_step("Chat endpoint", chat_check)

        print("SUCCESS: minimal_reference smoke test passed.")
    finally:
        stop_processes(processes)


if __name__ == "__main__":
    main()
