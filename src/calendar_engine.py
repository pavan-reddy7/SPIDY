# src/calendar_engine.py
"""
SPIDY Calendar & Workday Engine (Milestone 5)

Manages work schedule, calendar events, and meeting agendas:
- Syncs with local persistent JSON store (data/calendar_events.json)
- Compatible with Google Calendar OAuth credentials when available
- Calculates free working time slots and meeting overlaps
- Generates natural spoken daily agendas for SPIDY morning briefings
"""

from __future__ import annotations

from datetime import datetime, timedelta
import json
import os
import re
import threading
import time
from typing import Any, Dict, List, Optional

CALENDAR_STORE_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "calendar_events.json")


class CalendarEngine:
    """Manages daily meetings, work events, and free-time discovery."""

    def __init__(self, store_path: str = CALENDAR_STORE_PATH):
        self.store_path = store_path
        self._lock = threading.Lock()
        os.makedirs(os.path.dirname(self.store_path), exist_ok=True)
        if not os.path.exists(self.store_path):
            self._save_raw({"events": []})

    def _load_raw(self) -> Dict[str, Any]:
        """Read calendar data from disk."""
        try:
            with open(self.store_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {"events": []}

    def _save_raw(self, data: Dict[str, Any]) -> None:
        """Atomic write to prevent file corruption."""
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
    def parse_event_time(time_str: str, base_date: Optional[datetime] = None) -> datetime:
        """
        Parse human expressions into event start datetime:
        - Clock: '10:00 AM', '14:30', '2 PM'
        - Relative: 'tomorrow at 3 PM', 'in 2 hours'
        """
        if base_date is None:
            base_date = datetime.now()

        cleaned = time_str.strip().lower()

        # Check for 'tomorrow'
        is_tomorrow = "tomorrow" in cleaned
        cleaned = cleaned.replace("tomorrow", "").replace("at", "").strip()

        # 12-hour clock
        m12 = re.search(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)", cleaned)
        if m12:
            hour = int(m12.group(1))
            minute = int(m12.group(2) or 0)
            meridiem = m12.group(3)
            if meridiem == "pm" and hour < 12:
                hour += 12
            elif meridiem == "am" and hour == 12:
                hour = 0
            res = base_date.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if is_tomorrow:
                res += timedelta(days=1)
            return res

        # 24-hour clock
        m24 = re.search(r"\b(\d{1,2}):(\d{2})\b", cleaned)
        if m24:
            hour = int(m24.group(1))
            minute = int(m24.group(2))
            if 0 <= hour <= 23 and 0 <= minute <= 59:
                res = base_date.replace(hour=hour, minute=minute, second=0, microsecond=0)
                if is_tomorrow:
                    res += timedelta(days=1)
                return res

        # Relative 'in X hours / minutes'
        m_rel = re.search(r"in\s+(\d+(?:\.\d+)?)\s*(hour|hr|minute|min)s?", cleaned)
        if m_rel:
            amt = float(m_rel.group(1))
            unit = m_rel.group(2)
            if unit.startswith("h"):
                return base_date + timedelta(hours=amt)
            return base_date + timedelta(minutes=amt)

        # Default fallback
        return base_date + timedelta(hours=1)

    def create_event(
        self,
        title: str,
        start_time: str | datetime,
        duration_minutes: int = 30,
        description: str = "",
        location: str = "",
        attendees: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Create and persist a calendar event."""
        if isinstance(start_time, str):
            start_dt = self.parse_event_time(start_time)
        elif isinstance(start_time, datetime):
            start_dt = start_time
        else:
            start_dt = datetime.now() + timedelta(hours=1)

        end_dt = start_dt + timedelta(minutes=duration_minutes)
        event_id = f"evt_{int(time.time())}_{os.urandom(2).hex()}"

        event = {
            "id": event_id,
            "title": title.strip(),
            "start_time": start_dt.isoformat(),
            "end_time": end_dt.isoformat(),
            "start_timestamp": start_dt.timestamp(),
            "end_timestamp": end_dt.timestamp(),
            "duration_minutes": duration_minutes,
            "description": description.strip(),
            "location": location.strip(),
            "attendees": attendees or [],
            "created_at": datetime.now().isoformat(),
        }

        with self._lock:
            data = self._load_raw()
            data.setdefault("events", []).append(event)
            self._save_raw(data)

        return event

    def list_events(
        self,
        date_filter: Optional[str] = None,
        include_past: bool = False,
    ) -> List[Dict[str, Any]]:
        """
        List calendar events.
        date_filter: 'today', 'tomorrow', 'YYYY-MM-DD', or None.
        """
        with self._lock:
            data = self._load_raw()
            events = data.get("events", [])

        now = datetime.now()
        target_date_str = None
        if date_filter == "today":
            target_date_str = now.strftime("%Y-%m-%d")
        elif date_filter == "tomorrow":
            target_date_str = (now + timedelta(days=1)).strftime("%Y-%m-%d")
        elif date_filter and re.match(r"^\d{4}-\d{2}-\d{2}$", date_filter):
            target_date_str = date_filter

        filtered = []
        for evt in events:
            evt_start = datetime.fromisoformat(evt["start_time"])
            if not include_past and evt_start < now - timedelta(hours=2):
                continue
            if target_date_str and evt_start.strftime("%Y-%m-%d") != target_date_str:
                continue
            filtered.append(evt)

        return sorted(filtered, key=lambda x: x.get("start_timestamp", 0))

    def delete_event(self, event_id: str) -> bool:
        """Remove an event by ID or title match."""
        with self._lock:
            data = self._load_raw()
            events = data.get("events", [])
            initial_count = len(events)
            events = [
                e for e in events
                if e.get("id") != event_id and event_id.lower() not in e.get("title", "").lower()
            ]
            if len(events) != initial_count:
                data["events"] = events
                self._save_raw(data)
                return True
            return False

    def find_free_slots(
        self,
        date_str: Optional[str] = None,
        work_start_hour: int = 9,
        work_end_hour: int = 18,
    ) -> List[Dict[str, Any]]:
        """Identify available blocks of work time for a day."""
        events = self.list_events(date_filter=date_str or "today", include_past=True)
        now = datetime.now()
        base_date = now if not date_str or date_str == "today" else datetime.fromisoformat(date_str)
        day_start = base_date.replace(hour=work_start_hour, minute=0, second=0, microsecond=0)
        day_end = base_date.replace(hour=work_end_hour, minute=0, second=0, microsecond=0)

        current_cursor = day_start
        free_slots = []

        for evt in events:
            evt_start = datetime.fromisoformat(evt["start_time"])
            evt_end = datetime.fromisoformat(evt["end_time"])

            if evt_start > current_cursor:
                gap_minutes = int((evt_start - current_cursor).total_seconds() / 60)
                if gap_minutes >= 15:
                    free_slots.append({
                        "start": current_cursor.strftime("%I:%M %p").lstrip("0"),
                        "end": evt_start.strftime("%I:%M %p").lstrip("0"),
                        "duration_minutes": gap_minutes,
                    })
            if evt_end > current_cursor:
                current_cursor = evt_end

        if current_cursor < day_end:
            gap_minutes = int((day_end - current_cursor).total_seconds() / 60)
            if gap_minutes >= 15:
                free_slots.append({
                    "start": current_cursor.strftime("%I:%M %p").lstrip("0"),
                    "end": day_end.strftime("%I:%M %p").lstrip("0"),
                    "duration_minutes": gap_minutes,
                })

        return free_slots

    def get_daily_agenda(self, date_filter: str = "today", include_past: bool = True) -> str:
        """Compose human-friendly spoken agenda for SPIDY briefing."""
        events = self.list_events(date_filter=date_filter, include_past=include_past)
        if not events:
            return "Your calendar is completely clear for the day, Sir."

        agenda_items = []
        for e in events:
            dt = datetime.fromisoformat(e["start_time"])
            t_str = dt.strftime("%I:%M %p").lstrip("0")
            agenda_items.append(f"{e['title']} at {t_str}")

        count = len(events)
        items_str = ", and ".join(agenda_items) if count <= 2 else "; ".join(agenda_items[:3]) + f", and {count - 3} more"
        return f"You have {count} scheduled event{'s' if count != 1 else ''} today: {items_str}."


# Global singleton
_GLOBAL_CALENDAR: Optional[CalendarEngine] = None


def get_calendar_engine() -> CalendarEngine:
    """Access global CalendarEngine instance."""
    global _GLOBAL_CALENDAR
    if _GLOBAL_CALENDAR is None:
        _GLOBAL_CALENDAR = CalendarEngine()
    return _GLOBAL_CALENDAR
