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


def wait_until_ready(url: str, timeout_s: float = 25.0) -> None:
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
        print("Starting minimal_multi_reference servers and API...")
        processes.append(
            start_process(
                "math_server",
                [sys.executable, "-m", "minimal_multi_reference.server.math_server"],
            )
        )
        processes.append(
            start_process(
                "text_server",
                [sys.executable, "-m", "minimal_multi_reference.server.text_server"],
            )
        )
        processes.append(
            start_process(
                "api",
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "minimal_multi_reference.api.app:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "9100",
                ],
            )
        )

        wait_until_ready("http://127.0.0.1:9100/health")

        def health_check() -> None:
            response = httpx.get("http://127.0.0.1:9100/health", timeout=5.0)
            response.raise_for_status()
            body = response.json()
            assert_true(body.get("status") == "ok", f"Unexpected /health response: {body}")

        def add_check() -> None:
            response = httpx.post(
                "http://127.0.0.1:9100/math/add",
                json={"a": 2, "b": 3},
                timeout=10.0,
            )
            response.raise_for_status()
            body = response.json()
            assert_true(body.get("ok") is True, f"Unexpected /math/add response: {body}")
            assert_true(body.get("data", {}).get("result") == 5, f"Unexpected add result: {body}")

        def multiply_check() -> None:
            response = httpx.post(
                "http://127.0.0.1:9100/math/multiply",
                json={"a": 4, "b": 3},
                timeout=10.0,
            )
            response.raise_for_status()
            body = response.json()
            assert_true(body.get("ok") is True, f"Unexpected /math/multiply response: {body}")
            assert_true(body.get("data", {}).get("result") == 12, f"Unexpected multiply result: {body}")

        def uppercase_check() -> None:
            response = httpx.post(
                "http://127.0.0.1:9100/text/uppercase",
                json={"text": "hello mcp"},
                timeout=10.0,
            )
            response.raise_for_status()
            body = response.json()
            assert_true(body.get("ok") is True, f"Unexpected /text/uppercase response: {body}")
            assert_true(body.get("data", {}).get("result") == "HELLO MCP", f"Unexpected uppercase result: {body}")

        def word_count_check() -> None:
            response = httpx.post(
                "http://127.0.0.1:9100/text/word-count",
                json={"text": "one two three"},
                timeout=10.0,
            )
            response.raise_for_status()
            body = response.json()
            assert_true(body.get("ok") is True, f"Unexpected /text/word-count response: {body}")
            assert_true(body.get("data", {}).get("result") == 3, f"Unexpected word_count result: {body}")

        def combo_check() -> None:
            response = httpx.post(
                "http://127.0.0.1:9100/combo",
                json={"a": 5, "b": 7, "text": "multi server"},
                timeout=15.0,
            )
            response.raise_for_status()
            body = response.json()
            assert_true(body.get("ok") is True, f"Unexpected /combo response: {body}")
            combo_data = body.get("data", {})
            assert_true(combo_data.get("math_add", {}).get("result") == 12, f"Unexpected combo math: {body}")
            assert_true(
                combo_data.get("text_uppercase", {}).get("result") == "MULTI SERVER",
                f"Unexpected combo text: {body}",
            )

        run_test_step("Health endpoint", health_check)
        run_test_step("Math add", add_check)
        run_test_step("Math multiply", multiply_check)
        run_test_step("Text uppercase", uppercase_check)
        run_test_step("Text word count", word_count_check)
        run_test_step("Combo endpoint", combo_check)

        print("SUCCESS: minimal_multi_reference smoke test passed.")
    finally:
        stop_processes(processes)


if __name__ == "__main__":
    main()
