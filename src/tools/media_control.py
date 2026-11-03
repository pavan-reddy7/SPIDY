# src/tools/media_control.py
"""
Tool: PC Media & Master Volume Control (Phase V3.7)

Controls Windows master audio volume, mute state, and media playback (play/pause, next/prev track).
Operates directly via native Win32 virtual keyboard events (zero bloat, instantaneous response).
"""

import ctypes
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE

# Win32 Virtual Key Codes
VK_VOLUME_MUTE = 0xAD
VK_VOLUME_DOWN = 0xAE
VK_VOLUME_UP = 0xAF
VK_MEDIA_NEXT_TRACK = 0xB0
VK_MEDIA_PREV_TRACK = 0xB1
VK_MEDIA_STOP = 0xB2
VK_MEDIA_PLAY_PAUSE = 0xB3

KEYEVENTF_KEYUP = 0x0002


def _send_key(vk_code: int, repeat: int = 1) -> None:
    """Send key down and key up events via user32."""
    if not hasattr(ctypes, "windll") or not hasattr(ctypes.windll, "user32"):
        return
    user32 = ctypes.windll.user32
    for _ in range(repeat):
        user32.keybd_event(vk_code, 0, 0, 0)
        time.sleep(0.02)
        user32.keybd_event(vk_code, 0, KEYEVENTF_KEYUP, 0)
        time.sleep(0.02)


class MediaControlTool(Tool):
    """Control Windows master volume, mute, and media playback."""

    @property
    def name(self) -> str:
        return "media_control"

    @property
    def description(self) -> str:
        return (
            "Control PC audio volume and media playback on Windows. "
            "Actions: 'volume_up', 'volume_down', 'mute', 'unmute', 'play', 'pause', 'next_track', 'prev_track'. "
            "Examples: 'turn volume up', 'mute sound', 'pause music', 'next track', 'unmute'."
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "volume up",
            "volume down",
            "turn volume up",
            "turn volume down",
            "mute",
            "unmute",
            "mute audio",
            "unmute audio",
            "pause music",
            "play music",
            "pause video",
            "play video",
            "next song",
            "next track",
            "previous track",
            "prev song",
            "media control",
        ]

    def execute(self, **params) -> ToolResult:
        action = params.get("action", "").lower().strip()
        steps = int(params.get("steps", 2))

        # Auto-detect action if not explicit
        raw_cmd = (params.get("command") or "").lower()
        if not action and raw_cmd:
            if "up" in raw_cmd or "louder" in raw_cmd or "higher" in raw_cmd:
                action = "volume_up"
            elif "down" in raw_cmd or "softer" in raw_cmd or "lower" in raw_cmd:
                action = "volume_down"
            elif "unmute" in raw_cmd:
                action = "unmute"
            elif "mute" in raw_cmd:
                action = "mute"
            elif "pause" in raw_cmd:
                action = "pause"
            elif "play" in raw_cmd or "resume" in raw_cmd:
                action = "play"
            elif "next" in raw_cmd or "skip" in raw_cmd:
                action = "next_track"
            elif "prev" in raw_cmd or "back" in raw_cmd:
                action = "prev_track"

        if action == "volume_up":
            _send_key(VK_VOLUME_UP, repeat=steps)
            return ToolResult(success=True, message=f"Master volume increased ({steps} step{'s' if steps != 1 else ''}).")
        elif action == "volume_down":
            _send_key(VK_VOLUME_DOWN, repeat=steps)
            return ToolResult(success=True, message=f"Master volume decreased ({steps} step{'s' if steps != 1 else ''}).")
        elif action in ("mute", "unmute"):
            _send_key(VK_VOLUME_MUTE)
            return ToolResult(success=True, message="Master volume mute state toggled.")
        elif action in ("play", "pause", "play_pause"):
            _send_key(VK_MEDIA_PLAY_PAUSE)
            return ToolResult(success=True, message="Media playback toggled (Play/Pause).")
        elif action in ("next_track", "skip", "next"):
            _send_key(VK_MEDIA_NEXT_TRACK)
            return ToolResult(success=True, message="Skipped to next media track.")
        elif action in ("prev_track", "previous_track", "prev"):
            _send_key(VK_MEDIA_PREV_TRACK)
            return ToolResult(success=True, message="Returned to previous media track.")
        else:
            return ToolResult(
                success=False,
                message="Supported actions: volume_up, volume_down, mute, unmute, play, pause, next_track, prev_track.",
                data={"error": f"Unrecognized media action '{action}'."},
            )

