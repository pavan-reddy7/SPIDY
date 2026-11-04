# tests/test_v2_vision.py
"""
Unit tests for SPIDY Phase V2.3: Multimodal Vision Eyes ("Look at my screen").
Tests:
1. Image preparation and downscaling for VLM efficiency.
2. Vision agent multimodal inspection with mocked Gemini responses.
3. Local OCR fallback when vision API is unavailable.
4. LookAtScreenTool execution, attributes, and discovery.
5. Function declaration schema and keyword intent routing.
"""

import os
import sys
import unittest
from unittest import mock
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import vision_agent
from tool_base import ToolRegistry, PERMISSION_SAFE
from intent_parser import parse_intent
from tool_schemas import build_genai_tool_declarations
from tools.look_at_screen import LookAtScreenTool


class TestVisionAgent(unittest.TestCase):
    def setUp(self):
        # Create a temporary test image
        self.test_img_path = os.path.join(os.path.dirname(__file__), "test_temp_screen.png")
        img = Image.new("RGBA", (2560, 1440), color=(100, 150, 200, 255))
        img.save(self.test_img_path, "PNG")

    def tearDown(self):
        if os.path.exists(self.test_img_path):
            try:
                os.remove(self.test_img_path)
            except OSError:
                pass

    def test_image_preparation_and_downscale(self):
        """Ultra-high-res images should be downscaled to max 1920 dimension and converted to RGB."""
        prepared = vision_agent._prepare_image_for_vlm(self.test_img_path, max_dimension=1920)
        self.assertEqual(prepared.mode, "RGB")
        self.assertLessEqual(max(prepared.size), 1920)
        self.assertGreater(prepared.size[0], 0)

    @mock.patch("screen_capture.capture_full_screen")
    @mock.patch("google.genai.Client")
    def test_inspect_screen_with_gemini(self, mock_client_cls, mock_capture):
        """Simulate Gemini multimodal visual analysis."""
        mock_capture.return_value = self.test_img_path

        mock_response = mock.MagicMock()
        mock_response.text = "Sir, I observe VS Code open on your desktop with zero syntax errors."
        mock_client = mock.MagicMock()
        mock_client.models.generate_content.return_value = mock_response
        mock_client_cls.return_value = mock_client

        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "fake_key"}):
            with mock.patch("vision_agent.GEMINI_VISION_AVAILABLE", True):
                result = vision_agent.inspect_screen(user_question="Check my code", target="full")
                self.assertIn("VS Code", result)
                self.assertIn("Sir", result)

    @mock.patch("screen_capture.capture_full_screen")
    @mock.patch("vision_agent.extract_text")
    def test_inspect_screen_ocr_fallback(self, mock_ocr, mock_capture):
        """When Gemini vision fails or is offline, system should fall back to local OCR."""
        mock_capture.return_value = self.test_img_path
        mock_ocr.return_value = "def calculate_total(): return 42"

        with mock.patch("vision_agent.GEMINI_VISION_AVAILABLE", False):
            result = vision_agent.inspect_screen(user_question="What is open?", target="full")
            self.assertIn("calculate_total", result)
            self.assertIn("Sir", result)


class TestLookAtScreenTool(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = ToolRegistry()
        tools_dir = os.path.join(os.path.dirname(__file__), "..", "src", "tools")
        cls.registry.discover(tools_dir)

    def test_tool_registered(self):
        """Tool should be discovered in ToolRegistry."""
        tool = self.registry.get("look_at_screen")
        self.assertIsNotNone(tool)
        self.assertEqual(tool.name, "look_at_screen")
        self.assertEqual(tool.permission_level, PERMISSION_SAFE)

    def test_tool_in_schemas(self):
        """look_at_screen should be represented in GenAI declarations."""
        decls = build_genai_tool_declarations(self.registry)
        names = [d.name for d in decls]
        self.assertIn("look_at_screen", names)

    def test_intent_parsing(self):
        """Natural phrases should route to look_at_screen."""
        for phrase in ["look at screen", "look at my screen", "inspect screen", "analyze screen", "see screen"]:
            match = parse_intent(phrase, self.registry)
            self.assertIsNotNone(match, f"Failed to match phrase: {phrase}")
            tool, params = match
            self.assertEqual(tool.name, "look_at_screen")

    @mock.patch("tools.look_at_screen.inspect_screen", return_value="Everything looks nominal on your display, Sir.")
    def test_tool_execute(self, mock_inspect):
        """Tool execute should return ToolResult with analysis."""
        tool = LookAtScreenTool()
        res = tool.execute(query="check display")
        self.assertTrue(res.success)
        self.assertIn("nominal", res.message)

    def test_window_inspector_integration(self):
        """Verify window_inspector reports open windows and desktop summary."""
        import window_inspector
        wins = window_inspector.get_open_desktop_windows(include_spidy=True)
        self.assertIsInstance(wins, list)
        summary = window_inspector.get_desktop_summary(include_spidy=True)
        self.assertIsInstance(summary, str)
        chrome_summary = window_inspector.get_chrome_tabs_summary()
        self.assertIsInstance(chrome_summary, str)

    def test_active_window_tool_reports_background(self):
        """Verify get_active_window tool includes desktop and background applications."""
        from tools.active_window import ActiveWindowTool
        tool = ActiveWindowTool()
        res = tool.execute()
        self.assertTrue(res.success)
        self.assertIn("Active window:", res.message)
        self.assertIn("desktop_summary", res.data)


if __name__ == "__main__":
    unittest.main()
