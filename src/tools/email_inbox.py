# src/tools/email_inbox.py
"""
Tool: Email Inbox (Milestone 5)

Reads unread emails and produces executive inbox summaries.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE
from email_engine import get_email_engine


class EmailInboxTool(Tool):
    """Check unread emails and view inbox summary."""

    @property
    def name(self) -> str:
        return "email_inbox"

    @property
    def description(self) -> str:
        return (
            "Check unread emails and summarize inbox items. "
            "Examples: 'check my email', 'unread emails', 'summarize inbox', 'read latest email'."
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "check my email",
            "check email",
            "unread emails",
            "inbox summary",
            "summarize inbox",
            "read emails",
            "read latest email",
            "check inbox",
        ]

    def execute(self, **params) -> ToolResult:
        engine = get_email_engine()
        target = params.get("target", "").strip()

        # If user asked for specific email
        if target and ("read" in target.lower() or "detail" in target.lower()):
            clean_term = target.replace("read", "").replace("email", "").strip()
            if clean_term:
                email = engine.get_email(clean_term)
                if email:
                    engine.mark_read(email["id"])
                    details = f"From: {email['sender']}\nSubject: {email['subject']}\n\n{email['body']}"
                    return ToolResult(success=True, message=details, data=email)

        summary_text = engine.summarize_inbox()
        unread_list = engine.list_unread(limit=5)
        return ToolResult(success=True, message=summary_text, data={"unread": unread_list})

