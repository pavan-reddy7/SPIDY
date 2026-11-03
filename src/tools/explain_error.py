# src/tools/explain_error.py
"""
Tool: Code Error & Traceback Diagnoser (Phase V3.6)

Parses programming exceptions and stack traces to isolate root cause and remediation.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE
from coding_engine import get_coding_engine


class ExplainErrorTool(Tool):
    """Diagnose code errors, exceptions, and stack traces with targeted fix advice."""

    @property
    def name(self) -> str:
        return "explain_code_error"

    @property
    def description(self) -> str:
        return (
            "Analyze a compiler error, exception, or traceback to diagnose the root cause and suggested fix. "
            "Examples: 'explain this error', 'diagnose exception', 'why did my code fail', 'debug traceback'."
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "explain error",
            "explain this error",
            "diagnose error",
            "what is this error",
            "why did my test fail",
            "explain bug",
            "debug error",
            "fix error",
            "diagnose traceback",
        ]

    def execute(self, **params) -> ToolResult:
        engine = get_coding_engine()
        error_text = params.get("error_text") or params.get("traceback") or params.get("error") or params.get("message")
        file_path = params.get("file_path") or params.get("file")

        if not error_text:
            return ToolResult(
                success=False,
                message="Please provide the error message or traceback snippet to diagnose, Sir.",
                data={"error": "Missing error text or traceback to analyze."},
            )

        diagnosis = engine.diagnose_error(error_text=str(error_text), file_path=file_path)

        lines = [
            f"Error Diagnosis: [{diagnosis['error_type']}]",
            f"  Message: {diagnosis['error_message']}",
        ]

        if diagnosis.get("file"):
            lines.append(f"  Location: {diagnosis['file']}" + (f": line {diagnosis['line']}" if diagnosis.get("line") else ""))

        lines.append(f"\nRoot Cause: {diagnosis['root_cause']}")
        lines.append(f"Recommended Fix: {diagnosis['recommendation']}")

        return ToolResult(
            success=True,
            message="\n".join(lines),
            data=diagnosis,
        )

