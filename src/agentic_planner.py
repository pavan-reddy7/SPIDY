# src/agentic_planner.py
"""
SPIDY Dynamic Agentic Planner (Milestone 4)

Upgrades multi-step execution from fixed regex templates to an autonomous LLM planner:
1. Dynamic Plan Generation:
   - Evaluates any user goal against registered tools.
   - Generates structured, dependency-aware TaskStep sequences with retries & fallbacks.
   - Graceful deterministic fallback to Phase 10 templates if offline.
2. Plan Blueprint & User Confirmation:
   - Formats clear, readable execution blueprints for terminal and UI WebSocket.
3. Multimodal Vision Verification:
   - Supports 'vision:<expectation>' step verification conditions.
   - Employs Gemini Multimodal Vision or local OCR fallback to verify UI/screen state.
4. Self-Correction & Dynamic Re-planning:
   - When a step fails after retries, prompts LLM (or heuristic recovery engine)
     to generate corrective steps and dynamically inject them into the active plan.
"""

from __future__ import annotations

import json
import os
import re
import uuid
from typing import Any, Dict, List, Optional, Tuple

from task_planner import (
    Plan,
    TaskStep,
    StepType,
    StepStatus,
    _step,
    _verify_step,
    _wait_step,
    parse_goal,
)
from tool_base import ToolRegistry

try:
    from google import genai
    from google.genai import types
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


