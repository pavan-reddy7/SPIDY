# src/ui/hud_overlay.py
"""
SPIDY Desktop HUD & Sci-Fi Arc Reactor Overlay

A sleek, borderless, semi-transparent floating desktop widget for Windows:
- Visual States:
  - IDLE: Soft cyan breathing pulse (SPIDY standing by)
  - LISTENING: Expanding concentric waveforms & glowing audio rings
  - THINKING: Amber rotating energy segment ring (Gemini processing)
  - SPEAKING: Dynamic equalizing audio waveform bars
- Live Telemetry: CPU % and RAM % indicators
- Interactive: Draggable across monitors, sits neatly in the bottom-right by default
- Thread-safe: Interfaced via Queue from voice/agent background threads
"""

import ctypes
import math
import os
import queue
import sys
import threading
import time
import tkinter as tk
from typing import Optional, Tuple


sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

STATE_IDLE = "idle"
STATE_LISTENING = "listening"
STATE_THINKING = "thinking"
STATE_SPEAKING = "speaking"

# Color Palettes
COLORS = {
    STATE_IDLE: {
        "core": "#00B0FF",
        "glow": "#00E5FF",
        "ring": "#01579B",
        "text": "#E1F5FE",
    },
    STATE_LISTENING: {
        "core": "#00E5FF",
        "glow": "#18FFFF",
        "ring": "#00B0FF",
        "text": "#FFFFFF",
    },
    STATE_THINKING: {
        "core": "#FFB300",
        "glow": "#FFE082",
        "ring": "#FF6F00",
        "text": "#FFF8E1",
    },
    STATE_SPEAKING: {
        "core": "#00E676",
        "glow": "#69F0AE",
        "ring": "#00C853",
        "text": "#E8F5E9",
    },
}

WINDOW_WIDTH = 260
WINDOW_HEIGHT = 160


