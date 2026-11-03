# src/tools/test_runner.py
"""
Tool: Project Test Runner (Phase V3.6)

Executes unit test suites (pytest, unittest), parses results, and pinpoints failures.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE
from coding_engine import get_coding_engine


class TestRunnerTool(Tool):
    """Execute project unit tests safely and format failure tracebacks."""

    @property
    def name(self) -> str:
        return "run_project_tests"

    @property
    def description(self) -> str:
        return (
            "Run project unit tests using pytest or unittest, reporting passed/failed counts and exact failure reasons. "
            "Examples: 'run tests', 'run pytest', 'run unit tests', 'run tests in tests/test_v3_coding.py'."
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "run tests",
            "run project tests",
            "run pytest",
            "test suite",
            "run unit tests",
            "check tests",
            "test results",
            "tell me what failed",
            "execute tests",
        ]

    def execute(self, **params) -> ToolResult:
        engine = get_coding_engine()
        framework = params.get("framework", "pytest")
        target_path = params.get("target_path") or params.get("path") or params.get("file")
        filter_keyword = params.get("filter_keyword") or params.get("keyword")

        res = engine.run_tests(
            framework=framework,
            target_path=target_path,
            filter_keyword=filter_keyword,
        )

        if not res.get("success") and res.get("error"):
            return ToolResult(
                success=False,
                message=f"Test run aborted: {res['error']}",
                data=res,
            )

        summary_lines = [
            f"Test Suite Execution ({res.get('framework', 'pytest').upper()}):",
            f"  Status: {'PASSED (100%)' if res['success'] else 'FAILED'}",
            f"  Metrics: {res['passed']} passed, {res['failed']} failed, {res['errors']} errors, {res['skipped']} skipped ({res['duration']})",
        ]

        if res.get("failures"):
            summary_lines.append("\nFailure Breakdown:")
            for f in res["failures"][:4]:
                summary_lines.append(f"  • {f['name']}: {f['message']}")

        return ToolResult(
            success=res["success"],
            message="\n".join(summary_lines),
            data=res,
        )

