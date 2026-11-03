# src/email_engine.py
"""
SPIDY Workday Email Engine (Milestone 5)

Manages email triage, inbox summaries, and drafting replies:
- Reads unread messages with executive inbox summarization
- Drafts replies aligned with user guidance and Stark assistant tone
- Strict Security Boundary: Sending emails ALWAYS requires explicit user confirmation
- Persistent store for inbox and drafts in data/email_store.json and data/email_drafts.json
"""

from __future__ import annotations

from datetime import datetime
import json
import os
import threading
import time
from typing import Any, Dict, List, Optional

EMAIL_STORE_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "email_store.json")
DRAFTS_STORE_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "email_drafts.json")


DEFAULT_SEED_EMAILS = [
    {
        "id": "msg_101",
        "sender": "sarah.lead@company.com",
        "subject": "Sprint Demo & Release Candidate Review",
        "snippet": "Team, please ensure all milestone PRs are reviewed before our 2 PM sync.",
        "body": "Hi everyone,\n\nPlease make sure your milestone pull requests are submitted and verified before our 2:00 PM sync today. We want to test the release candidate.\n\nBest,\nSarah",
        "unread": True,
        "timestamp": datetime.now().isoformat(),
    },
    {
        "id": "msg_102",
        "sender": "alerts@github.com",
        "subject": "[GitHub] Security advisory: Dependabot updates applied",
        "snippet": "Dependabot has resolved 1 dependency warning in SPIDY.",
        "body": "Your repository has no high severity vulnerabilities. Dependabot automatically updated package versions.",
        "unread": True,
        "timestamp": datetime.now().isoformat(),
    },
    {
        "id": "msg_103",
        "sender": "david.architect@partners.io",
        "subject": "Architecture diagram for AI Agent workflow",
        "snippet": "Attached is the reviewed sequence diagram for multimodal visual verification.",
        "body": "Pavan,\n\nThe agentic planning flow looks great. Let's touch base tomorrow morning regarding the deployment.\n\nCheers,\nDavid",
        "unread": True,
        "timestamp": datetime.now().isoformat(),
    },
]


class EmailEngine:
    """Manages email triage, reading, and drafting with strict sending guardrails."""

    def __init__(self, store_path: str = EMAIL_STORE_PATH, drafts_path: str = DRAFTS_STORE_PATH):
        self.store_path = store_path
        self.drafts_path = drafts_path
        self._lock = threading.Lock()

        os.makedirs(os.path.dirname(self.store_path), exist_ok=True)
        if not os.path.exists(self.store_path):
            self._save_store({"messages": DEFAULT_SEED_EMAILS})
        if not os.path.exists(self.drafts_path):
            self._save_drafts({"drafts": []})

    def _load_store(self) -> Dict[str, Any]:
        try:
            with open(self.store_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {"messages": []}

    def _save_store(self, data: Dict[str, Any]) -> None:
        temp = f"{self.store_path}.tmp"
        with open(temp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        if os.path.exists(self.store_path):
            try:
                os.remove(self.store_path)
            except Exception:
                pass
        os.replace(temp, self.store_path)

    def _load_drafts(self) -> Dict[str, Any]:
        try:
            with open(self.drafts_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {"drafts": []}

    def _save_drafts(self, data: Dict[str, Any]) -> None:
        temp = f"{self.drafts_path}.tmp"
        with open(temp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        if os.path.exists(self.drafts_path):
            try:
                os.remove(self.drafts_path)
            except Exception:
                pass
        os.replace(temp, self.drafts_path)

    def list_unread(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Retrieve unread email messages."""
        with self._lock:
            data = self._load_store()
            msgs = [m for m in data.get("messages", []) if m.get("unread", False)]
            return msgs[:limit]

    def get_email(self, email_id: str) -> Optional[Dict[str, Any]]:
        """Find email by ID or subject substring."""
        with self._lock:
            data = self._load_store()
            for m in data.get("messages", []):
                if m.get("id") == email_id or email_id.lower() in m.get("subject", "").lower():
                    return m
        return None

    def mark_read(self, email_id: str) -> bool:
        """Mark email as read."""
        with self._lock:
            data = self._load_store()
            for m in data.get("messages", []):
                if m.get("id") == email_id:
                    m["unread"] = False
                    self._save_store(data)
                    return True
        return False

    def summarize_inbox(self) -> str:
        """Generate high-level spoken summary of pending inbox items."""
        unread = self.list_unread(limit=5)
        if not unread:
            return "Your inbox is completely clear, Sir. No unread messages."

        count = len(unread)
        senders = [m["sender"].split("@")[0].replace(".", " ").title() for m in unread[:3]]
        senders_str = ", ".join(senders)

        subjects = [f"'{m['subject']}'" for m in unread[:2]]
        subj_str = " and ".join(subjects)

        return (
            f"You have {count} unread email{'s' if count != 1 else ''}, Sir. "
            f"Latest messages are from {senders_str}, regarding {subj_str}."
        )

    def draft_reply(self, email_id: str, guidance: str) -> Dict[str, Any]:
        """
        Draft an email reply based on user directive.
        Saved with status 'DRAFT_PENDING_APPROVAL'.
        """
        target = self.get_email(email_id)
        recipient = target["sender"] if target else "colleague@company.com"
        subject = f"Re: {target['subject']}" if target else "Follow-up"

        # Compose polite, articulate body
        body_lines = [
            f"Hi {recipient.split('@')[0].split('.')[0].capitalize()},",
            "",
            f"Thank you for reaching out. {guidance.strip().capitalize()}.",
            "",
            "Best regards,\nPavan",
        ]
        body = "\n".join(body_lines)

        draft_id = f"draft_{int(time.time())}_{os.urandom(2).hex()}"
        draft_item = {
            "draft_id": draft_id,
            "original_email_id": email_id,
            "to": recipient,
            "subject": subject,
            "body": body,
            "status": "DRAFT_PENDING_APPROVAL",
            "created_at": datetime.now().isoformat(),
        }

        with self._lock:
            data = self._load_drafts()
            data.setdefault("drafts", []).append(draft_item)
            self._save_drafts(data)

        return draft_item

    def send_email(self, draft_id: str, user_confirmed: bool = False) -> Dict[str, Any]:
        """
        Send an email draft.
        STRICT SECURITY RULE: Will raise PermissionError if user_confirmed is not True!
        """
        if not user_confirmed:
            raise PermissionError("Sending emails requires explicit user confirmation.")

        with self._lock:
            data = self._load_drafts()
            drafts = data.get("drafts", [])
            for d in drafts:
                if d.get("draft_id") == draft_id:
                    d["status"] = "SENT"
                    d["sent_at"] = datetime.now().isoformat()
                    self._save_drafts(data)
                    return {"success": True, "message": f"Email to {d['to']} sent successfully.", "draft": d}

        return {"success": False, "message": f"Draft '{draft_id}' not found."}


# Global singleton
_GLOBAL_EMAIL: Optional[EmailEngine] = None


def get_email_engine() -> EmailEngine:
    """Access global EmailEngine instance."""
    global _GLOBAL_EMAIL
    if _GLOBAL_EMAIL is None:
        _GLOBAL_EMAIL = EmailEngine()
    return _GLOBAL_EMAIL