class HUDOverlay:
    """Manages the floating desktop overlay window and its animation canvas."""

    def __init__(self, title: str = "SPIDY", initial_state: str = STATE_IDLE):
        self.title_text = title
        self.state = initial_state
        self.subtitle_text = "Standing by, Sir."
        self.cpu_pct = 0.0
        self.ram_pct = 0.0

        self._queue: queue.Queue = queue.Queue()
        self._running = False
        self._root: Optional[tk.Tk] = None
        self._canvas: Optional[tk.Canvas] = None
        self._anim_frame = 0

        # Drag tracking
        self._drag_start_x = 0
        self._drag_start_y = 0

    def _init_gui(self) -> None:
        """Create the borderless transparent window."""
        self._root = tk.Tk()
        self._root.title("SPIDY HUD")

        # Window styling: borderless, always on top, 90% opacity
        self._root.overrideredirect(True)
        self._root.attributes("-topmost", True)
        self._root.attributes("-alpha", 0.92)

        # Position in bottom-right corner of primary screen
        screen_w = self._root.winfo_screenwidth()
        screen_h = self._root.winfo_screenheight()
        start_x = screen_w - WINDOW_WIDTH - 24
        start_y = screen_h - WINDOW_HEIGHT - 64
        self._root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}+{start_x}+{start_y}")

        # Dark glass aesthetic background
        bg_color = "#070B14"
        self._root.configure(bg=bg_color)

        self._canvas = tk.Canvas(
            self._root,
            width=WINDOW_WIDTH,
            height=WINDOW_HEIGHT,
            bg=bg_color,
            highlightthickness=1,
            highlightbackground="#1A2744",
        )
        self._canvas.pack(fill="both", expand=True)

        # Mouse dragging bindings
        self._canvas.bind("<Button-1>", self._start_drag)
        self._canvas.bind("<B1-Motion>", self._on_drag)

        # Close button in top-right corner
        self._canvas.create_text(
            WINDOW_WIDTH - 14,
            12,
            text="✕",
            fill="#546E7A",
            font=("Segoe UI", 9, "bold"),
            tags="close_btn",
        )
        self._canvas.tag_bind("close_btn", "<Button-1>", lambda e: self.close())

        self._running = True
        self._update_loop()

    def _start_drag(self, event) -> None:
        self._drag_start_x = event.x
        self._drag_start_y = event.y

    def _on_drag(self, event) -> None:
        if not self._root:
            return
        x = self._root.winfo_x() + (event.x - self._drag_start_x)
        y = self._root.winfo_y() + (event.y - self._drag_start_y)
        self._root.geometry(f"+{x}+{y}")

    def _process_queue(self) -> None:
        """Drain incoming state updates from background threads."""
        while not self._queue.empty():
            try:
                item = self._queue.get_nowait()
                cmd = item.get("cmd")
                if cmd == "set_state":
                    self.state = item.get("state", self.state)
                    if "subtitle" in item:
                        self.subtitle_text = item["subtitle"]
                elif cmd == "set_telemetry":
                    self.cpu_pct = item.get("cpu", self.cpu_pct)
                    self.ram_pct = item.get("ram", self.ram_pct)
                elif cmd == "close":
                    self._running = False
                    if self._root:
                        self._root.destroy()
                    return
            except queue.Empty:
                break

    def _draw_hud(self) -> None:
        """Render the animated Arc Reactor orb and status text."""
        if not self._canvas:
            return

        self._canvas.delete("hud_elements")
        palette = COLORS.get(self.state, COLORS[STATE_IDLE])
        t = self._anim_frame * 0.08

        # Center coordinates for Arc Reactor orb
        cx, cy = 52, 54
        base_radius = 26

        # Dynamic pulsing
        if self.state == STATE_LISTENING:
            pulse = math.sin(t * 2.5) * 5
            glow_radius = base_radius + 9 + pulse
        elif self.state == STATE_THINKING:
            pulse = math.sin(t * 1.8) * 3
            glow_radius = base_radius + 6 + pulse
        elif self.state == STATE_SPEAKING:
            pulse = abs(math.sin(t * 3.0)) * 6
            glow_radius = base_radius + 8 + pulse
        else:  # IDLE
            pulse = math.sin(t * 0.9) * 2.5
            glow_radius = base_radius + 4 + pulse

        # 1. Outer Glow Circle
        self._canvas.create_oval(
            cx - glow_radius,
            cy - glow_radius,
            cx + glow_radius,
            cy + glow_radius,
            outline=palette["glow"],
            width=1,
            tags="hud_elements",
        )

        # 2. Segmented Tech Ring
        num_segments = 8
        rot_offset = t if self.state == STATE_THINKING else (t * 0.2)
        for i in range(num_segments):
            angle = rot_offset + (i * (2 * math.pi / num_segments))
            seg_len = 0.35
            x1 = cx + (base_radius + 2) * math.cos(angle)
            y1 = cy + (base_radius + 2) * math.sin(angle)
            x2 = cx + (base_radius + 2) * math.cos(angle + seg_len)
            y2 = cy + (base_radius + 2) * math.sin(angle + seg_len)
            self._canvas.create_line(x1, y1, x2, y2, fill=palette["ring"], width=2, tags="hud_elements")

        # 3. Inner Glowing Core
        core_r = max(6, base_radius - 8 + pulse * 0.5)
        self._canvas.create_oval(
            cx - core_r,
            cy - core_r,
            cx + core_r,
            cy + core_r,
            fill=palette["core"],
            outline=palette["glow"],
            width=2,
            tags="hud_elements",
        )

        # 4. Animated Equalizer Waveform Bars (drawn when speaking/listening)
        if self.state in (STATE_SPEAKING, STATE_LISTENING):
            bar_start_x = 94
            bar_y = 52
            num_bars = 7
            for b in range(num_bars):
                phase = t * 4.0 + b * 0.8
                bar_h = 4 + abs(math.sin(phase)) * 20
                bx = bar_start_x + (b * 6)
                self._canvas.create_line(
                    bx, bar_y - (bar_h / 2), bx, bar_y + (bar_h / 2),
                    fill=palette["glow"], width=2, tags="hud_elements"
                )

        # 5. Header Title and Status Badge
        self._canvas.create_text(
            96,
            24,
            text=f"SPIDY // {self.title_text.upper()}",
            anchor="w",
            fill="#90CAF9",
            font=("Segoe UI", 9, "bold"),
            tags="hud_elements",
        )

        state_badge = f"● {self.state.upper()}"
        self._canvas.create_text(
            96,
            38,
            text=state_badge,
            anchor="w",
            fill=palette["glow"],
            font=("Segoe UI", 8, "bold"),
            tags="hud_elements",
        )

        # 6. Telemetry Indicator
        telemetry_str = f"CPU: {int(self.cpu_pct)}%  RAM: {int(self.ram_pct)}%"
        self._canvas.create_text(
            WINDOW_WIDTH - 14,
            WINDOW_HEIGHT - 12,
            text=telemetry_str,
            anchor="e",
            fill="#546E7A",
            font=("Consolas", 8),
            tags="hud_elements",
        )

        # 7. Subtitle / Dialogue Ribbon
        sub = self.subtitle_text
        if len(sub) > 38:
            sub = sub[:35] + "..."
        self._canvas.create_text(
            14,
            WINDOW_HEIGHT - 32,
            text=sub,
            anchor="w",
            fill=palette["text"],
            font=("Segoe UI", 8),
            tags="hud_elements",
        )

    def _fetch_system_telemetry(self) -> None:
        """Sample native Windows RAM and CPU load using ctypes kernel32 API."""
        try:
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ('dwLength', ctypes.c_ulong),
                    ('dwMemoryLoad', ctypes.c_ulong),
                    ('ullTotalPhys', ctypes.c_ulonglong),
                    ('ullAvailPhys', ctypes.c_ulonglong),
                    ('ullTotalPageFile', ctypes.c_ulonglong),
                    ('ullAvailPageFile', ctypes.c_ulonglong),
                    ('ullTotalVirtual', ctypes.c_ulonglong),
                    ('ullAvailVirtual', ctypes.c_ulonglong),
                    ('sullAvailExtendedVirtual', ctypes.c_ulonglong)
                ]
            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if hasattr(ctypes, "windll") and hasattr(ctypes.windll, "kernel32"):
                if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
                    self.ram_pct = float(stat.dwMemoryLoad)
        except Exception:
            pass

    def _update_loop(self) -> None:
        """Periodic animation tick every 45ms (~22 FPS, minimal CPU load)."""
        if not self._running or not self._root:
            return

        if self._anim_frame % 25 == 0:
            self._fetch_system_telemetry()

        self._process_queue()
        self._draw_hud()
        self._anim_frame += 1
        self._root.after(45, self._update_loop)

    def run(self) -> None:
        """Start the GUI mainloop (blocking)."""
        self._init_gui()
        self._root.mainloop()

    def set_state(self, state: str, subtitle: Optional[str] = None) -> None:
        """Thread-safe update of visual state and subtitle."""
        payload = {"cmd": "set_state", "state": state}
        if subtitle is not None:
            payload["subtitle"] = subtitle
        self._queue.put(payload)

    def set_telemetry(self, cpu_pct: float, ram_pct: float) -> None:
        """Thread-safe update of hardware telemetry."""
        self._queue.put({"cmd": "set_telemetry", "cpu": cpu_pct, "ram": ram_pct})

    def close(self) -> None:
        """Thread-safe shutdown of overlay."""
        self._queue.put({"cmd": "close"})


