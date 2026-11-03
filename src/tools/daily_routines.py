# src/tools/daily_routines.py
"""
Tool: Daily Productivity Routines (Phase V2.6)

Executes compound everyday assistant routines:
- Morning Briefing: "Good morning / Start my workday"
- Day Wrap-Up: "Wrap up my day / End workday"
- Focus Mode: "Focus mode / Deep work"
- Topic Research: "Research topic [X]"
"""

import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE
from routines import ProductivityRoutines


class DailyRoutinesTool(Tool):
    """Executes pre-built compound everyday personal productivity routines."""

    def __init__(self, workspace_path: str = None):
        super().__init__()
        self.routines = ProductivityRoutines(workspace_path=workspace_path)

    @property
    def name(self) -> str:
        return "daily_routines"

    @property
    def description(self) -> str:
        return (
            "Execute everyday compound assistant routines: 'morning_briefing' (health check, time, active priorities), "
            "'wrap_up_day' (git status, daily audit log summary, reminder of open tasks), "
            "'focus_mode' (deep work session timer and distraction-free logging), or "
            "'research_topic' (generates a technical research dossier and executive summary)."
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "morning briefing",
            "good morning",
            "start my workday",
            "start workday",
            "morning routine",
            "start day",
            "wrap up day",
            "wrap up my day",
            "end workday",
            "evening routine",
            "finish day",
            "wrap up",
            "focus mode",
            "start focus",
            "deep work",
            "focus session",
            "research topic",
            "research",
            "deep dive on",
        ]

    def execute(self, **params) -> ToolResult:
        target = params.get("target", "").strip()
        routine = params.get("routine", "").strip().lower()
        keyword = params.get("_keyword", "").strip().lower()

        combined = f"{routine} {keyword} {target}".lower()

        # 1. Morning Briefing Routine
        if any(w in combined for w in ["morning", "start my workday", "start workday", "start day"]):
            res = self.routines.morning_briefing()
            return ToolResult(
                success=res.success,
                message=res.spoken_summary,
                data=res.details,
            )

        # 2. Wrap Up Day Routine
        if any(w in combined for w in ["wrap up", "end workday", "finish day", "evening routine"]):
            res = self.routines.wrap_up_day()
            return ToolResult(
                success=res.success,
                message=res.spoken_summary,
                data=res.details,
            )

        # 3. Focus Mode Routine
        if any(w in combined for w in ["focus", "deep work"]):
            # Extract duration in minutes if specified
            dur_match = re.search(r"(\d+)\s*(?:min|minute)", combined)
            duration = int(dur_match.group(1)) if dur_match else 25

            # Extract goal if specified
            goal = "Deep Work"
            goal_match = re.search(r"(?:for|on)\s+([a-zA-Z0-9_\- ]+)", target, re.IGNORECASE)
            if goal_match:
                goal = goal_match.group(1).strip()

            res = self.routines.focus_mode(duration_minutes=duration, goal=goal)
            return ToolResult(
                success=res.success,
                message=res.spoken_summary,
                data=res.details,
            )

        # 4. Research Topic Routine
        if any(w in combined for w in ["research", "deep dive"]):
            # Clean topic string by removing keywords
            topic = target
            for prefix in ["research topic", "research", "deep dive on", "deep dive"]:
                if topic.lower().startswith(prefix):
                    topic = topic[len(prefix):].strip()
                    break

            if not topic:
                # If topic was passed in target without prefix
                topic = target or "AI Operating Systems"

            res = self.routines.research_topic(topic=topic)
            return ToolResult(
                success=res.success,
                message=res.spoken_summary,
                data=res.details,
            )

        # Fallback: Default to morning briefing if ambiguous
        res = self.routines.morning_briefing()
        return ToolResult(
            success=res.success,
            message=res.spoken_summary,
            data=res.details,
        )

