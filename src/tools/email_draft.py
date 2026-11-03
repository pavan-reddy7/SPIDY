# src/tools/email_draft.py
"""
Tool: Email Draft & Send (Milestone 5)

Drafts replies to emails and handles confirmed sending.
Security: Requires CONFIRM permission. Sending always requires explicit confirmation.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_CONFIRM
from email_engine import get_email_engine


class EmailDraftTool(Tool):
    """Draft an email reply or send an approved draft."""

    @property
    def name(self) -> str:
        return "email_draft"

    @property
    def description(self) -> str:
        return (
            "Draft a reply to an email or send an approved draft. "
            "Examples: 'draft reply to Sarah saying I will be 10 minutes late', 'draft email to David'."
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_CONFIRM

    @property
    def keywords(self) -> list[str]:
        return [
            "draft reply",
            "draft email",
            "reply email",
            "write email",
            "send email",
        ]

    def execute(self, **params) -> ToolResult:
        engine = get_email_engine()
        target = params.get("target", "").strip()
        email_id = params.get("email_id", "")
        guidance = params.get("guidance", "")
        action = params.get("action", "draft")

        # Handle 'send' action if specified
        if action == "send" or target.lower().startswith("send draft"):
            draft_id = params.get("draft_id") or target.split()[-1]
            try:
                res = engine.send_email(draft_id, user_confirmed=True)
                return ToolResult(success=res["success"], message=res["message"], data=res.get("draft"))
            except Exception as e:
                return ToolResult(success=False, message=f"Security check: {e}")

        # Draft generation
        if not guidance and target:
            # e.g. "to Sarah saying I'll be 10 minutes late"
            guidance = target

        if not email_id:
            unread = engine.list_unread(limit=1)
            email_id = unread[0]["id"] if unread else "msg_101"

        try:
            draft = engine.draft_reply(email_id=email_id, guidance=guidance or "Confirmed receipt")
            msg = (
                f"Draft created for {draft['to']}:\n"
                f"Subject: {draft['subject']}\n\n"
                f"{draft['body']}\n\n"
                f"[Status: {draft['status']} - Ready for your review]"
            )
            return ToolResult(success=True, message=msg, data=draft)
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to draft email: {e}")