def start_hud_background(title: str = "SPIDY", initial_state: str = STATE_IDLE) -> HUDOverlay:
    """Convenience helper to launch the HUD in a background daemon thread."""
    hud = HUDOverlay(title=title, initial_state=initial_state)
    thread = threading.Thread(target=hud.run, daemon=True)
    thread.start()
    # Wait briefly for Tk root to initialize
    time.sleep(0.3)
    return hud


if __name__ == "__main__":
    print("Launching SPIDY Sci-Fi HUD Overlay Preview...")
    hud = HUDOverlay(title="SPIDY")

    def _demo_cycle():
        states = [
            (STATE_IDLE, "Standing by, Sir.", 14, 62),
            (STATE_LISTENING, "Listening for speech input...", 18, 63),
            (STATE_THINKING, "Analyzing screen with Gemini...", 35, 65),
            (STATE_SPEAKING, "Right away, Sir. Notepad is open.", 22, 64),
        ]
        time.sleep(1.0)
        idx = 0
        while True:
            st, sub, cpu, ram = states[idx % len(states)]
            hud.set_state(st, sub)
            hud.set_telemetry(cpu, ram)
            idx += 1
            time.sleep(3.0)

    threading.Thread(target=_demo_cycle, daemon=True).start()
    hud.run()
