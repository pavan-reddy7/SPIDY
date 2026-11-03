# src/tools/quick_web_answer.py
"""
Tool: Quick Web Answer (Phase V3.9)

Provides fast, direct factual answers and encyclopedic summaries using DuckDuckGo and Wikipedia
without launching heavy browser sessions.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE
from web_intel import get_web_intel


class QuickWebAnswerTool(Tool):
    """Retrieve instant factual information and summaries from the web."""

    @property
    def name(self) -> str:
        return "quick_web_answer"

    @property
    def description(self) -> str:
        return (
            "Lookup fast factual information, definitions, people, technologies, and concepts online. "
            "Examples: 'who is Alan Turing', 'what is quantum computing', 'tell me about Python language'."
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "who is",
            "what is",
            "tell me about",
            "search web for",
            "lookup",
            "look up",
            "define",
            "information on",
            "quick search",
            "fact check",
        ]

    def execute(self, **params) -> ToolResult:
        engine = get_web_intel()
        query = params.get("query") or params.get("target") or params.get("text") or params.get("term")

        if not query:
            return ToolResult(
                success=False,
                message="What topic or person would you like me to look up, Sir?",
                data={"error": "Missing search query."},
            )

        res = engine.get_instant_answer(str(query))

        if not res.get("found"):
            return ToolResult(
                success=False,
                message=f"No direct encyclopedic summary found online for '{query}'. You can try browsing the web directly.",
                data=res,
            )

        message_parts = [
            f"Intel on '{res['query']}':",
            f"{res['summary']}",
        ]

        if res.get("source") and res.get("url"):
            message_parts.append(f"\nSource: {res['source']} ({res['url']})")

        return ToolResult(
            success=True,
            message="\n".join(message_parts),
            data=res,
        )
