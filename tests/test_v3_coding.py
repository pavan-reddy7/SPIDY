# tests/test_v3_coding.py
"""
Unit Test Suite for SPIDY Phase V3.6 (Developer & Coding Assistant Mode) and V3.7 (Media Control).

Verifies:
1. Git inspection, modified/untracked file extraction, and conventional commit generation.
2. Test runner execution, output parsing (pass/fail/skip), and failure diagnosis.
3. Stack trace parsing and actionable remediation generation for various exception types.
4. Tool plugins: git_manager, run_project_tests, explain_code_error, media_control.
"""

import os
import pathlib
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from coding_engine import CodingEngine, get_coding_engine
from tools.git_manager import GitManagerTool
from tools.test_runner import TestRunnerTool
from tools.explain_error import ExplainErrorTool
from tools.media_control import MediaControlTool


class TestCodingEngineGit(unittest.TestCase):
    def setUp(self):
        self.engine = CodingEngine()

    def test_inspect_git_in_valid_repo(self):
        """Current project should be recognized as a valid git repository."""
        info = self.engine.inspect_git()
        self.assertTrue(info["is_repo"])
        self.assertIn("branch", info)
        self.assertIsInstance(info["total_changes"], int)
        self.assertIsInstance(info["modified_files"], list)
        self.assertIn("speech_summary", info)

    def test_inspect_git_non_repo(self):
        """Non-repo path should return is_repo=False with clean error."""
        info = self.engine.inspect_git(repo_dir=os.environ.get("TEMP", "C:\\Windows\\Temp"))
        # Temp is not a git repo
        if not (pathlib.Path(os.environ.get("TEMP", "C:\\Windows\\Temp")) / ".git").exists():
            self.assertFalse(info["is_repo"])
            self.assertIn("error", info)

    def test_suggest_commit_message_heuristics(self):
        """Commit messages should match conventional commit guidelines."""
        msg1 = self.engine._suggest_commit_message(["tests/test_auth.py"], [], [])
        self.assertIn("test:", msg1)

        msg2 = self.engine._suggest_commit_message(["README.md", "docs/api.md"], [], [])
        self.assertIn("docs:", msg2)

        msg3 = self.engine._suggest_commit_message(["src/ui_app/static/index.html"], [], [])
        self.assertIn("feat(ui):", msg3)


class TestCodingEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = CodingEngine()

    def test_parse_pytest_output_clean_pass(self):
        """Standard pytest pass output should parse pass count and duration."""
        sample_output = """
============================= test session starts =============================
platform win32 -- Python 3.13.15, pytest-9.1.1, pluggy-1.6.0
rootdir: C:\\SPIDY
collected 14 items

tests\\test_v2_ui_server.py ..............                                [100%]
======================= 14 passed, 4 warnings in 29.04s =======================
"""
        parsed = self.engine._parse_pytest_output(sample_output)
        self.assertEqual(parsed["passed"], 14)
        self.assertEqual(parsed["failed"], 0)
        self.assertEqual(parsed["errors"], 0)
        self.assertEqual(parsed["duration"], "29.04s")

    def test_parse_pytest_output_failures(self):
        """Failed test output should isolate failure names and error messages."""
        sample_output = """
=================================== FAILURES ===================================
______________________ TestAuth.test_token_expiration _________________________
def test_token_expiration():
>       assert token.is_valid() is False
E       AssertionError: assert True is False
tests\\test_auth.py:42: AssertionError
=========================== short test summary info ===========================
FAILED tests/test_auth.py::TestAuth::test_token_expiration
====== 1 failed, 12 passed in 1.45s =======
"""
        parsed = self.engine._parse_pytest_output(sample_output)
        self.assertEqual(parsed["failed"], 1)
        self.assertEqual(parsed["passed"], 12)
        self.assertEqual(len(parsed["failures"]), 1)
        self.assertIn("TestAuth.test_token_expiration", parsed["failures"][0]["name"])
        self.assertIn("AssertionError", parsed["failures"][0]["message"])

    def test_run_tests_live_execution(self):
        """Run tests on a tiny fast test file to verify live subprocess execution."""
        res = self.engine.run_tests(framework="pytest", target_path="tests/test_v2_wake.py")
        self.assertTrue(res["success"])
        self.assertGreaterEqual(res["passed"], 1)
        self.assertIn("speech_summary", res)


class TestCodingEngineDiagnosis(unittest.TestCase):
    def setUp(self):
        self.engine = CodingEngine()

    def test_diagnose_name_error(self):
        """NameError should pinpoint undefined symbol and recommend import/declaration."""
        tb = """
Traceback (most recent call last):
  File "src/voice_engine.py", line 313, in VoiceEngine
    on_finish: Optional[Callable[[], None]] = None,
NameError: name 'Callable' is not defined
"""
        diag = self.engine.diagnose_error(tb)
        self.assertTrue(diag["diagnosed"])
        self.assertEqual(diag["error_type"], "NameError")
        self.assertEqual(diag["line"], 313)
        self.assertIn("Callable", diag["root_cause"])
        self.assertIn("Import", diag["recommendation"])

    def test_diagnose_key_error(self):
        """KeyError should detect missing dictionary key and recommend dict.get."""
        tb = """
Traceback (most recent call last):
  File "src/data_parser.py", line 55, in process_user
    email = user_dict['email']
KeyError: 'email'
"""
        diag = self.engine.diagnose_error(tb)
        self.assertEqual(diag["error_type"], "KeyError")
        self.assertEqual(diag["line"], 55)
        self.assertIn("dict.get", diag["recommendation"])

    def test_diagnose_module_not_found(self):
        """ModuleNotFoundError should recommend pip install."""
        tb = "ModuleNotFoundError: No module named 'rich'"
        diag = self.engine.diagnose_error(tb)
        self.assertEqual(diag["error_type"], "ModuleNotFoundError")
        self.assertIn("pip install", diag["recommendation"])


class TestCodingTools(unittest.TestCase):
    def test_git_manager_tool(self):
        """GitManagerTool should execute and return structured repository changes."""
        tool = GitManagerTool()
        self.assertEqual(tool.name, "git_manager")
        res = tool.execute()
        self.assertTrue(res.success)
        self.assertIn("Repository:", res.message)

    def test_test_runner_tool(self):
        """TestRunnerTool should execute and return structured summary."""
        tool = TestRunnerTool()
        self.assertEqual(tool.name, "run_project_tests")
        res = tool.execute(target_path="tests/test_v2_wake.py")
        self.assertTrue(res.success)
        self.assertIn("PASSED", res.message)

    def test_explain_error_tool(self):
        """ExplainErrorTool should analyze provided error text."""
        tool = ExplainErrorTool()
        self.assertEqual(tool.name, "explain_code_error")
        res = tool.execute(error_text="TypeError: unsupported operand type(s) for +: 'int' and 'str'")
        self.assertTrue(res.success)
        self.assertIn("TypeError", res.message)
        self.assertIn("Root Cause:", res.message)

    @mock.patch("tools.media_control._send_key")
    def test_media_control_tool(self, mock_key):
        """MediaControlTool should dispatch virtual key events for volume and media."""
        tool = MediaControlTool()
        self.assertEqual(tool.name, "media_control")

        res_up = tool.execute(action="volume_up", steps=2)
        self.assertTrue(res_up.success)
        self.assertTrue(mock_key.called)

        res_pause = tool.execute(action="pause")
        self.assertTrue(res_pause.success)
        self.assertIn("Play/Pause", res_pause.message)


if __name__ == "__main__":
    unittest.main()

