# tests/test_v3_agentic_planner.py
"""
Test Suite for SPIDY Milestone 4: Dynamic Agentic Planning with Vision Verification.
"""

import json
import os
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from agentic_planner import DynamicAgenticPlanner, get_agentic_planner
from task_planner import Plan, TaskStep, StepType, StepStatus, _step
from task_runner import TaskRunner, RunStatus, TaskVerificationError
from tool_base import ToolRegistry, Tool, ToolResult, PERMISSION_SAFE
from tools.run_task import RunTaskTool


class DummySuccessTool(Tool):
    @property
    def name(self) -> str:
        return "dummy_success"
    @property
    def description(self) -> str:
        return "Always succeeds"
    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE
    @property
    def keywords(self) -> list[str]:
        return ["dummy"]
    def execute(self, **params) -> ToolResult:
        return ToolResult(success=True, message="Dummy tool succeeded")


class DummyFailTool(Tool):
    @property
    def name(self) -> str:
        return "dummy_fail"
    @property
    def description(self) -> str:
        return "Always fails"
    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE
    @property
    def keywords(self) -> list[str]:
        return ["fail"]
    def execute(self, **params) -> ToolResult:
        return ToolResult(success=False, message="Simulated tool failure: file not found")


class TestAgenticPlanner(unittest.TestCase):

    def setUp(self):
        self.planner = DynamicAgenticPlanner()
        self.registry = ToolRegistry()
        self.registry.register(DummySuccessTool())
        self.registry.register(DummyFailTool())

    def test_singleton_planner(self):
        p1 = get_agentic_planner()
        p2 = get_agentic_planner()
        self.assertIs(p1, p2)

    def test_extract_json_block(self):
        """Test markdown code block and plain JSON parsing."""
        raw_md = '```json\n{"plan_name": "Test", "steps": []}\n```'
        parsed = self.planner._extract_json_block(raw_md)
        self.assertEqual(parsed, {"plan_name": "Test", "steps": []})

        raw_plain = '{"plan_name": "Plain", "steps": [1, 2]}'
        parsed_plain = self.planner._extract_json_block(raw_plain)
        self.assertEqual(parsed_plain, {"plan_name": "Plain", "steps": [1, 2]})

    def test_generate_dynamic_plan_fallback_when_offline(self):
        """When LLM is not ready, falls back to deterministic template plan."""
        with patch.object(self.planner, "is_llm_ready", return_value=False):
            plan = self.planner.generate_dynamic_plan("check git status and run tests", self.registry)
            self.assertIsInstance(plan, Plan)
            self.assertGreater(len(plan.steps), 0)
            self.assertEqual(plan.goal, "check git status and run tests")

    def test_generate_dynamic_plan_with_mock_llm(self):
        """When LLM returns structured JSON plan, creates valid Plan with TaskSteps."""
        mock_response = MagicMock()
        mock_response.text = json.dumps({
            "plan_name": "Autonomous Project Check",
            "steps": [
                {
                    "description": "Run dummy action",
                    "tool_name": "dummy_success",
                    "params": {"target": "src"},
                    "step_type": "action",
                    "max_retries": 1
                },
                {
                    "description": "Verify screen visual",
                    "step_type": "verify",
                    "condition": "vision:notepad window",
                }
            ]
        })

        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_response

        with patch.object(self.planner, "is_llm_ready", return_value=True), \
             patch.object(self.planner, "_client", mock_client):
            plan = self.planner.generate_dynamic_plan("custom multi-step goal", self.registry)
            self.assertEqual(len(plan.steps), 2)
            self.assertEqual(plan.steps[0].tool_name, "dummy_success")
            self.assertEqual(plan.steps[1].step_type, StepType.VERIFY)
            self.assertEqual(plan.steps[1].condition, "vision:notepad window")

    def test_format_plan_for_user(self):
        """Verify plan blueprint formatting."""
        plan = Plan(
            plan_id="plan_abc123",
            goal="Test display blueprint",
            steps=[
                _step("First step", "dummy_success"),
                TaskStep(
                    step_id="step2",
                    description="Visual confirmation",
                    step_type=StepType.VERIFY,
                    condition="vision:chrome running",
                )
            ]
        )
        formatted = self.planner.format_plan_for_user(plan)
        self.assertIn("SPIDY EXECUTION BLUEPRINT", formatted)
        self.assertIn("Test display blueprint", formatted)
        self.assertIn("01. [ACTION] First step", formatted)
        self.assertIn("02. [VERIFY] Visual confirmation", formatted)

    def test_plan_to_dict(self):
        """Verify dictionary serialization for UI WebSocket."""
        plan = Plan(
            plan_id="plan_xyz",
            goal="Serialize me",
            steps=[_step("Step 1", "dummy_success")]
        )
        d = self.planner.plan_to_dict(plan)
        self.assertEqual(d["plan_id"], "plan_xyz")
        self.assertEqual(d["goal"], "Serialize me")
        self.assertEqual(d["steps_count"], 1)
        self.assertEqual(d["steps"][0]["tool_name"], "dummy_success")

    @patch("vision_agent.inspect_screen")
    def test_verify_with_vision_multimodal_success(self, mock_inspect):
        """Multimodal AI vision confirms visual match."""
        mock_inspect.return_value = ("YES: The notepad window is clearly visible on desktop.", True)
        verified, msg = self.planner.verify_with_vision("notepad window", self.registry)
        self.assertTrue(verified)
        self.assertIn("Visual confirmation", msg)

    @patch("vision_agent.inspect_screen")
    def test_verify_with_vision_multimodal_failure(self, mock_inspect):
        """Multimodal AI vision reports element missing."""
        mock_inspect.return_value = ("NO: There is no notepad window visible.", True)
        verified, msg = self.planner.verify_with_vision("notepad window", self.registry)
        self.assertFalse(verified)
        self.assertIn("Visual check failed", msg)

    @patch("ocr_engine.extract_text")
    @patch("screen_capture.capture_full_screen")
    def test_verify_with_vision_ocr_fallback(self, mock_capture, mock_ocr):
        """Fallback to local OCR when multimodal vision is unavailable."""
        with patch("vision_agent.inspect_screen", side_effect=ImportError("No VLM")):
            mock_ocr.return_value = "Visual Studio Code - test.py - SPIDY"
            mock_capture.return_value = MagicMock()

            # Expecting keywords found in OCR
            verified, msg = self.planner.verify_with_vision("Visual Studio Code", self.registry)
            self.assertTrue(verified)
            self.assertIn("OCR verified keywords", msg)

            # Expecting keywords NOT found in OCR
            verified2, msg2 = self.planner.verify_with_vision("Photoshop Editing Tool", self.registry)
            self.assertFalse(verified2)
            self.assertIn("could not locate", msg2)

    def test_heuristic_replan_on_file_error(self):
        """Heuristic self-correction injects search step when file not found."""
        failed_step = _step("Read missing file", "read_file", {"target": "data/missing.txt"})
        plan = Plan(plan_id="p1", goal="read file")
        corrective = self.planner._heuristic_replan(failed_step, "No such file or directory: missing.txt", plan)
        self.assertEqual(len(corrective), 1)
        self.assertEqual(corrective[0].tool_name, "find_files")
        self.assertEqual(corrective[0].params["target"], "missing.txt")


