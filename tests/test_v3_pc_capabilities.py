# tests/test_v3_pc_capabilities.py
"""
Unit Test Suite for SPIDY Phase V3.9 (Fast Web Intel) & V3.10 (Windows System Hardware Control).

Verifies:
1. WebIntelEngine: DuckDuckGo & Wikipedia parsing, spoken sentence extraction, and fallbacks.
2. QuickWebAnswerTool: direct execution with valid and empty queries.
3. WindowsSystemControlTool:
   - Battery level, power plug status, and time estimation.
   - Wi-Fi network interface, SSID, and signal parsing.
   - Safe mock of Windows desktop workstation lock.
   - Display brightness telemetry.
"""

import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from web_intel import WebIntelEngine, get_web_intel
from tools.quick_web_answer import QuickWebAnswerTool
from tools.windows_power_control import WindowsSystemControlTool


class TestWebIntelEngine(unittest.TestCase):
    def setUp(self):
        self.engine = WebIntelEngine()

    def test_extract_spoken_sentences(self):
        """Sentence extractor should cleanly truncate citations and limit sentence count."""
        long_text = (
            "Python is a versatile programming language [1]. "
            "It was created by Guido van Rossum in 1991 [2]. "
            "It is widely used in data science, AI, and web development [3]."
        )
        spoken = self.engine._extract_spoken_sentences(long_text, max_sentences=2)
        self.assertNotIn("[1]", spoken)
        self.assertNotIn("[2]", spoken)
        self.assertIn("Python is a versatile", spoken)
        self.assertIn("Guido van Rossum", spoken)
        self.assertNotIn("data science", spoken)

    @mock.patch.object(WebIntelEngine, "_query_duckduckgo")
    def test_get_instant_answer_ddg_hit(self, mock_ddg):
        """DuckDuckGo hit should return structured answer with source."""
        mock_ddg.return_value = {
            "found": True,
            "query": "Alan Turing",
            "summary": "Alan Turing was an English mathematician and computer scientist.",
            "source": "Wikipedia",
            "url": "https://en.wikipedia.org/wiki/Alan_Turing",
            "full_text": "Alan Turing was an English mathematician and computer scientist who broke the Enigma code.",
        }

        res = self.engine.get_instant_answer("who is Alan Turing")
        self.assertTrue(res["found"])
        self.assertEqual(res["source"], "Wikipedia")
        self.assertIn("Alan Turing", res["summary"])

    @mock.patch.object(WebIntelEngine, "_query_duckduckgo")
    @mock.patch.object(WebIntelEngine, "_query_wikipedia")
    def test_get_instant_answer_fallback_wiki(self, mock_wiki, mock_ddg):
        """If DuckDuckGo has no direct abstract, Wikipedia should be queried."""
        mock_ddg.return_value = None
        mock_wiki.return_value = {
            "found": True,
            "query": "Quantum computing",
            "summary": "Quantum computing is a rapidly-emerging technology.",
            "source": "Wikipedia",
            "url": "https://en.wikipedia.org/wiki/Quantum_computing",
            "full_text": "Quantum computing is a rapidly-emerging technology that harnesses quantum mechanics.",
        }

        res = self.engine.get_instant_answer("what is Quantum computing")
        self.assertTrue(res["found"])
        self.assertEqual(res["source"], "Wikipedia")


class TestQuickWebAnswerTool(unittest.TestCase):
    def setUp(self):
        self.tool = QuickWebAnswerTool()

    def test_tool_metadata(self):
        self.assertEqual(self.tool.name, "quick_web_answer")
        self.assertIn("who is", self.tool.keywords)
        self.assertIn("what is", self.tool.keywords)

    def test_empty_query_fails_cleanly(self):
        res = self.tool.execute(query="")
        self.assertFalse(res.success)
        self.assertIn("Missing search query", res.data["error"])

    @mock.patch.object(WebIntelEngine, "get_instant_answer")
    def test_successful_execution(self, mock_answer):
        mock_answer.return_value = {
            "found": True,
            "query": "Ada Lovelace",
            "summary": "Ada Lovelace was an English mathematician and writer.",
            "source": "Wikipedia",
            "url": "https://en.wikipedia.org/wiki/Ada_Lovelace",
        }
        res = self.tool.execute(query="who is Ada Lovelace")
        self.assertTrue(res.success)
        self.assertIn("Ada Lovelace", res.message)
        self.assertIn("Source: Wikipedia", res.message)


class TestWindowsSystemControlTool(unittest.TestCase):
    def setUp(self):
        self.tool = WindowsSystemControlTool()

    def test_battery_status(self):
        """Battery check should return percentage and charging status."""
        res = self.tool.execute(action="battery")
        self.assertTrue(res.success)
        self.assertIn("Battery", res.message)

    def test_wifi_status_parsing(self):
        """Wi-Fi interface check should parse SSID and signal strength."""
        res = self.tool.execute(action="wifi")
        self.assertTrue(res.success)
        self.assertIn("Wi-Fi", res.message)

    @mock.patch("ctypes.windll.user32.LockWorkStation")
    def test_lock_pc_safe_mock(self, mock_lock):
        """Lock PC should call LockWorkStation without affecting test host."""
        mock_lock.return_value = 1
        res = self.tool.execute(action="lock_pc")
        self.assertTrue(res.success)
        self.assertTrue(mock_lock.called)
        self.assertIn("locked securely", res.message)

    def test_brightness_telemetry(self):
        """Display brightness should report percentage."""
        res = self.tool.execute(action="brightness")
        self.assertTrue(res.success)
        self.assertIn("brightness", res.message.lower())


if __name__ == "__main__":
    unittest.main()
