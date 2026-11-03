# src/tray_app.py
"""
SPIDY Windows System Tray & Auto-Start Persistence (Milestone 1)

Provides background taskbar system tray presence next to the Windows clock:
- Sits quietly in background using ~0% CPU.
- Left-click: Instantly toggles the Holographic Command Center UI.
- Context Menu:
  - Status indicator (SPIDY Online)
  - Open Holographic Command Center
  - Launch Hands-Free Voice Assistant / Arc Reactor HUD
  - Audio Mute Toggle
  - Run at Windows Startup (auto-boot persistence via HKCU registry)
  - Exit SPIDY (graceful shutdown)
"""

import os
import pathlib
import subprocess
import sys
import threading
import winreg
from typing import Optional

from PIL import Image, ImageDraw
import pystray

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
PYTHON_EXE = sys.executable
REG_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
REG_APP_NAME = "SPIDY_Assistant"


def is_auto_start_enabled() -> bool:
    """Check if SPIDY is registered in Windows startup registry."""
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_RUN_KEY, 0, winreg.KEY_READ)
        val, _ = winreg.QueryValueEx(key, REG_APP_NAME)
        winreg.CloseKey(key)
        return bool(val)
    except FileNotFoundError:
        return False
    except Exception:
        return False


def set_auto_start(enabled: bool) -> bool:
    """Enable or disable auto-start on Windows boot via registry."""
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_RUN_KEY, 0, winreg.KEY_WRITE)
        if enabled:
            # Run launcher via pythonw or python with tray flag
            launcher_script = str(PROJECT_ROOT / "src" / "tray_app.py")
            cmd = f'"{PYTHON_EXE}" "{launcher_script}"'
            winreg.SetValueEx(key, REG_APP_NAME, 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(key, REG_APP_NAME)
            except FileNotFoundError:
                pass
        winreg.CloseKey(key)
        return True
    except Exception as e:
        print(f"[Tray Registry Error]: {e}")
        return False


def create_arc_reactor_icon() -> Image.Image:
    """Generate high-tech glowing cyan Arc Reactor tray icon (64x64)."""
    size = (64, 64)
    image = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    # 1. Dark circular backing
    draw.ellipse([4, 4, 60, 60], fill=(4, 10, 22, 230), outline=(0, 229, 255, 200), width=2)

    # 2. Outer segmented glowing ring
    draw.arc([10, 10, 54, 54], start=0, end=70, fill=(0, 229, 255, 255), width=2)
    draw.arc([10, 10, 54, 54], start=90, end=160, fill=(0, 229, 255, 255), width=2)
    draw.arc([10, 10, 54, 54], start=180, end=250, fill=(0, 229, 255, 255), width=2)
    draw.arc([10, 10, 54, 54], start=270, end=340, fill=(0, 229, 255, 255), width=2)

    # 3. Inner glowing core
    draw.ellipse([20, 20, 44, 44], fill=(0, 229, 255, 180), outline=(24, 255, 255, 255), width=2)
    draw.ellipse([27, 27, 37, 37], fill=(255, 255, 255, 240))

    return image


class SpidySystemTray:
    """Manages the Windows taskbar system tray icon and background persistence."""

    def __init__(self, on_open_ui=None, on_toggle_voice=None):
        self.on_open_ui = on_open_ui
        self.on_toggle_voice = on_toggle_voice
        self._icon: Optional[pystray.Icon] = None
        self._auto_start = is_auto_start_enabled()
        self._voice_muted = False
        self._ui_process: Optional[subprocess.Popen] = None

    def _open_command_center(self, icon=None, item=None):
        """Open or focus the Holographic Command Center UI."""
        if self.on_open_ui:
            self.on_open_ui()
            return

        # Fallback: Launch UI process in background if not already running
        launcher_script = PROJECT_ROOT / "src" / "ui_app" / "launcher.py"
        try:
            subprocess.Popen([PYTHON_EXE, str(launcher_script)], cwd=str(PROJECT_ROOT))
        except Exception as e:
            print(f"[Tray Error]: Could not open UI: {e}")

    def _toggle_voice_loop(self, icon=None, item=None):
        """Launch the Voice Loop & Arc Reactor HUD overlay."""
        if self.on_toggle_voice:
            self.on_toggle_voice()
            return

        voice_script = PROJECT_ROOT / "src" / "voice_loop.py"
        try:
            subprocess.Popen([PYTHON_EXE, str(voice_script)], cwd=str(PROJECT_ROOT))
        except Exception as e:
            print(f"[Tray Error]: Could not launch voice loop: {e}")

    def _toggle_auto_start(self, icon=None, item=None):
        """Toggle Windows boot auto-start."""
        self._auto_start = not self._auto_start
        set_auto_start(self._auto_start)

    def _toggle_mute(self, icon=None, item=None):
        """Toggle voice output muting."""
        self._voice_muted = not self._voice_muted

    def _exit(self, icon=None, item=None):
        """Clean shutdown of system tray."""
        if self._icon:
            self._icon.stop()
        sys.exit(0)

    def _build_menu(self) -> pystray.Menu:
        """Construct the context menu for the system tray icon."""
        return pystray.Menu(
            pystray.MenuItem("SPIDY (Online)", None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Holographic Command Center", self._open_command_center, default=True),
            pystray.MenuItem("Ambient Voice Assistant", self._toggle_voice_loop),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Mute Audio Output", self._toggle_mute, checked=lambda item: self._voice_muted),
            pystray.MenuItem("Run at Windows Startup", self._toggle_auto_start, checked=lambda item: self._auto_start),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Exit SPIDY", self._exit),
        )

    def run(self):
        """Start the system tray icon (blocking or background thread)."""
        icon_image = create_arc_reactor_icon()
        self._icon = pystray.Icon(
            name="SPIDY_Assistant",
            icon=icon_image,
            title="SPIDY — Desktop AI Assistant",
            menu=self._build_menu(),
        )
        print("\n[System Tray]: SPIDY icon active in Windows taskbar tray.")
        self._icon.run()

    def run_detached(self) -> threading.Thread:
        """Run system tray in a background thread."""
        thread = threading.Thread(target=self.run, daemon=True)
        thread.start()
        return thread


if __name__ == "__main__":
    tray = SpidySystemTray()
    tray.run()