class DynamicAgenticPlanner:
    """Autonomous planner with dynamic LLM composition, vision verification, and replanning."""

    def __init__(self, brain=None):
        self.brain = brain
        self.api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        self.model_name = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
        self._client: Optional[genai.Client] = None

        if GEMINI_AVAILABLE and self.api_key:
            try:
                self._client = genai.Client(api_key=self.api_key)
            except Exception:
                self._client = None

    def is_llm_ready(self) -> bool:
        """Check if LLM reasoning is available."""
        if self.brain and hasattr(self.brain, "is_available") and self.brain.is_available():
            return True
        return self._client is not None and bool(self.api_key)

    def _extract_json_block(self, text: str) -> Optional[Any]:
        """Safely parse JSON from raw LLM output even if surrounded by markdown fences."""
        cleaned = text.strip()
        # Remove markdown code blocks if present
        if "```json" in cleaned:
            cleaned = cleaned.split("```json", 1)[1].split("```", 1)[0].strip()
        elif "```" in cleaned:
            cleaned = cleaned.split("```", 1)[1].split("```", 1)[0].strip()

        try:
            return json.loads(cleaned)
        except Exception:
            # Fallback regex search for JSON object or array
            m = re.search(r"(\{|\[).*(\}|\])", cleaned, re.DOTALL)
            if m:
                try:
                    return json.loads(m.group(0))
                except Exception:
                    pass
        return None

    def generate_dynamic_plan(self, goal: str, registry: Optional[ToolRegistry] = None) -> Plan:
        """
        Devise an ordered, executable TaskStep plan for any goal.
        Uses LLM if available; falls back seamlessly to deterministic templates.
        """
        if not self.is_llm_ready() or registry is None:
            return parse_goal(goal)

        tools = registry.get_all_tools()
        catalog_lines = [f"- {t.name}: {t.description}" for t in tools[:45]]
        tools_catalog = "\n".join(catalog_lines)

        prompt = (
            f"You are SPIDY, the user's autonomous AI planning cortex on Windows.\n"
            f"User Goal: \"{goal}\"\n\n"
            f"Available Registered Tools on Windows:\n"
            f"{tools_catalog}\n\n"
            f"Create an optimal multi-step plan to achieve this goal.\n"
            f"Rules:\n"
            f"1. Use registered tool names exactly as shown.\n"
            f"2. Use 'action' for tool execution, 'wait' for pauses, and 'verify' for assertions.\n"
            f"3. For visual confirmation of apps/screens, use step_type 'verify' with condition 'vision:<expected element or text>'.\n"
            f"4. Provide realistic parameters (e.g. 'target').\n"
            f"5. Output ONLY a valid JSON object matching this schema:\n"
            f"{{\n"
            f"  \"plan_name\": \"Short title\",\n"
            f"  \"steps\": [\n"
            f"    {{\n"
            f"      \"description\": \"Clear human summary\",\n"
            f"      \"tool_name\": \"exact_tool_name\",\n"
            f"      \"params\": {{\"param_key\": \"value\"}},\n"
            f"      \"step_type\": \"action\",\n"
            f"      \"condition\": null,\n"
            f"      \"wait_seconds\": 1.0,\n"
            f"      \"max_retries\": 2,\n"
            f"      \"fallback_tool\": null,\n"
            f"      \"fallback_params\": {{}}\n"
            f"    }}\n"
            f"  ]\n"
            f"}}"
        )

        try:
            client = self._client or (self.brain._client if self.brain else None)
            if not client:
                return parse_goal(goal)

            response = client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.2,
                )
            )

            raw_text = response.text if response and response.text else ""
            data = self._extract_json_block(raw_text)

            if data and isinstance(data, dict) and "steps" in data and isinstance(data["steps"], list) and data["steps"]:
                steps: List[TaskStep] = []
                for s in data["steps"]:
                    st_str = s.get("step_type", "action").lower()
                    if st_str == "verify":
                        st_type = StepType.VERIFY
                    elif st_str == "wait":
                        st_type = StepType.WAIT
                    elif st_str == "observe":
                        st_type = StepType.OBSERVE
                    elif st_str == "branch":
                        st_type = StepType.BRANCH
                    elif st_str == "loop":
                        st_type = StepType.LOOP
                    else:
                        st_type = StepType.ACTION

                    step_obj = TaskStep(
                        step_id=str(uuid.uuid4())[:8],
                        description=s.get("description", "Execute step"),
                        step_type=st_type,
                        tool_name=s.get("tool_name"),
                        params=s.get("params") or {},
                        max_retries=s.get("max_retries", 2),
                        fallback_tool=s.get("fallback_tool"),
                        fallback_params=s.get("fallback_params") or {},
                        condition=s.get("condition"),
                        wait_seconds=float(s.get("wait_seconds", 1.0)),
                    )
                    steps.append(step_obj)

                return Plan(
                    plan_id=f"plan_{uuid.uuid4().hex[:8]}",
                    goal=goal,
                    steps=steps,
                )
        except Exception as e:
            print(f"[Agentic Planner Notice]: LLM plan generation failed ({e}), using deterministic template.")

        # Graceful fallback to deterministic template
        return parse_goal(goal)

    def verify_with_vision(self, expected_cue: str, registry: Optional[ToolRegistry] = None) -> Tuple[bool, str]:
        """
        Verify that an expected visual element or state is present on screen.
        Uses multimodal vision when available, with local OCR fallback.
        """
        if not expected_cue:
            return True, "No visual condition specified."

        # 1. Multimodal AI Vision
        try:
            from vision_agent import inspect_screen
            vlm_prompt = (
                f"Does the computer screen display: '{expected_cue}'? "
                f"Answer with 'YES: <details>' if present, or 'NO: <details>' if not found."
            )
            vlm_res, success = inspect_screen(prompt=vlm_prompt, target="screen")
            if success and vlm_res:
                clean_res = vlm_res.strip().lower()
                if clean_res.startswith("yes") or "yes" in clean_res[:15]:
                    return True, f"Visual confirmation: {vlm_res[:120]}"
                elif clean_res.startswith("no"):
                    return False, f"Visual check failed: {vlm_res[:120]}"
        except Exception:
            pass

        # 2. Local OCR Fallback
        try:
            import screen_capture
            from ocr_engine import extract_text

            img = screen_capture.capture_full_screen()
            ocr_text = extract_text(img).lower()
            tokens = [t.strip().lower() for t in re.split(r"[\s,;]+", expected_cue) if len(t.strip()) > 2]

            matches = sum(1 for t in tokens if t in ocr_text)
            match_pct = (matches / len(tokens)) if tokens else 1.0

            if match_pct >= 0.5:
                return True, f"OCR verified keywords for '{expected_cue}' ({matches}/{len(tokens)} terms found)"
            else:
                return False, f"OCR could not locate '{expected_cue}' on screen"
        except Exception as e:
            return False, f"Vision verification unavailable: {e}"

    def replan_on_failure(
        self,
        failed_step: TaskStep,
        error_msg: str,
        plan: Plan,
        registry: Optional[ToolRegistry] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> List[TaskStep]:
        """
        Generate dynamic corrective recovery steps when a step fails after all retries.
        """
        if not self.is_llm_ready() or registry is None:
            return self._heuristic_replan(failed_step, error_msg, plan)

        pending_steps = [s.description for s in plan.steps if s.status == StepStatus.PENDING]
        tools = registry.get_all_tools()
        tool_names = [t.name for t in tools[:40]]

        prompt = (
            f"You are SPIDY, the user's self-correcting task planner.\n"
            f"Active Goal: \"{plan.goal}\"\n"
            f"A step has failed after exhausting all retries.\n"
            f"Failed Step: \"{failed_step.description}\"\n"
            f"Tool: \"{failed_step.tool_name}\" with params: {failed_step.params}\n"
            f"Error Encountered: \"{error_msg}\"\n"
            f"Remaining Pending Steps: {pending_steps}\n"
            f"Available Registered Tools: {tool_names}\n\n"
            f"Devise 1 to 2 corrective TaskSteps to fix or bypass this issue and continue toward the goal.\n"
            f"Output ONLY a valid JSON array of corrective steps:\n"
            f"[\n"
            f"  {{\n"
            f"    \"description\": \"Recovery step description\",\n"
            f"    \"tool_name\": \"registered_tool_name\",\n"
            f"    \"params\": {{\"param_key\": \"value\"}},\n"
            f"    \"step_type\": \"action\"\n"
            f"  }}\n"
            f"]"
        )

        try:
            client = self._client or (self.brain._client if self.brain else None)
            if client:
                res = client.models.generate_content(
                    model=self.model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(temperature=0.2),
                )
                raw_text = res.text if res and res.text else ""
                data = self._extract_json_block(raw_text)

                if data and isinstance(data, list) and data:
                    corrective: List[TaskStep] = []
                    for item in data:
                        corrective.append(TaskStep(
                            step_id=str(uuid.uuid4())[:8],
                            description=item.get("description", "Corrective action"),
                            step_type=StepType.ACTION,
                            tool_name=item.get("tool_name"),
                            params=item.get("params") or {},
                            max_retries=1,
                        ))
                    return corrective
        except Exception as e:
            print(f"[Replanning Notice]: LLM recovery failed ({e}), using heuristic recovery.")

        return self._heuristic_replan(failed_step, error_msg, plan)

    def _heuristic_replan(self, failed_step: TaskStep, error_msg: str, plan: Plan) -> List[TaskStep]:
        """Deterministic smart recovery rules when offline."""
        tool_name = (failed_step.tool_name or "").lower()
        err_lower = error_msg.lower()

        # 1. File not found -> inject find_files step
        if tool_name == "read_file" and ("not found" in err_lower or "no such" in err_lower):
            raw_target = failed_step.params.get("target", "")
            fname = os.path.basename(raw_target) if raw_target else "*.txt"
            return [
                _step(f"Search directory tree for '{fname}'", "find_files", {"target": fname}, max_retries=1)
            ]

        # 2. Open app failed -> verify active window context
        if tool_name == "open_application":
            return [
                _step("Check active window status", "get_active_window", max_retries=1)
            ]

        # 3. Web search failed -> take screen report
        if tool_name == "web_search":
            return [
                _step("Capture desktop state snapshot", "screenshot", max_retries=1)
            ]

        return []

    def format_plan_for_user(self, plan: Plan) -> str:
        """Render a human-readable SPIDY execution blueprint."""
        lines = [
            f"📋 SPIDY EXECUTION BLUEPRINT [{plan.plan_id.upper()}]",
            f"🎯 Goal: \"{plan.goal}\"",
            f"🔢 Total Steps: {len(plan.steps)}",
            "───────────────────────────────────────────────────────────",
        ]
        for idx, step in enumerate(plan.steps, 1):
            st_badge = step.step_type.value.upper()
            tool_info = f" (tool: {step.tool_name})" if step.tool_name else ""
            cond_info = f" [verify: {step.condition}]" if step.condition else ""
            lines.append(f"  {idx:02d}. [{st_badge}] {step.description}{tool_info}{cond_info}")
        lines.append("───────────────────────────────────────────────────────────")
        return "\n".join(lines)

    def plan_to_dict(self, plan: Plan) -> Dict[str, Any]:
        """Convert plan to serializable dictionary for UI WebSocket."""
        return {
            "plan_id": plan.plan_id,
            "goal": plan.goal,
            "steps_count": len(plan.steps),
            "steps": [
                {
                    "step_id": s.step_id,
                    "description": s.description,
                    "step_type": s.step_type.value,
                    "tool_name": s.tool_name,
                    "status": s.status.value,
                    "condition": s.condition,
                }
                for s in plan.steps
            ],
        }


# Global singleton
_GLOBAL_PLANNER: Optional[DynamicAgenticPlanner] = None


def get_agentic_planner() -> DynamicAgenticPlanner:
    """Access global DynamicAgenticPlanner instance."""
    global _GLOBAL_PLANNER
    if _GLOBAL_PLANNER is None:
        _GLOBAL_PLANNER = DynamicAgenticPlanner()
    return _GLOBAL_PLANNER

