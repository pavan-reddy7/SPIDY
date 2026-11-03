# tests/test_v2_wake.py
"""
Unit tests for SPIDY Phase V2.4: Offline Wake Word Engine & Push-to-Talk Hotkey.
Tests:
1. Wake word pattern matching, prefix detection, and compound extraction.
2. Case-insensitivity and punctuation trimming on wake phrases.
3. Custom wake word configuration via environment variables.
4. Win32 Global Hotkey listener registration, state, and cleanup.
5. Voice loop wake word integration and helper signatures.
"""

import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from wake_detector import WakeWordDetector, GlobalHotkeyListener, DEFAULT_WAKE_WORDS
from voice_loop import _sanitize_for_tts, _make_spoken_summary


class TestWakeWordDetector(unittest.TestCase):
    def setUp(self):
        self.detector = WakeWordDetector()

    def test_default_wake_words_present(self):
        """Standard wake words should include jarvis, friday, edith, and spidy."""
        for expected in ["jarvis", "friday", "edith", "spidy"]:
            self.assertIn(expected, self.detector.wake_words)

    def test_single_wake_word_extraction(self):
        """Single spoken wake word should be recognized with empty remainder."""
        for phrase in ["Jarvis", "jarvis", "JARVIS", "Hey Jarvis", "Friday", "Edith", "Spidy"]:
            has_wake, word, remainder = self.detector.extract_wake_word(phrase)
            self.assertTrue(has_wake, f"Failed on phrase: {phrase}")
            self.assertIsNotNone(word)
            self.assertEqual(remainder, "")

    def test_compound_command_extraction(self):
        """Single-breath compound command should extract wake word and remaining instruction."""
        has_wake, word, remainder = self.detector.extract_wake_word("Jarvis, what is on my screen?")
        self.assertTrue(has_wake)
        self.assertEqual(word, "jarvis")
        self.assertEqual(remainder, "what is on my screen?")

        has_wake, word, remainder = self.detector.extract_wake_word("Hey Jarvis open VS Code please")
        self.assertTrue(has_wake)
        self.assertEqual(word, "hey jarvis")
        self.assertEqual(remainder, "open VS Code please")

        has_wake, word, remainder = self.detector.extract_wake_word("Friday: check system specs")
        self.assertTrue(has_wake)
        self.assertEqual(word, "friday")
        self.assertEqual(remainder, "check system specs")

    def test_non_wake_phrases_ignored(self):
        """Sentences without wake words should return False to prevent background noise triggers."""
        for phrase in ["What is the weather?", "Open notepad", "Turn on lights", "Is it raining?"]:
            has_wake, word, remainder = self.detector.extract_wake_word(phrase)
            self.assertFalse(has_wake)
            self.assertIsNone(word)
            self.assertEqual(remainder, phrase)

    def test_custom_wake_words_env(self):
        """Custom wake words in SPIDY_WAKE_WORDS env var should be honored."""
        with mock.patch.dict(os.environ, {"SPIDY_WAKE_WORDS": "computer, hal, alexa"}):
            detector = WakeWordDetector()
            self.assertIn("computer", detector.wake_words)
            self.assertIn("hal", detector.wake_words)
            has_wake, word, remainder = detector.extract_wake_word("Computer, status report")
            self.assertTrue(has_wake)
            self.assertEqual(word, "computer")
            self.assertEqual(remainder, "status report")


class TestGlobalHotkeyListener(unittest.TestCase):
    def test_listener_lifecycle(self):
        """Hotkey listener should register and stop without raising exceptions."""
        fired = []
        listener = GlobalHotkeyListener(callback=lambda: fired.append(True), hotkey_id=9999)
        self.assertFalse(listener.is_active)

        started = listener.start()
        # On Windows desktop, registration succeeds
        if started:
            self.assertTrue(listener.is_active)
        listener.stop()
        self.assertFalse(listener.is_active)


class TestVoiceLoopIntegration(unittest.TestCase):
    def test_helpers_preserved(self):
        """Voice loop helpers must remain valid and operational."""
        cleaned = _sanitize_for_tts("Testing `file.txt` **bold**")
        self.assertNotIn("`", cleaned)
        self.assertNotIn("**", cleaned)

        summary = _make_spoken_summary("Summary line.\nDetails line.")
        self.assertEqual(summary, "Summary line.")


if __name__ == "__main__":
    unittest.main()

