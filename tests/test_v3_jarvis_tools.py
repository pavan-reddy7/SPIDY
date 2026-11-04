# tests/test_v3_jarvis_tools.py
"""
Tests for SPIDY Phase V3.8 Jarvis Suite Tools:
- focus_window
- clipboard_control
- battery_status
- network_diagnostics
- display_brightness
- keyboard_action
- process_manager
- quick_notes
- open_application
"""

import os
import sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tool_base import ToolRegistry


@pytest.fixture(scope="module")
def registry():
    reg = ToolRegistry()
    reg.discover(os.path.join(os.path.dirname(__file__), "..", "src", "tools"))
    return reg


def test_battery_status_tool(registry):
    tool = registry.get("battery_status")
    assert tool is not None
    res = tool.execute()
    assert res.success is True
    assert "Battery" in res.message or "AC" in res.message


def test_network_diagnostics_tool(registry):
    tool = registry.get("network_diagnostics")
    assert tool is not None
    res = tool.execute()
    assert res.success is True
    assert "Network Telemetry" in res.message


def test_display_brightness_tool(registry):
    tool = registry.get("display_brightness")
    assert tool is not None
    res = tool.execute()
    assert res.success is True
    assert "brightness" in res.message.lower()


def test_clipboard_control_tool(registry):
    tool = registry.get("clipboard_control")
    assert tool is not None
    # Write test
    w_res = tool.execute(action="write", text="JARVIS_TEST_PAYLOAD")
    assert w_res.success is True

    # Read test
    r_res = tool.execute(action="read")
    assert r_res.success is True
    assert "JARVIS_TEST_PAYLOAD" in r_res.message


def test_process_manager_top_ram(registry):
    tool = registry.get("process_manager")
    assert tool is not None
    res = tool.execute(action="top_ram")
    assert res.success is True
    assert "processes" in res.message.lower()
    assert len(res.data.get("processes", [])) > 0


def test_process_manager_top_cpu(registry):
    tool = registry.get("process_manager")
    assert tool is not None
    res = tool.execute(action="top_cpu")
    assert res.success is True
    assert "processes" in res.message.lower()


def test_process_manager_block_critical_kill(registry):
    tool = registry.get("process_manager")
    assert tool is not None
    res = tool.execute(action="kill", target="csrss.exe")
    assert res.success is False
    assert "critical system process" in res.message.lower()


def test_quick_notes_crud(registry):
    tool = registry.get("quick_notes")
    assert tool is not None

    # Clear first
    tool.execute(action="clear")

    # Add note
    add_res = tool.execute(action="add", text="Jarvis test note 42")
    assert add_res.success is True
    assert "Jarvis test note 42" in add_res.message

    # List notes
    list_res = tool.execute(action="list")
    assert list_res.success is True
    assert "Jarvis test note 42" in list_res.message

    # Delete note 1
    del_res = tool.execute(action="delete", text="1")
    assert del_res.success is True

    # Check empty
    empty_res = tool.execute(action="list")
    assert "no saved notes" in empty_res.message.lower()


def test_open_application_web_app(registry):
    tool = registry.get("open_application")
    assert tool is not None
    # Test leetcode alias
    res = tool.execute(target="leetcode")
    assert res.success is True
    assert "LeetCode" in res.message


def test_llm_brain_conversational_intelligence(registry):
    from llm_brain import LLMBrain
    brain = LLMBrain(registry)
    if brain.is_available():
        res = brain.process("What is the time complexity of quicksort?")
        assert res.success is True
        assert len(res.response_text) > 30
        assert "quicksort" in res.response_text.lower() or "o(" in res.response_text.lower()


def test_send_chat_message_tool_discovery(registry):
    tool = registry.get("send_chat_message")
    assert tool is not None
    assert tool.permission_level == "SAFE"
    # Parameter check
    res = tool.execute(recipient="", message="")
    assert res.success is False
    assert "recipient" in res.message.lower() or "contact" in res.message.lower()


def test_click_on_screen_tool_discovery(registry):
    tool = registry.get("click_on_screen")
    assert tool is not None
    assert tool.permission_level == "SAFE"
    res = tool.execute(target="")
    assert res.success is False
    assert "specify" in res.message.lower()



