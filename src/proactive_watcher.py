# src/proactive_watcher.py
"""
SPIDY Proactive Intelligence Watcher (Milestone 3)

Autonomous background daemon that:
- Proactively fires scheduled reminders and alerts
- Monitors battery level and warns before power depletion
- Inspects workspace for uncommitted repositories
- Adheres to a strict Interrupt Budget (never nags, respects quiet hours & focus mode)
- Dispatches notifications via Neural Voice and UI WebSocket broadcast
"""

from datetime import datetime, time as dtime
import os
import subprocess
import threading
import time
from typing import Callable, Dict, List, Optional

import psutil

from scheduler import get_scheduler, Scheduler
from audio_cues import play_cue
import voice_engine

PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))


class ProactiveWatcher:
    """Low-power background watcher for proactive notifications and system checks."""

    def __init__(
        self,
        scheduler: Optional[Scheduler] = None,
        on_alert: Optional[Callable[[str, str, str], None]] = None,
        enable_voice: bool = True,
        poll_interval: float = 10.0,
        min_alert_gap_seconds: float = 900.0,  # 15 minutes between non-critical alerts
    ):
        self.scheduler = scheduler or get_scheduler()
        self.on_alert = on_alert
        self.enable_voice = enable_voice
        self.poll_interval = poll_interval
        self.min_alert_gap_seconds = min_alert_gap_seconds

        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._last_alert_time: float = 0.0
        self._last_battery_alert_time: float = 0.0
        self._last_git_alert_time: float = 0.0
        self._last_briefing_date: Optional[str] = None
        self._focus_mode: bool = False

    def set_focus_mode(self, enabled: bool) -> None:
        """Toggle focus mode / Do-Not-Disturb."""
        self._focus_mode = enabled

    def is_quiet_hours(self, now: Optional[datetime] = None) -> bool:
        """Check if current time is within quiet hours (10:30 PM - 7:30 AM)."""
        if now is None:
            now = datetime.now()
        current_time = now.time()
        # Quiet from 22:30 to 07:30
        return current_time >= dtime(22, 30) or current_time < dtime(7, 30)

    def can_interrupt(self, is_critical: bool = False) -> bool:
        """Evaluate interrupt budget to prevent nag or user disruption."""
        if is_critical:
            return True
        if self._focus_mode:
            return False
        if self.is_quiet_hours():
            return False
        return (time.time() - self._last_alert_time) >= self.min_alert_gap_seconds

    def notify(self, message: str, category: str = "general", level: str = "INFO") -> None:
        """Deliver proactive notification through voice, audio cue, and registered callbacks."""
        is_critical = level in ("CRITICAL", "WARNING")
        if not self.can_interrupt(is_critical=is_critical):
            return

        self._last_alert_time = time.time()
        print(f"\n[PROACTIVE ALERT ({level})]: {message}")

        if self.on_alert:
            try:
                self.on_alert(message, category, level)
            except Exception:
                pass

        if self.enable_voice and not self.is_quiet_hours():
            play_cue("wake" if is_critical else "confirm")
            voice_engine.speak(message, async_play=True)

    def check_battery(self) -> None:
        """Inspect battery percentage and power plug status."""
        try:
            battery = psutil.sensors_battery()
            if not battery:
                return

            percent = battery.percent
            plugged = battery.power_plugged

            # If discharging
            if not plugged:
                now_ts = time.time()
                # Critical battery (< 8%)
                if percent <= 8 and (now_ts - self._last_battery_alert_time > 300):
                    self._last_battery_alert_time = now_ts
                    self.notify(
                        f"Critical power alert, Sir. Battery is down to {percent}%. Please connect your charger immediately.",
                        category="battery",
                        level="CRITICAL",
                    )
                # Low battery (< 15%)
                elif percent <= 15 and (now_ts - self._last_battery_alert_time > 1200):
                    self._last_battery_alert_time = now_ts
                    self.notify(
                        f"Notice, Sir: battery level is at {percent}%. You may want to plug in soon.",
                        category="battery",
                        level="WARNING",
                    )
        except Exception:
            pass

    def check_uncommitted_git(self) -> None:
        """Detect uncommitted changes in active repository."""
        now_ts = time.time()
        # Check at most once every 2 hours
        if now_ts - self._last_git_alert_time < 7200:
            return

        try:
            res = subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                timeout=4,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if res.returncode == 0:
                lines = [l for l in res.stdout.splitlines() if l.strip()]
                if len(lines) >= 3:
                    self._last_git_alert_time = now_ts
                    self.notify(
                        f"Sir, you have {len(lines)} uncommitted changes in your workspace.",
                        category="git",
                        level="INFO",
                    )
        except Exception:
            pass

    def check_reminders(self) -> None:
        """Check scheduler for due tasks and remind the user."""
        due_items = self.scheduler.check_due_reminders()
        for item in due_items:
            text = item.get("text", "reminder")
            msg = f"Sir, reminder: {text}"
            self.notify(msg, category="reminder", level="INFO")

    def run_cycle(self) -> None:
        """Execute one complete monitoring pass."""
        self.check_reminders()
        self.check_battery()
        self.check_uncommitted_git()

    def start(self) -> None:
        """Start the proactive watcher daemon loop in a background thread."""
        if self._running:
            return
        self._running = True

        def _loop():
            while self._running:
                try:
                    self.run_cycle()
                except Exception as e:
                    print(f"[Proactive Watcher Error]: {e}")
                time.sleep(self.poll_interval)

        self._thread = threading.Thread(target=_loop, daemon=True)
        self._thread.start()
        print("\n[Proactive Watcher]: Background monitoring active.")

    def stop(self) -> None:
        """Halt the background watcher daemon."""
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.5)


# Global singleton
_GLOBAL_WATCHER = ProactiveWatcher()


def get_proactive_watcher() -> ProactiveWatcher:
    """Access the global ProactiveWatcher instance."""
    return _GLOBAL_WATCHER

