# tests/test_v3_tray.py
"""
Tests for SPIDY System Tray & Auto-Start Persistence (Milestone 1).
"""

import os
import sys
import unittest
import winreg
from unittest.mock import MagicMock, patch
from PIL import Image

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.tray_app import (
    create_arc_reactor_icon,
    is_auto_start_enabled,
    set_auto_start,
    SpidySystemTray,
)


class TestSystemTray(unittest.TestCase):

    def test_create_arc_reactor_icon(self):
        """Verify the dynamically generated Arc Reactor icon is 64x64 RGBA."""
        img = create_arc_reactor_icon()
        self.assertIsInstance(img, Image.Image)
        self.assertEqual(img.size, (64, 64))
        self.assertEqual(img.mode, "RGBA")

    @patch("winreg.OpenKey")
    @patch("winreg.QueryValueEx")
    @patch("winreg.CloseKey")
    def test_is_auto_start_enabled_true(self, mock_close, mock_query, mock_open):
        mock_query.return_value = ("python.exe src/tray_app.py", winreg.REG_SZ if 'winreg' in sys.modules else 1)
        self.assertTrue(is_auto_start_enabled())

    @patch("winreg.OpenKey", side_effect=FileNotFoundError)
    def test_is_auto_start_enabled_false(self, mock_open):
        self.assertFalse(is_auto_start_enabled())

    @patch("winreg.OpenKey")
    @patch("winreg.SetValueEx")
    @patch("winreg.CloseKey")
    def test_set_auto_start_enable(self, mock_close, mock_set, mock_open):
        res = set_auto_start(True)
        self.assertTrue(res)
        mock_set.assert_called_once()

    @patch("winreg.OpenKey")
    @patch("winreg.DeleteValue")
    @patch("winreg.CloseKey")
    def test_set_auto_start_disable(self, mock_close, mock_del, mock_open):
        res = set_auto_start(False)
        self.assertTrue(res)
        mock_del.assert_called_once()

    def test_spidy_system_tray_menu_structure(self):
        """Verify the tray context menu initializes with appropriate items."""
        tray = SpidySystemTray()
        menu = tray._build_menu()
        self.assertIsNotNone(menu)
        items = list(menu.items)
        labels = [item.text for item in items if hasattr(item, "text")]
        self.assertIn("Holographic Command Center", labels)
        self.assertIn("Ambient Voice Assistant", labels)
        self.assertIn("Mute Audio Output", labels)
        self.assertIn("Run at Windows Startup", labels)
        self.assertIn("Exit SPIDY", labels)

    def test_tray_toggle_mute(self):
        tray = SpidySystemTray()
        self.assertFalse(tray._voice_muted)
        tray._toggle_mute()
        self.assertTrue(tray._voice_muted)
        tray._toggle_mute()
        self.assertFalse(tray._voice_muted)


if __name__ == "__main__":
    unittest.main()
