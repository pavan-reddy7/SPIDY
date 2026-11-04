# src/tools/look_at_screen.py
"""
Tool: Look At Screen (Multimodal AI Vision)

Captures the user's screen or active window and analyzes it visually using
Gemini Multimodal Vision.

Can answer:
- "Look at my screen and tell me what is wrong"
- "What is open on my screen right now?"
- "Inspect this error in my terminal"
- "Summarize the open web page or document"
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE
from vision_agent import inspect_screen


class LookAtScreenTool(Tool):
    """Inspect and understand the screen or active window using multimodal AI vision."""

    @property
    def name(self) -> str:
        return "look_at_screen"

    @property
    def description(self) -> str:
        return (
            "Visually inspect what is currently displayed on the desktop or active window using AI vision. "
            "Use this tool when the user asks you to look at their screen, explain what is on screen, "
            "find bugs or errors in visible code, or summarize an open document or web page."
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "look at screen",
            "look at my screen",
            "inspect screen",
            "inspect my screen",
            "what is on my screen",
            "what's on my screen",
            "check screen",
            "check my screen",
            "see screen",
            "analyze screen",
            "analyze my screen",
            "look at this",
            "look at window",
            "what is in the background",
            "what background apps are open",
            "what is open in chrome",
            "what tabs are open",
            "what am i working on",
            "check background apps",
        ]

    def execute(self, **params) -> ToolResult:
        query = (
            params.get("query")
            or params.get("target")
            or params.get("question")
            or "What is on my screen? Point out any open apps, errors, or key information."
        )
        mode = "window" if any(w in query.lower() for w in ["window", "active", "foreground"]) else "full"

        try:
            analysis = inspect_screen(user_question=query, target=mode)
            return ToolResult(
                success=True,
                message=analysis,
                data={"query": query, "mode": mode}
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Vision inspection failed: {e}"
            )

