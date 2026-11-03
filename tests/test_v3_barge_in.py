# tests/test_v3_barge_in.py
"""
Tests for SPIDY Milestone 2: Natural Interruptible Voice (Barge-In).
"""

import os
import sys
import threading
import time
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from voice_engine import VoiceEngine, get_voice_engine
from voice_loop import speak_with_barge_in


class TestVoiceBargeIn(unittest.TestCase):

    def setUp(self):
        self.engine = VoiceEngine()

    def test_voice_engine_stop_and_interrupt(self):
        """Verify stop_speaking and interrupt methods set stop_event properly."""
        self.assertFalse(self.engine._stop_event.is_set())
        self.engine._is_speaking = True

        self.engine.stop_speaking()
        self.assertTrue(self.engine._stop_event.is_set())
        self.assertFalse(self.engine.is_speaking)

        self.engine._stop_event.clear()
        self.engine._is_speaking = True
        self.engine.interrupt()
        self.assertTrue(self.engine._stop_event.is_set())
        self.assertFalse(self.engine.is_speaking)

    @patch("voice_engine.sd.stop")
    @patch("voice_engine.sd.play")
    def test_speak_neural_interrupted(self, mock_play, mock_sd_stop):
        """Verify that when stop_speaking is invoked during playback, sd.stop is called."""
        # Mocking miniaudio, file read, and size check
        with patch("os.path.exists", return_value=True), \
             patch("os.path.getsize", return_value=500), \
             patch("builtins.open", unittest.mock.mock_open(read_data=b"fake_mp3_data")), \
             patch("miniaudio.decode") as mock_decode:
            mock_decoded = MagicMock()
            mock_decoded.samples = [0] * 32000  # 2 seconds
            mock_decoded.nchannels = 1
            mock_decoded.sample_rate = 16000
            mock_decode.return_value = mock_decoded

            def _stop_soon():
                time.sleep(0.02)
                self.engine.stop_speaking()

            threading.Thread(target=_stop_soon, daemon=True).start()

            res = self.engine._speak_neural("Test interrupt", async_play=False)
            self.assertTrue(res)
            mock_sd_stop.assert_called()

    def test_speak_with_barge_in_empty_text(self):
        """Empty or whitespace text should return False immediately without speaking."""
        res = speak_with_barge_in("")
        self.assertFalse(res)

    def test_speak_with_barge_in_hotkey_trigger(self):
        """Verify that hotkey_event instantly triggers barge-in."""
        engine = get_voice_engine()

        def _fake_speak(text, async_play=False, print_output=True):
            engine._is_speaking = True

        with patch.object(engine, "speak", side_effect=_fake_speak):
            hotkey_event = threading.Event()

            def _trigger():
                time.sleep(0.06)
                hotkey_event.set()

            threading.Thread(target=_trigger, daemon=True).start()

            res = speak_with_barge_in("This is a long sentence being spoken aloud.", hotkey_event=hotkey_event)
            self.assertTrue(res)
            self.assertFalse(engine.is_speaking)

    def test_speak_with_barge_in_natural_completion(self):
        """When not interrupted, speak_with_barge_in finishes and returns False."""
        engine = get_voice_engine()

        def _fake_speak(text, async_play=False, print_output=True):
            engine._is_speaking = False

        with patch.object(engine, "speak", side_effect=_fake_speak):
            res = speak_with_barge_in("Short test.")
            self.assertFalse(res)


if __name__ == "__main__":
    unittest.main()
