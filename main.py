"""
Main entry point to start MCP server, FastAPI client, and NiceGUI UI together.
Run with: python main.py
"""

import os
import sys
import subprocess
import time
import importlib.util
from pathlib import Path

# Get project root
PROJECT_ROOT = Path(__file__).parent

def _require_module(module_name: str, install_hint: str) -> None:
    """Fail fast when required runtime modules are missing in current interpreter."""
    if importlib.util.find_spec(module_name) is None:
        print(f"❌ ERROR: Missing dependency '{module_name}' for {sys.executable}")
        print(f"Install it in this environment: {install_hint}")
        sys.exit(1)


def start_server(port: int) -> subprocess.Popen:
    """Start MCP server."""
    print(f"Starting MCP Server on port {port}...")
    proc = subprocess.Popen(
        [sys.executable, "-m", "server.mcp_server"],
        cwd=PROJECT_ROOT,
    )
    time.sleep(2)  # Give server time to start
    if proc.poll() is not None:
        raise RuntimeError("MCP Server exited during startup. Check logs above.")
    return proc


def start_client(port: int = 8000) -> subprocess.Popen:
    """Start FastAPI client."""
    print(f"Starting FastAPI Client on port {port}...")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "client.api:app", "--host", "127.0.0.1", f"--port", str(port)],
        cwd=PROJECT_ROOT,
    )
    time.sleep(2)  # Give client time to start
    if proc.poll() is not None:
        raise RuntimeError("FastAPI Client exited during startup. Check logs above.")
    return proc


def start_ui() -> None:
    """Start NiceGUI UI."""
    print("Starting NiceGUI UI on port 8501...")
    os.chdir(PROJECT_ROOT)
    subprocess.run(
        [sys.executable, "-m", "ui.app"],
        cwd=PROJECT_ROOT,
    )


def main() -> None:
    """Start all services."""
    print("=" * 60)
    print("Expense Manager - Starting all services...")
    print("=" * 60)
    
    # Check environment
    _require_module("uvicorn", "python -m pip install -r requirements.txt")
    _require_module("nicegui", "python -m pip install -r requirements.txt")

    if not Path(".env").exists():
        print("❌ ERROR: .env file not found!")
        print("Please run: copy .env.example .env")
        print("Then set GROQ_API_KEY in .env")
        sys.exit(1)

    processes = []
    
    try:
        # Start background services
        mcp_port = int(os.getenv("MCP_PORT", "8001"))
        mcp_proc = start_server(port=mcp_port)
        processes.append(("MCP Server", mcp_proc))
        
        client_proc = start_client()
        processes.append(("FastAPI Client", client_proc))
        
        time.sleep(1)
        print("\n" + "=" * 60)
        print("✅ All services started! Opening UI...")
        print("=" * 60)
        print("🌐 UI: http://localhost:8501")
        print("📡 API: http://localhost:8000")
        print(f"🔧 MCP: http://localhost:{mcp_port}")
        print("\nPress Ctrl+C to stop all services\n")
        
        # Start UI (blocks)
        start_ui()
        
    except KeyboardInterrupt:
        print("\n\nShutting down...")
    finally:
        # Cleanup: terminate all background processes
        for name, proc in processes:
            print(f"Stopping {name}...", end=" ")
            proc.terminate()
            try:
                proc.wait(timeout=3)
                print("✓")
            except subprocess.TimeoutExpired:
                proc.kill()
                print("(killed)")
        print("Done!")


if __name__ == "__main__":
    main()
