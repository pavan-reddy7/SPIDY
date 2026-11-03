# tests/test_v3_scheduler.py
"""
Test Suite for SPIDY Milestone 3: Scheduler & Proactive Watcher
"""

from datetime import datetime, timedelta
import os
import sys
import tempfile
import time
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from scheduler import Scheduler
from proactive_watcher import ProactiveWatcher
from tools.schedule_reminder import ScheduleReminderTool
from tools.list_reminders import ListRemindersTool
from tools.cancel_reminder import CancelReminderTool


class TestSchedulerCore(unittest.TestCase):

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.store_file = os.path.join(self.tmp_dir, "test_schedule.json")
        self.sched = Scheduler(store_path=self.store_file)

    def tearDown(self):
        try:
            if os.path.exists(self.store_file):
                os.remove(self.store_file)
            os.rmdir(self.tmp_dir)
        except Exception:
            pass

    def test_parse_due_time_relative(self):
        base_now = datetime(2026, 10, 29, 12, 0, 0)
        # in 15 minutes
        dt = Scheduler.parse_due_time("in 15 minutes", now=base_now)
        self.assertEqual(dt, base_now + timedelta(minutes=15))

        # in 2 hours
        dt2 = Scheduler.parse_due_time("in 2 hours", now=base_now)
        self.assertEqual(dt2, base_now + timedelta(hours=2))

        # in 30 seconds
        dt3 = Scheduler.parse_due_time("in 30 seconds", now=base_now)
        self.assertEqual(dt3, base_now + timedelta(seconds=30))

    def test_parse_due_time_clock(self):
        base_now = datetime(2026, 10, 29, 12, 0, 0)
        # 6 PM
        dt = Scheduler.parse_due_time("6 PM", now=base_now)
        self.assertEqual(dt.hour, 18)
        self.assertEqual(dt.minute, 0)
        self.assertEqual(dt.day, 29)

        # 9:30 AM (earlier than 12:00 -> rolls to tomorrow)
        dt_am = Scheduler.parse_due_time("9:30 am", now=base_now)
        self.assertEqual(dt_am.hour, 9)
        self.assertEqual(dt_am.minute, 30)
        self.assertEqual(dt_am.day, 30)

        # 24-hour clock '17:45'
        dt_24 = Scheduler.parse_due_time("17:45", now=base_now)
        self.assertEqual(dt_24.hour, 17)
        self.assertEqual(dt_24.minute, 45)

    def test_add_and_list_reminders(self):
        item = self.sched.add_reminder("Call client", "in 10 minutes")
        self.assertEqual(item["text"], "Call client")
        self.assertFalse(item["completed"])

        active = self.sched.list_reminders()
        self.assertEqual(len(active), 1)
        self.assertEqual(active[0]["id"], item["id"])

    def test_cancel_reminder(self):
        item = self.sched.add_reminder("Review contract", "in 1 hour")
        self.assertEqual(len(self.sched.list_reminders()), 1)

        # Cancel by ID
        success = self.sched.cancel_reminder(item["id"])
        self.assertTrue(success)
        self.assertEqual(len(self.sched.list_reminders()), 0)

        # Add another and cancel by keyword
        self.sched.add_reminder("Buy groceries", "in 2 hours")
        self.assertTrue(self.sched.cancel_reminder("groceries"))
        self.assertEqual(len(self.sched.list_reminders()), 0)

    def test_check_due_reminders_oneshot(self):
        # Create reminder due in the past
        past_dt = datetime.now() - timedelta(minutes=5)
        item = self.sched.add_reminder("Immediate alarm", past_dt)

        due = self.sched.check_due_reminders()
        self.assertEqual(len(due), 1)
        self.assertEqual(due[0]["id"], item["id"])

        # Should be marked completed
        active = self.sched.list_reminders(include_completed=False)
        self.assertEqual(len(active), 0)
        completed = self.sched.list_reminders(include_completed=True)
        self.assertTrue(completed[0]["completed"])

    def test_check_due_reminders_recurring(self):
        past_dt = datetime.now() - timedelta(minutes=2)
        item = self.sched.add_reminder("Hourly water reminder", past_dt, recurring="hourly")

        due = self.sched.check_due_reminders()
        self.assertEqual(len(due), 1)

        # Should remain active and advance timestamp
        active = self.sched.list_reminders()
        self.assertEqual(len(active), 1)
        self.assertFalse(active[0]["completed"])
        self.assertEqual(active[0]["fired_count"], 1)
        self.assertGreater(active[0]["due_timestamp"], time.time())


class TestProactiveWatcher(unittest.TestCase):

    def setUp(self):
        self.mock_sched = MagicMock()
        self.watcher = ProactiveWatcher(scheduler=self.mock_sched, enable_voice=False)

    def test_quiet_hours(self):
        # 11 PM -> Quiet
        late = datetime(2026, 10, 29, 23, 0, 0)
        self.assertTrue(self.watcher.is_quiet_hours(late))

        # 3 AM -> Quiet
        early = datetime(2026, 10, 29, 3, 0, 0)
        self.assertTrue(self.watcher.is_quiet_hours(early))

        # 2 PM -> Active
        midday = datetime(2026, 10, 29, 14, 0, 0)
        self.assertFalse(self.watcher.is_quiet_hours(midday))

    def test_interrupt_budget(self):
        # Midday, no focus mode
        with patch.object(self.watcher, "is_quiet_hours", return_value=False):
            self.assertTrue(self.watcher.can_interrupt())
            # Record an alert
            self.watcher._last_alert_time = time.time()
            # Immediately another non-critical alert is rejected by budget
            self.assertFalse(self.watcher.can_interrupt(is_critical=False))
            # Critical alerts bypass budget
            self.assertTrue(self.watcher.can_interrupt(is_critical=True))

    @patch("psutil.sensors_battery")
    def test_battery_alerts(self, mock_battery):
        alert_mock = MagicMock()
        self.watcher.on_alert = alert_mock

        # Discharging and at 12%
        mock_b = MagicMock()
        mock_b.percent = 12
        mock_b.power_plugged = False
        mock_battery.return_value = mock_b

        with patch.object(self.watcher, "can_interrupt", return_value=True):
            self.watcher.check_battery()
            alert_mock.assert_called_once()
            self.assertIn("12%", alert_mock.call_args[0][0])


class TestSchedulerTools(unittest.TestCase):

    def test_schedule_reminder_tool(self):
        tool = ScheduleReminderTool()
        self.assertEqual(tool.name, "schedule_reminder")
        res = tool.execute(target="in 45 minutes to submit pull request")
        self.assertTrue(res.success)
        self.assertIn("submit pull request", res.message)

    def test_list_reminders_tool(self):
        tool = ListRemindersTool()
        self.assertEqual(tool.name, "list_reminders")
        res = tool.execute()
        self.assertTrue(res.success)

    def test_cancel_reminder_tool(self):
        s_tool = ScheduleReminderTool()
        s_tool.execute(target="in 45 minutes to submit pull request")
        tool = CancelReminderTool()
        self.assertEqual(tool.name, "cancel_reminder")
        res = tool.execute(target="submit pull request")
        self.assertTrue(res.success)


if __name__ == "__main__":
    unittest.main()
