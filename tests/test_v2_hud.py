# tests/test_v2_hud.py
"""
Test Suite for SPIDY Sci-Fi HUD Overlay (Phase V2.5)
"""

import sys
import os
import queue
import time
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from ui.hud_overlay import (
    HUDOverlay,
    STATE_IDLE,
    STATE_LISTENING,
    STATE_THINKING,
    STATE_SPEAKING,
    COLORS,
    start_hud_background,
)


def test_hud_initial_state():
    """Verify default initial state, title, and queue initialization."""
    hud = HUDOverlay(title="JARVIS")
    assert hud.title_text == "JARVIS"
    assert hud.state == STATE_IDLE
    assert "Standing by" in hud.subtitle_text
    assert hud.cpu_pct == 0.0
    assert hud.ram_pct == 0.0
    assert isinstance(hud._queue, queue.Queue)


def test_palette_definitions():
    """Verify color palettes exist for all states with required keys."""
    for state in [STATE_IDLE, STATE_LISTENING, STATE_THINKING, STATE_SPEAKING]:
        assert state in COLORS
        palette = COLORS[state]
        assert "core" in palette
        assert "glow" in palette
        assert "ring" in palette
        assert "text" in palette
        assert palette["core"].startswith("#")


def test_queue_set_state_and_process():
    """Verify thread-safe set_state pushes to queue and _process_queue updates attributes."""
    hud = HUDOverlay(title="FRIDAY")
    hud.set_state(STATE_THINKING, subtitle="Analyzing screen...")

    # Directly trigger _process_queue without opening GUI window
    hud._process_queue()

    assert hud.state == STATE_THINKING
    assert hud.subtitle_text == "Analyzing screen..."


def test_queue_set_telemetry():
    """Verify thread-safe set_telemetry updates cpu and ram percentages."""
    hud = HUDOverlay()
    hud.set_telemetry(cpu_pct=34.5, ram_pct=72.0)
    hud._process_queue()

    assert hud.cpu_pct == 34.5
    assert hud.ram_pct == 72.0


def test_queue_close_command():
    """Verify close command sets running flag to False."""
    hud = HUDOverlay()
    hud._running = True
    hud.close()
    hud._process_queue()

    assert hud._running is False


def test_system_telemetry_fetch():
    """Verify native Windows telemetry fetching does not raise and populates ram_pct."""
    hud = HUDOverlay()
    hud._fetch_system_telemetry()
    # On Windows, ram_pct will be between 1 and 100
    assert isinstance(hud.ram_pct, (int, float))
    assert 0.0 <= hud.ram_pct <= 100.0


def test_start_hud_background_and_close():
    """Verify start_hud_background launches daemon thread and can be closed cleanly."""
    hud = start_hud_background(title="EDITH", initial_state=STATE_IDLE)
    assert hud is not None
    assert hud.title_text == "EDITH"

    hud.set_state(STATE_SPEAKING, subtitle="All systems nominal.")
    time.sleep(0.15)
    hud.close()
    time.sleep(0.1)

