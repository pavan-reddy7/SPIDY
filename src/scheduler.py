# src/scheduler.py
"""
SPIDY Persistent Scheduler & Reminder Engine (Milestone 3)

Manages persistent one-shot reminders and recurring scheduled jobs:
- Survives system restarts via JSON persistence (data/schedule.json)
- Parses natural language relative times ('in 15 minutes', 'in 2 hours', 'in 30s')
- Parses standard clock times ('at 6 PM', '18:30', 'tomorrow at 9 am')
- Supports recurring intervals: 'hourly', 'daily', 'weekly'
- Thread-safe atomic file writing
"""

from datetime import datetime, timedelta
import json
import os
import re
import threading
import time
from typing import Any, Dict, List, Optional

SCHEDULE_STORE_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "schedule.json")


class Scheduler:
    """Persistent scheduler storing jobs in data/schedule.json."""

    def __init__(self, store_path: str = SCHEDULE_STORE_PATH):
        self.store_path = store_path
        self._lock = threading.Lock()
        os.makedirs(os.path.dirname(self.store_path), exist_ok=True)
        if not os.path.exists(self.store_path):
            self._save_raw({"reminders": []})

    def _load_raw(self) -> Dict[str, Any]:
        """Read data from disk with fallback to empty state."""
        try:
            with open(self.store_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {"reminders": []}

    def _save_raw(self, data: Dict[str, Any]) -> None:
        """Atomic write to disk to prevent data corruption."""
        temp_path = f"{self.store_path}.tmp"
        with open(temp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, default=str)
        if os.path.exists(self.store_path):
            try:
                os.remove(self.store_path)
            except Exception:
                pass
        os.replace(temp_path, self.store_path)

    @staticmethod
    def parse_due_time(time_expr: str, now: Optional[datetime] = None) -> datetime:
        """
        Parse human expressions into future datetime.
        Supports:
        - Relative: 'in 5 minutes', 'in 10 min', 'in 2 hours', 'in 30 seconds'
        - Clock: '6 PM', '6:00 pm', '18:00', 'at 7:30 am', '9:15'
        - Day/Relative: 'tomorrow at 9 am', 'tomorrow 10:00'
        """
        if now is None:
            now = datetime.now()

        cleaned = time_expr.strip().lower()

        # 1. Relative seconds / minutes / hours / days
        rel_match = re.search(r"in\s+(\d+(?:\.\d+)?)\s*(second|sec|minute|min|hour|hr|day)s?", cleaned)
        if rel_match:
            amount = float(rel_match.group(1))
            unit = rel_match.group(2)
            if unit.startswith("sec"):
                return now + timedelta(seconds=amount)
            elif unit.startswith("min"):
                return now + timedelta(minutes=amount)
            elif unit.startswith("h"):
                return now + timedelta(hours=amount)
            elif unit.startswith("day"):
                return now + timedelta(days=amount)

        # 2. 'tomorrow' prefix handling
        is_tomorrow = "tomorrow" in cleaned
        cleaned = cleaned.replace("tomorrow", "").replace("at", "").strip()

        # 3. 12-hour clock (e.g., '6:30 pm', '6 pm', '9 am')
        clock_12_match = re.search(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)", cleaned)
        if clock_12_match:
            hours = int(clock_12_match.group(1))
            minutes = int(clock_12_match.group(2) or 0)
            meridiem = clock_12_match.group(3)

            if meridiem == "pm" and hours < 12:
                hours += 12
            elif meridiem == "am" and hours == 12:
                hours = 0

            target = now.replace(hour=hours, minute=minutes, second=0, microsecond=0)
            if is_tomorrow or target <= now:
                target += timedelta(days=1)
            return target

        # 4. 24-hour clock (e.g., '18:30', '09:00')
        clock_24_match = re.search(r"\b(\d{1,2}):(\d{2})\b", cleaned)
        if clock_24_match:
            hours = int(clock_24_match.group(1))
            minutes = int(clock_24_match.group(2))
            if 0 <= hours <= 23 and 0 <= minutes <= 59:
                target = now.replace(hour=hours, minute=minutes, second=0, microsecond=0)
                if is_tomorrow or target <= now:
                    target += timedelta(days=1)
                return target

        # Default fallback: 1 hour from now
        return now + timedelta(hours=1)

    def add_reminder(
        self,
        text: str,
        due: str | datetime,
        recurring: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Add a new persistent reminder.
        recurring: 'hourly', 'daily', 'weekly', or None.
        """
        if isinstance(due, str):
            due_dt = self.parse_due_time(due)
        elif isinstance(due, datetime):
            due_dt = due
        else:
            due_dt = datetime.now() + timedelta(hours=1)

        rem_id = f"rem_{int(time.time())}_{os.urandom(2).hex()}"
        item = {
            "id": rem_id,
            "text": text.strip(),
            "due_time": due_dt.isoformat(),
            "due_timestamp": due_dt.timestamp(),
            "created_at": datetime.now().isoformat(),
            "recurring": recurring.lower() if recurring else None,
            "completed": False,
            "fired_count": 0,
        }

        with self._lock:
            data = self._load_raw()
            data.setdefault("reminders", []).append(item)
            self._save_raw(data)

        return item

    def list_reminders(self, include_completed: bool = False) -> List[Dict[str, Any]]:
        """Return list of active (or all) reminders."""
        with self._lock:
            data = self._load_raw()
            items = data.get("reminders", [])
            if not include_completed:
                items = [item for item in items if not item.get("completed", False)]
            return sorted(items, key=lambda x: x.get("due_timestamp", 0))

    def cancel_reminder(self, reminder_id: str) -> bool:
        """Cancel or remove a reminder by id or partial text."""
        with self._lock:
            data = self._load_raw()
            items = data.get("reminders", [])
            initial_len = len(items)
            # Remove matching id or text
            items = [
                i for i in items
                if i.get("id") != reminder_id and reminder_id.lower() not in i.get("text", "").lower()
            ]
            if len(items) != initial_len:
                data["reminders"] = items
                self._save_raw(data)
                return True
            return False

    def check_due_reminders(self, auto_advance: bool = True) -> List[Dict[str, Any]]:
        """
        Inspect schedule and return all items that have reached their due time.
        If recurring, advances the next due timestamp; otherwise marks completed.
        """
        now_ts = time.time()
        due_items = []

        with self._lock:
            data = self._load_raw()
            reminders = data.get("reminders", [])
            modified = False

            for item in reminders:
                if item.get("completed", False):
                    continue

                if item.get("due_timestamp", 0) <= now_ts:
                    due_items.append(dict(item))
                    item["fired_count"] = item.get("fired_count", 0) + 1

                    recurring = item.get("recurring")
                    if recurring and auto_advance:
                        curr_dt = datetime.fromtimestamp(item["due_timestamp"])
                        if recurring == "hourly":
                            next_dt = curr_dt + timedelta(hours=1)
                        elif recurring == "daily":
                            next_dt = curr_dt + timedelta(days=1)
                        elif recurring == "weekly":
                            next_dt = curr_dt + timedelta(weeks=1)
                        else:
                            next_dt = curr_dt + timedelta(days=1)

                        item["due_time"] = next_dt.isoformat()
                        item["due_timestamp"] = next_dt.timestamp()
                    else:
                        item["completed"] = True

                    modified = True

            if modified:
                self._save_raw(data)

        return due_items


# Global singleton
_GLOBAL_SCHEDULER = Scheduler()


def get_scheduler() -> Scheduler:
    """Access the global Scheduler instance."""
    return _GLOBAL_SCHEDULER