class TestAgenticRunnerIntegration(unittest.TestCase):

    def setUp(self):
        self.registry = ToolRegistry()
        self.registry.register(DummySuccessTool())
        self.registry.register(DummyFailTool())
        self.planner = DynamicAgenticPlanner()

    def test_runner_vision_verification_success(self):
        """TaskRunner executes a plan with vision verification condition successfully."""
        plan = Plan(
            plan_id="p_vision",
            goal="Vision test",
            steps=[
                _step("Action step", "dummy_success"),
                TaskStep(
                    step_id="v_step",
                    description="Confirm on screen",
                    step_type=StepType.VERIFY,
                    condition="vision:my application",
                )
            ]
        )

        with patch.object(self.planner, "verify_with_vision", return_value=(True, "Element confirmed on screen")):
            runner = TaskRunner(agentic_replanner=self.planner, retry_delay_s=0.01)
            report = runner.run(plan, self.registry)
            self.assertEqual(report.status, RunStatus.DONE)
            self.assertEqual(report.steps_done, 2)
            self.assertEqual(report.steps_failed, 0)

    def test_runner_dynamic_replanning_self_correction(self):
        """
        When a step fails, TaskRunner asks planner for corrective steps,
        injects them into the plan dynamically, and completes successfully.
        """
        plan = Plan(
            plan_id="p_replan",
            goal="Self-correction test",
            steps=[
                _step("Initial failing action", "dummy_fail", max_retries=0),
            ]
        )

        recovery_step = _step("Injected recovery action", "dummy_success")

        with patch.object(self.planner, "replan_on_failure", return_value=[recovery_step]):
            runner = TaskRunner(agentic_replanner=self.planner, retry_delay_s=0.01)
            report = runner.run(plan, self.registry)
            self.assertEqual(report.status, RunStatus.DONE)
            # Initial step + Injected recovery step = 2 steps executed
            self.assertEqual(report.steps_done, 2)
            self.assertEqual(len(plan.steps), 2)
            self.assertEqual(plan.steps[1].description, "Injected recovery action")

    def test_run_task_tool_with_agentic_planner(self):
        """RunTaskTool executes goal using agentic planner and returns ToolResult."""
        tool = RunTaskTool()
        global_planner = get_agentic_planner()
        with patch.object(global_planner, "generate_dynamic_plan") as mock_gen:
            plan = Plan(
                plan_id="p_tool",
                goal="Run system info task",
                steps=[_step("System check", "dummy_success")]
            )
            mock_gen.return_value = plan
            res = tool.execute(target="Run system info task", _registry=self.registry)
            self.assertTrue(res.success)
            self.assertIn("1/1 done", res.message)


if __name__ == "__main__":
    unittest.main()
