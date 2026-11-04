# src/tools/quick_notes.py
"""
Tool: Quick Notes & Scratchpad (Phase V3.8 - Jarvis Suite)

Instant local note taking, reading, and management for SPIDY.
Persists notes to data/quick_notes.json.
"""

from datetime import datetime
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE

NOTES_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "quick_notes.json")


def _load_notes() -> list[dict]:
    """Load notes list from JSON."""
    if not os.path.exists(NOTES_FILE):
        return []
    try:
        with open(NOTES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def _save_notes(notes: list[dict]) -> bool:
    """Save notes list to JSON safely."""
    try:
        os.makedirs(os.path.dirname(NOTES_FILE), exist_ok=True)
        with open(NOTES_FILE, "w", encoding="utf-8") as f:
            json.dump(notes, f, indent=2, ensure_ascii=False)
        return True
    except Exception:
        return False


class QuickNotesTool(Tool):
    """Create, view, and manage quick local notes and scratchpad entries."""

    @property
    def name(self) -> str:
        return "quick_notes"

    @property
    def description(self) -> str:
        return (
            "Take and manage quick notes and scratchpad thoughts. "
            "Actions: 'add', 'list', 'delete', 'clear'. "
            "Examples: 'take note: buy groceries tomorrow', 'show my notes', 'read notes', 'delete note 1', 'clear notes'."
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "take note",
            "take a note",
            "make a note",
            "add note",
            "write note",
            "quick note",
            "show notes",
            "show my notes",
            "read notes",
            "list notes",
            "delete note",
            "remove note",
            "clear notes",
        ]

    def execute(self, **params) -> ToolResult:
        action = (params.get("action") or "").lower().strip()
        text = (params.get("text") or params.get("target") or params.get("content") or "").strip()
        raw_cmd = (params.get("command") or params.get("_keyword") or "").lower()

        # Deduce action if not provided
        if not action:
            if any(k in raw_cmd for k in ("show", "read", "list", "view", "what are my notes")):
                action = "list"
            elif any(k in raw_cmd for k in ("clear", "delete all")):
                action = "clear"
            elif any(k in raw_cmd for k in ("delete", "remove")):
                action = "delete"
            else:
                action = "add"

        notes = _load_notes()

        # Action: ADD NOTE
        if action in ("add", "take", "create", "write"):
            # Extract note body if missing
            if not text:
                for prefix in ["take a note:", "take note:", "take a note", "take note", "make a note:", "add note:", "quick note:"]:
                    if prefix in raw_cmd:
                        text = raw_cmd.split(prefix, 1)[1].strip()
                        break
            if not text:
                return ToolResult(success=False, message="Please provide the content for the note.")

            note_entry = {
                "id": len(notes) + 1,
                "text": text,
                "timestamp": datetime.now().strftime("%Y-%m-%d %I:%M %p"),
            }
            notes.append(note_entry)
            _save_notes(notes)
            return ToolResult(
                success=True,
                message=f"Note #{note_entry['id']} saved: \"{text}\"",
                data=note_entry
            )

        # Action: LIST / READ NOTES
        elif action in ("list", "show", "read", "view"):
            if not notes:
                return ToolResult(success=True, message="You have no saved notes, Sir.", data={"notes": []})

            lines = [f"{i+1}. [{n.get('timestamp', '')}] {n.get('text', '')}" for i, n in enumerate(notes)]
            msg = f"You have {len(notes)} note{'s' if len(notes) != 1 else ''}:\n" + "\n".join(lines)
            return ToolResult(success=True, message=msg, data={"notes": notes})

        # Action: DELETE NOTE
        elif action in ("delete", "remove"):
            if not notes:
                return ToolResult(success=False, message="No notes to delete.")

            # Find target ID or index
            target_idx = None
            if text.isdigit():
                target_idx = int(text) - 1
            else:
                # Try finding in raw command
                words = raw_cmd.split()
                for w in words:
                    if w.isdigit():
                        target_idx = int(w) - 1
                        break

            if target_idx is None or target_idx < 0 or target_idx >= len(notes):
                return ToolResult(success=False, message=f"Please specify a valid note number (1 to {len(notes)}).")

            deleted = notes.pop(target_idx)
            # Re-index
            for i, n in enumerate(notes):
                n["id"] = i + 1
            _save_notes(notes)
            return ToolResult(
                success=True,
                message=f"Deleted note #{target_idx + 1}: \"{deleted.get('text', '')}\"",
                data={"deleted": deleted}
            )

        # Action: CLEAR ALL NOTES
        elif action in ("clear", "clear_all"):
            count = len(notes)
            _save_notes([])
            return ToolResult(success=True, message=f"Cleared all {count} notes.", data={"cleared_count": count})

        else:
            return ToolResult(
                success=False,
                message="Unknown action. Supported actions: 'add', 'list', 'delete', 'clear'."
            )

