# src/tools/calendar_agenda.py
"""
Tool: Calendar Agenda (Milestone 5)

Displays or speaks daily meetings, events, and free working blocks.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE
from calendar_engine import get_calendar_engine


class CalendarAgendaTool(Tool):
    """View today's meetings, schedule, and free slots."""

    @property
    def name(self) -> str:
        return "calendar_agenda"

    @property
    def description(self) -> str:
        return (
            "View scheduled meetings, daily agenda, and free time slots. "
            "Examples: 'what does my day look like', 'calendar agenda', 'my schedule', 'free slots'."
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "calendar agenda",
            "what does my day look like",
            "what's my schedule",
            "my schedule",
            "check calendar",
            "view calendar",
            "what meetings do i have",
            "daily agenda",
            "free slots",
        ]

    def execute(self, **params) -> ToolResult:
        engine = get_calendar_engine()
        target = params.get("target", "").lower()

        if "free" in target or "slots" in target or "open" in target:
            slots = engine.find_free_slots()
            if not slots:
                return ToolResult(success=True, message="No major free time blocks identified for today, Sir.")
            slot_lines = ["Available Free Working Slots Today:"]
            for s in slots:
                slot_lines.append(f"  • {s['start']} to {s['end']} ({s['duration_minutes']} min)")
            return ToolResult(success=True, message="\n".join(slot_lines), data={"free_slots": slots})

        agenda_text = engine.get_daily_agenda(date_filter="today")
        events = engine.list_events(date_filter="today")
        return ToolResult(success=True, message=agenda_text, data={"events": events})

