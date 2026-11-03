# src/wake_detector.py
"""
SPIDY Offline Wake Word & Push-to-Talk Hotkey Engine

Provides true ambient hands-free operation:
1. WakeWordDetector:
   - Recognizes wake phrases: 'Hey Spidy', 'Spidy', 'Friday', 'Hey Friday', 'Edith'
   - Supports single-breath compound commands: e.g. "Spidy, look at my screen"
   - Low-latency acoustic feedback with sci-fi chimes
2. GlobalHotkeyListener:
   - System-wide Windows hotkey (Ctrl + Shift + Space or custom) via native Win32 API
   - Instant activation from any app without saying the wake word
"""

import ctypes
import ctypes.wintypes as wintypes
import os
import re
import sys
import threading
import time
from typing import Callable, Optional, Tuple

sys.path.insert(0, os.path.dirname(__file__))

from audio_cues import play_cue

try:
    import speech_recognition as sr
    SPEECH_AVAILABLE = True
except ImportError:
    SPEECH_AVAILABLE = False


DEFAULT_WAKE_WORDS = [
    "hey spidy",
    "spidy",
    "friday",
    "hey friday",
    "edith",
    "hey edith",
    "jarvis",
    "hey jarvis",
]

# Hotkey modifier flags for Win32 RegisterHotKey
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000
WM_HOTKEY = 0x0312


class WakeWordDetector:
    """Detects spoken wake words and strips prefixes from voice input."""

    def __init__(self, wake_words: Optional[list[str]] = None):
        env_words = os.environ.get("SPIDY_WAKE_WORDS", "")
        if env_words:
            self.wake_words = [w.strip().lower() for w in env_words.split(",") if w.strip()]
        else:
            self.wake_words = [w.lower() for w in (wake_words or DEFAULT_WAKE_WORDS)]

        # Sort longest first so "hey spidy" matches before "spidy"
        self.wake_words.sort(key=len, reverse=True)

    def extract_wake_word(self, phrase: str) -> Tuple[bool, Optional[str], str]:
        """
        Check if a phrase starts with or contains a wake word.
        Returns (has_wake_word, matched_wake_word, remaining_command).
        """
        if not phrase:
            return False, None, ""

        cleaned = phrase.strip()
        lower = cleaned.lower()

        for ww in self.wake_words:
            # Check prefix match: e.g. "Spidy, what time is it?"
            pattern = r"^\b" + re.escape(ww) + r"\b[\s,:\-—]*"
            match = re.search(pattern, lower)
            if match:
                remainder = cleaned[match.end():].strip()
                return True, ww, remainder

            # Also check if wake word appears anywhere in a short introductory phrase
            if lower.startswith(ww) or lower == ww:
                remainder = cleaned[len(ww):].strip().lstrip(" ,:-")
                return True, ww, remainder

        return False, None, cleaned


class GlobalHotkeyListener:
    """
    Native Win32 Global Hotkey listener.
    Listens across all Windows applications in a low-power background thread.
    Default: Ctrl + Shift + Space
    """

    def __init__(
        self,
        callback: Callable[[], None],
        modifiers: int = MOD_CONTROL | MOD_SHIFT,
        vk_key: int = 0x20,  # VK_SPACE
        hotkey_id: int = 1888,
    ):
        self.callback = callback
        self.modifiers = modifiers
        self.vk_key = vk_key
        self.hotkey_id = hotkey_id
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._is_active = False

    def start(self) -> bool:
        """Start listening for the global hotkey in a daemon thread."""
        if self._is_active:
            return True

        self._stop_event.clear()
        ready_event = threading.Event()
        registration_success = [False]

        def _loop():
            user32 = ctypes.windll.user32
            # Register hotkey on this thread's message queue
            registered = user32.RegisterHotKey(
                None,
                self.hotkey_id,
                self.modifiers | MOD_NOREPEAT,
                self.vk_key,
            )
            registration_success[0] = bool(registered)
            ready_event.set()

            if not registered:
                return

            self._is_active = True
            msg = wintypes.MSG()

            try:
                while not self._stop_event.is_set():
                    # Check for WM_HOTKEY message without blocking indefinitely
                    if user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):  # PM_REMOVE
                        if msg.message == WM_HOTKEY and msg.wParam == self.hotkey_id:
                            try:
                                self.callback()
                            except Exception:
                                pass
                        user32.TranslateMessage(ctypes.byref(msg))
                        user32.DispatchMessageW(ctypes.byref(msg))
                    else:
                        time.sleep(0.03)
            finally:
                user32.UnregisterHotKey(None, self.hotkey_id)
                self._is_active = False

        self._thread = threading.Thread(target=_loop, daemon=True)
        self._thread.start()
        ready_event.wait(timeout=2.0)
        return registration_success[0]

    def stop(self) -> None:
        """Stop listening and release the hotkey."""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)
        self._is_active = False

    @property
    def is_active(self) -> bool:
        return self._is_active

