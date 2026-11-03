# src/tools/calendar_create.py
"""
Tool: Calendar Create Event (Milestone 5)

Schedules a new meeting or event in the calendar.
"""

import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_CONFIRM
from calendar_engine import get_calendar_engine


class CalendarCreateTool(Tool):
    """Add a new event or meeting to the calendar."""

    @property
    def name(self) -> str:
        return "calendar_create"

    @property
    def description(self) -> str:
        return (
            "Create a new calendar event or meeting. "
            "Examples: 'schedule meeting Sprint Review at 3 PM', 'add event Team Lunch tomorrow at 12 PM'."
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_CONFIRM

    @property
    def keywords(self) -> list[str]:
        return [
            "schedule meeting",
            "create event",
            "add event",
            "book meeting",
            "create calendar event",
            "schedule event",
        ]

    def execute(self, **params) -> ToolResult:
        engine = get_calendar_engine()
        target = params.get("target", "").strip()
        title = params.get("title", "")
        start_time = params.get("start_time", "")
        duration = int(params.get("duration", 30))

        if not title and target:
            # Parse target format: e.g. "Sprint Review at 3 PM" or "meeting with Alex tomorrow at 10 AM"
            at_split = re.split(r"\s+at\s+", target, maxsplit=1, flags=re.IGNORECASE)
            if len(at_split) == 2:
                title = at_split[0].strip()
                start_time = at_split[1].strip()
            else:
                title = target
                start_time = "in 1 hour"

        if not title:
            return ToolResult(success=False, message="Please specify a title for the calendar event.")

        if not start_time:
            start_time = "in 1 hour"

        try:
            event = engine.create_event(title=title, start_time=start_time, duration_minutes=duration)
            msg = f"Event scheduled: '{event['title']}' starting at {event['start_time']} ({duration} min)."
            return ToolResult(success=True, message=msg, data=event)
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to create event: {e}")

