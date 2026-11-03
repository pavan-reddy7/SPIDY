# tests/test_v2_routines.py
"""
Test Suite for SPIDY Everyday Productivity Routines (Phase V2.6)
"""

import os
import pathlib
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from routines import ProductivityRoutines, RoutineResult
from tool_base import ToolRegistry, PERMISSION_SAFE
from tools.daily_routines import DailyRoutinesTool
from intent_parser import parse_intent


@pytest.fixture
def routines(tmp_path):
    """Fixture providing ProductivityRoutines with a workspace directory."""
    return ProductivityRoutines(workspace_path=str(tmp_path))


def test_morning_briefing(routines):
    """Verify Morning Briefing executes, reports system health, and formats spoken summary."""
    res = routines.morning_briefing()

    assert isinstance(res, RoutineResult)
    assert res.success is True
    assert res.routine == "morning_briefing"
    assert "Good morning, Sir" in res.spoken_summary
    assert "ram" in res.details
    assert "disk" in res.details
    assert "memory_count" in res.details
    assert isinstance(res.details["ram"]["load_pct"], int)


def test_wrap_up_day(routines):
    """Verify Day Wrap-Up inspects Git workspace and audit logs."""
    res = routines.wrap_up_day()

    assert isinstance(res, RoutineResult)
    assert res.success is True
    assert res.routine == "wrap_up_day"
    assert "Wrapping up your workday" in res.spoken_summary
    assert "git" in res.details
    assert "audit" in res.details
    assert "memory_count" in res.details


def test_focus_mode(routines):
    """Verify Focus Mode logs deep work session and formats calm confirmation."""
    res = routines.focus_mode(duration_minutes=35, goal="Refactoring Neural Audio")

    assert isinstance(res, RoutineResult)
    assert res.success is True
    assert res.routine == "focus_mode"
    assert "35 minutes" in res.spoken_summary
    assert "Refactoring Neural Audio" in res.spoken_summary
    assert res.details["duration_minutes"] == 35
    assert res.details["goal"] == "Refactoring Neural Audio"
    assert res.details["status"] == "active"


def test_research_topic(routines, tmp_path):
    """Verify Research Topic compiles and writes clean markdown research dossier."""
    res = routines.research_topic("Edge Computing In Modern Robotics", output_dir=tmp_path)

    assert isinstance(res, RoutineResult)
    assert res.success is True
    assert res.routine == "research_topic"
    assert "Edge Computing In Modern Robotics" in res.details["topic"]

    target_file = pathlib.Path(res.details["file_path"])
    assert target_file.exists()

    content = target_file.read_text(encoding="utf-8")
    assert "# Research Dossier: Edge Computing In Modern Robotics" in content
    assert "## 1. Executive Summary" in content
    assert "## 2. Core Concepts" in content or "## 2. Key Concepts" in content


def test_research_topic_empty(routines):
    """Verify empty research topic gracefully fails with error notice."""
    res = routines.research_topic("   ")
    assert res.success is False
    assert "specify a topic" in res.spoken_summary


def test_daily_routines_tool_metadata():
    """Verify Tool interface compliance and safe permission level."""
    tool = DailyRoutinesTool()
    assert tool.name == "daily_routines"
    assert tool.permission_level == PERMISSION_SAFE
    assert "morning briefing" in tool.keywords
    assert "wrap up day" in tool.keywords
    assert "focus mode" in tool.keywords
    assert "research topic" in tool.keywords


def test_daily_routines_tool_dispatch():
    """Verify tool executes appropriate routine based on parameter keywords."""
    tool = DailyRoutinesTool()

    # Morning
    res_m = tool.execute(target="good morning")
    assert res_m.success is True
    assert "Good morning" in res_m.message

    # Wrap up
    res_w = tool.execute(target="wrap up my day")
    assert res_w.success is True
    assert "Wrapping up" in res_w.message

    # Focus mode
    res_f = tool.execute(target="focus mode 40 minutes on API Architecture")
    assert res_f.success is True
    assert "40 minutes" in res_f.message

    # Research
    res_r = tool.execute(target="research topic Quantum Telemetry")
    assert res_r.success is True
    assert "Quantum Telemetry" in res_r.message


def test_intent_parser_integration():
    """Verify ToolRegistry discovers daily_routines and parse_intent routes naturally."""
    registry = ToolRegistry()
    registry.register(DailyRoutinesTool())

    t1, p1 = parse_intent("good morning", registry)
    assert t1 is not None
    assert t1.name == "daily_routines"

    t2, p2 = parse_intent("wrap up day", registry)
    assert t2 is not None
    assert t2.name == "daily_routines"

    t3, p3 = parse_intent("focus mode", registry)
    assert t3 is not None
    assert t3.name == "daily_routines"

