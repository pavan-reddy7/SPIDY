# src/ui_app/launcher.py
"""
SPIDY Desktop UI Native Launcher (Phase V2.7)

Starts the local FastAPI backend server and launches the desktop interface
inside a native Windows WebView2 window via pywebview (zero Electron bloat).
"""

import os
import sys
import threading
import time
import urllib.request
import uvicorn
import webview

# Ensure src/ is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from server.app import app

HOST = "127.0.0.1"
PORT = 8242
APP_URL = f"http://{HOST}:{PORT}"


def start_server():
    """Run uvicorn server (blocking call meant for daemon thread)."""
    uvicorn.run(app, host=HOST, port=PORT, log_level="warning")


def wait_for_server(timeout: float = 6.0) -> bool:
    """Poll localhost until server answers HTTP GET."""
    start = time.time()
    while time.time() - start < timeout:
        try:
            with urllib.request.urlopen(f"{APP_URL}/api/status", timeout=1.0) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.2)
    return False


def main():
    print(f"\n=======================================================")
    print(f"      SPIDY DESKTOP UI — NATIVE LAUNCHER (V2.7)        ")
    print(f"=======================================================")
    print(f"  * Backend: http://{HOST}:{PORT}")
    print(f"  * Runtime: Native Windows WebView2 (Zero Electron Bloat)")
    print(f"  * Security: Localhost loopback bound (127.0.0.1)")
    print(f"=======================================================\n")

    # Start FastAPI server in background daemon thread
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()

    # Wait for server to become ready
    if not wait_for_server():
        print(f"[ERROR]: Local server failed to start on {APP_URL}")
        sys.exit(1)

    print(f"[Ready]: Launching SPIDY Native Window...")

    # Start system tray in background thread
    if "--no-tray" not in sys.argv:
        try:
            from tray_app import SpidySystemTray
            tray = SpidySystemTray()
            tray.run_detached()
        except Exception as e:
            print(f"[Tray Startup Notice]: {e}")

    # Create native Windows WebView2 holographic command center window
    window = webview.create_window(
        title="SPIDY // Holographic Command Center",
        url=APP_URL,
        width=1240,
        height=820,
        min_size=(960, 620),
        background_color="#030710",
        text_select=True,
    )


    ico_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data", "spidy.ico"))
    if not os.path.exists(ico_path):
        ico_path = None

    webview.start(icon=ico_path)
    print("\nSPIDY Desktop UI closed.")


if __name__ == "__main__":
    main()

