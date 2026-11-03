# tests/test_v3_workday.py
"""
Test Suite for SPIDY Milestone 5: Google Calendar & Workday Integrations.
"""

from datetime import datetime, timedelta
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from calendar_engine import CalendarEngine
from email_engine import EmailEngine
from routines import ProductivityRoutines
from tools.calendar_agenda import CalendarAgendaTool
from tools.calendar_create import CalendarCreateTool
from tools.email_inbox import EmailInboxTool
from tools.email_draft import EmailDraftTool


class TestCalendarEngine(unittest.TestCase):

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.cal_file = os.path.join(self.tmp_dir, "test_cal.json")
        self.engine = CalendarEngine(store_path=self.cal_file)

    def tearDown(self):
        try:
            if os.path.exists(self.cal_file):
                os.remove(self.cal_file)
            os.rmdir(self.tmp_dir)
        except Exception:
            pass

    def test_parse_event_time_clock(self):
        base = datetime(2026, 10, 30, 9, 0, 0)
        dt = CalendarEngine.parse_event_time("2:30 PM", base_date=base)
        self.assertEqual(dt.hour, 14)
        self.assertEqual(dt.minute, 30)

        dt_24 = CalendarEngine.parse_event_time("16:00", base_date=base)
        self.assertEqual(dt_24.hour, 16)
        self.assertEqual(dt_24.minute, 0)

    def test_create_and_list_event(self):
        base = datetime.now()
        evt = self.engine.create_event(
            title="Team Architecture Review",
            start_time=base + timedelta(hours=1),
            duration_minutes=45,
            description="Discuss multimodal vision integration"
        )
        self.assertEqual(evt["title"], "Team Architecture Review")
        self.assertEqual(evt["duration_minutes"], 45)

        events = self.engine.list_events()
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["id"], evt["id"])

    def test_delete_event(self):
        evt = self.engine.create_event("1-on-1 Sync", "in 1 hour")
        self.assertEqual(len(self.engine.list_events()), 1)

        deleted = self.engine.delete_event(evt["id"])
        self.assertTrue(deleted)
        self.assertEqual(len(self.engine.list_events()), 0)

    def test_find_free_slots(self):
        # Schedule meeting from 10:00 to 11:00 AM
        now = datetime.now().replace(hour=10, minute=0, second=0, microsecond=0)
        self.engine.create_event("Standup", now, duration_minutes=60)

        slots = self.engine.find_free_slots(date_str="today", work_start_hour=9, work_end_hour=17)
        self.assertTrue(len(slots) >= 1)
        # 9:00 AM to 10:00 AM should be free
        first = slots[0]
        self.assertEqual(first["duration_minutes"], 60)

    def test_get_daily_agenda_clear(self):
        agenda = self.engine.get_daily_agenda()
        self.assertIn("clear", agenda.lower())

    def test_get_daily_agenda_with_events(self):
        now = datetime.now().replace(hour=15, minute=0, second=0, microsecond=0)
        self.engine.create_event("Product Launch Demo", now, duration_minutes=30)
        agenda = self.engine.get_daily_agenda()
        self.assertIn("1 scheduled event", agenda)
        self.assertIn("Product Launch Demo", agenda)


class TestEmailEngine(unittest.TestCase):

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.store_file = os.path.join(self.tmp_dir, "test_emails.json")
        self.drafts_file = os.path.join(self.tmp_dir, "test_drafts.json")
        self.engine = EmailEngine(store_path=self.store_file, drafts_path=self.drafts_file)

    def tearDown(self):
        try:
            if os.path.exists(self.store_file):
                os.remove(self.store_file)
            if os.path.exists(self.drafts_file):
                os.remove(self.drafts_file)
            os.rmdir(self.tmp_dir)
        except Exception:
            pass

    def test_list_unread_and_summarize(self):
        unread = self.engine.list_unread()
        self.assertGreater(len(unread), 0)

        summary = self.engine.summarize_inbox()
        self.assertIn("unread", summary.lower())
        self.assertIn("Sarah", summary)

    def test_get_and_mark_read(self):
        unread_before = len(self.engine.list_unread())
        first = self.engine.list_unread()[0]
        marked = self.engine.mark_read(first["id"])
        self.assertTrue(marked)

        unread_after = len(self.engine.list_unread())
        self.assertEqual(unread_after, unread_before - 1)

    def test_draft_reply(self):
        draft = self.engine.draft_reply("msg_101", "I will be 15 minutes late to the sync")
        self.assertEqual(draft["status"], "DRAFT_PENDING_APPROVAL")
        self.assertIn("Re:", draft["subject"])
        self.assertIn("15 minutes late", draft["body"])

    def test_send_email_security_boundary(self):
        """Sending an email without user confirmation must fail immediately."""
        draft = self.engine.draft_reply("msg_101", "Approved")
        with self.assertRaises(PermissionError):
            self.engine.send_email(draft["draft_id"], user_confirmed=False)

        # When confirmed, sending succeeds
        res = self.engine.send_email(draft["draft_id"], user_confirmed=True)
        self.assertTrue(res["success"])
        self.assertEqual(res["draft"]["status"], "SENT")


class TestWorkdayTools(unittest.TestCase):

    def test_calendar_agenda_tool(self):
        tool = CalendarAgendaTool()
        self.assertEqual(tool.name, "calendar_agenda")
        res = tool.execute(target="my schedule")
        self.assertTrue(res.success)

    def test_calendar_create_tool(self):
        tool = CalendarCreateTool()
        self.assertEqual(tool.name, "calendar_create")
        res = tool.execute(target="Client Presentation at 4 PM")
        self.assertTrue(res.success)
        self.assertIn("Client Presentation", res.message)

    def test_email_inbox_tool(self):
        tool = EmailInboxTool()
        self.assertEqual(tool.name, "email_inbox")
        res = tool.execute(target="check my email")
        self.assertTrue(res.success)
        self.assertIn("unread", res.message.lower())

    def test_email_draft_tool(self):
        tool = EmailDraftTool()
        self.assertEqual(tool.name, "email_draft")
        res = tool.execute(target="saying I will send the slides shortly")
        self.assertTrue(res.success)
        self.assertIn("Draft created", res.message)


class TestRoutinesWorkdayIntegration(unittest.TestCase):

    def test_morning_briefing_includes_workday(self):
        routines = ProductivityRoutines()
        res = routines.morning_briefing()
        self.assertTrue(res.success)
        # Should include calendar and email telemetry
        self.assertIn("events_count", res.details)
        self.assertIn("unread_emails", res.details)
        self.assertIn("nominal", res.spoken_summary.lower())


if __name__ == "__main__":
    unittest.main()

