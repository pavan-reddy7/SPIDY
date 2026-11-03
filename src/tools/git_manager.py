# src/tools/git_manager.py
"""
Tool: Git Manager & Diff Reviewer (Phase V3.6)

Inspects repository changes, uncommitted diffs, and generates conventional commit suggestions.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE, PERMISSION_CONFIRM
from coding_engine import get_coding_engine


class GitManagerTool(Tool):
    """Inspect Git repository status, modified files, diffs, and generate commit drafts."""

    @property
    def name(self) -> str:
        return "git_manager"

    @property
    def description(self) -> str:
        return (
            "Inspect Git status, review uncommitted changes, check branch diffs, "
            "and suggest conventional commit messages. "
            "Examples: 'git status', 'what changes have i made', 'review git diff', 'suggest commit message'."
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "git status",
            "git diff",
            "git changes",
            "uncommitted changes",
            "git review",
            "review git",
            "suggest commit",
            "git commit message",
            "what changed in git",
            "check git",
        ]

    def execute(self, **params) -> ToolResult:
        engine = get_coding_engine()
        repo_dir = params.get("repo_dir") or params.get("path")

        info = engine.inspect_git(repo_dir=repo_dir)

        if not info.get("is_repo"):
            return ToolResult(
                success=False,
                message=f"Git check failed: {info.get('error', 'Not a git repository.')}",
                data={"error": info.get("error", "Not a git repository.")},
            )

        if info.get("is_clean"):
            return ToolResult(
                success=True,
                message=f"Git repository on branch '{info['branch']}' is clean with zero uncommitted changes.",
                data=info,
            )

        lines = [
            f"Repository: {info['repo_path']}",
            f"Branch: {info['branch']} (Uncommitted Changes: {info['total_changes']})",
        ]

        if info.get("modified_files"):
            lines.append("  Modified:")
            for f in info["modified_files"][:8]:
                lines.append(f"    • {f}")
            if len(info["modified_files"]) > 8:
                lines.append(f"    ... and {len(info['modified_files']) - 8} more")

        if info.get("untracked_files"):
            lines.append("  Untracked:")
            for f in info["untracked_files"][:8]:
                lines.append(f"    • {f}")
            if len(info["untracked_files"]) > 8:
                lines.append(f"    ... and {len(info['untracked_files']) - 8} more")

        if info.get("diff_stat"):
            lines.append("\nDiff Stat:")
            lines.append(f"  {info['diff_stat']}")

        if info.get("suggested_commit"):
            lines.append(f"\nSuggested Conventional Commit: \"{info['suggested_commit']}\"")

        return ToolResult(
            success=True,
            message="\n".join(lines),
            data=info,
        )

