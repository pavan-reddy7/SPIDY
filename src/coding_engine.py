# src/coding_engine.py
"""
SPIDY Coding & Developer Assistant Engine (Phase V3.6)

Provides deep integration with software development workflows:
1. Git Management:
   - Branch status, uncommitted changes, modified/untracked files
   - Git diff inspection with stats and smart conventional commit generation
2. Project Test Runner:
   - Safe test execution (pytest, unittest, npm test)
   - Structured output parsing: total, passed, failed, skipped, duration
   - High-fidelity failure diagnosis with exact traceback extraction
3. Error Diagnoser:
   - Stack trace and runtime error parsing (Python, JavaScript, TypeScript)
   - Root cause analysis with line/file isolation and recommended fix snippets
"""

import os
import pathlib
import re
import subprocess
import sys
from typing import Any, Dict, List, Optional

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent


class CodingEngine:
    """Core developer assistant engine for Git, automated tests, and error diagnosis."""

    def __init__(self, default_root: Optional[pathlib.Path] = None):
        self.root = default_root or PROJECT_ROOT

    # -------------------------------------------------------------------------
    # 1. Git Workflow & Diff Analysis
    # -------------------------------------------------------------------------
    def inspect_git(self, repo_dir: Optional[str] = None) -> Dict[str, Any]:
        """
        Inspect current Git repository status, changed files, and branch telemetry.
        """
        target = pathlib.Path(repo_dir).resolve() if repo_dir else self.root
        no_win = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        if not (target / ".git").exists():
            # Check if within a subfolder of a git repo
            try:
                res = subprocess.run(
                    ["git", "rev-parse", "--show-toplevel"],
                    cwd=str(target),
                    capture_output=True,
                    text=True,
                    timeout=3,
                    creationflags=no_win,
                )
                if res.returncode == 0 and res.stdout.strip():
                    target = pathlib.Path(res.stdout.strip())
                else:
                    return {"is_repo": False, "error": f"'{target}' is not a Git repository."}
            except Exception as e:
                return {"is_repo": False, "error": str(e)}

        try:
            # 1. Branch name
            branch_res = subprocess.run(
                ["git", "branch", "--show-current"],
                cwd=str(target),
                capture_output=True,
                text=True,
                timeout=3,
                creationflags=no_win,
            )
            branch = branch_res.stdout.strip() or "HEAD (detached)"

            # 2. Porcelain Status
            status_res = subprocess.run(
                ["git", "status", "--porcelain=v1"],
                cwd=str(target),
                capture_output=True,
                text=True,
                timeout=4,
                creationflags=no_win,
            )
            lines = [l.strip() for l in status_res.stdout.splitlines() if l.strip()]

            modified: List[str] = []
            untracked: List[str] = []
            staged: List[str] = []
            deleted: List[str] = []

            for line in lines:
                code = line[:2]
                filename = line[3:].strip()
                if "?" in code:
                    untracked.append(filename)
                else:
                    if "M" in code:
                        modified.append(filename)
                    if "A" in code or code.startswith("M "):
                        staged.append(filename)
                    if "D" in code:
                        deleted.append(filename)

            # 3. Diff stat summary
            diff_stat_res = subprocess.run(
                ["git", "diff", "--stat"],
                cwd=str(target),
                capture_output=True,
                text=True,
                timeout=4,
                creationflags=no_win,
            )
            stat_summary = diff_stat_res.stdout.strip()

            is_clean = len(lines) == 0

            # Generate smart conventional commit suggestion based on changed files
            suggested_commit = self._suggest_commit_message(modified, untracked, deleted)

            if is_clean:
                speech_summary = f"Branch '{branch}' is clean with zero uncommitted changes."
            else:
                speech_summary = (
                    f"Branch '{branch}' has {len(lines)} uncommitted file{'s' if len(lines) != 1 else ''}: "
                    f"{len(modified)} modified, {len(untracked)} untracked."
                )

            return {
                "is_repo": True,
                "repo_path": str(target),
                "branch": branch,
                "is_clean": is_clean,
                "total_changes": len(lines),
                "modified_files": modified,
                "untracked_files": untracked,
                "staged_files": staged,
                "deleted_files": deleted,
                "diff_stat": stat_summary,
                "suggested_commit": suggested_commit,
                "speech_summary": speech_summary,
            }
        except Exception as e:
            return {"is_repo": True, "error": str(e), "speech_summary": f"Git inspection failed: {e}"}

    def _suggest_commit_message(self, modified: List[str], untracked: List[str], deleted: List[str]) -> str:
        """Heuristic generator for conventional commit message based on diff changes."""
        all_changed = modified + untracked + deleted
        if not all_changed:
            return "chore: clean working tree"

        # Categorize changes
        if any("test" in f.lower() for f in all_changed) and len(all_changed) <= 3:
            return "test: update unit test assertions and coverage"
        if any("doc" in f.lower() or f.endswith(".md") for f in all_changed) and all(f.endswith(".md") for f in all_changed):
            return "docs: update system documentation and roadmap"
        if any("ui" in f.lower() or f.endswith((".html", ".css", ".js")) for f in all_changed):
            return "feat(ui): update holographic command center and interactive panels"
        if any("tool" in f.lower() for f in all_changed):
            return "feat(tools): add developer assistant capabilities"

        primary_file = pathlib.Path(all_changed[0]).stem
        return f"feat: update {primary_file} implementation"

    # -------------------------------------------------------------------------
    # 2. Project Test Execution & Output Parsing
    # -------------------------------------------------------------------------
    def run_tests(
        self,
        framework: str = "pytest",
        target_path: Optional[str] = None,
        filter_keyword: Optional[str] = None,
        timeout: int = 45,
    ) -> Dict[str, Any]:
        """
        Execute project unit tests safely, parsing results into structured metrics.
        Supported frameworks: 'pytest', 'unittest', 'npm'
        """
        cwd = self.root
        framework = framework.lower().strip()
        cmd: List[str] = []

        if framework == "pytest":
            python_exe = sys.executable
            cmd = [python_exe, "-m", "pytest", "-q"]
            if target_path:
                tp = pathlib.Path(target_path)
                if not tp.is_absolute():
                    tp = (self.root / tp).resolve()
                cmd.append(str(tp))
            if filter_keyword:
                cmd.extend(["-k", filter_keyword])
        elif framework == "unittest":
            python_exe = sys.executable
            cmd = [python_exe, "-m", "unittest"]
            if target_path:
                cmd.append(target_path)
        elif framework == "npm":
            cmd = ["npm.cmd" if os.name == "nt" else "npm", "test"]
        else:
            return {"success": False, "error": f"Unsupported test framework '{framework}'. Use 'pytest' or 'unittest'."}

        try:
            start_time = sys.platform
            no_win = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            proc = subprocess.run(
                cmd,
                cwd=str(cwd),
                capture_output=True,
                text=True,
                timeout=timeout,
                creationflags=no_win,
            )

            stdout = proc.stdout or ""
            stderr = proc.stderr or ""
            combined = f"{stdout}\n{stderr}"

            parsed = self._parse_pytest_output(combined) if framework == "pytest" else self._parse_generic_test_output(combined)
            passed_all = proc.returncode == 0 and parsed["failed"] == 0 and parsed["errors"] == 0

            # Spoken summary for voice feedback
            if passed_all:
                if parsed["total"] > 0:
                    speech = f"All {parsed['passed']} tests passed successfully in {parsed['duration']}."
                else:
                    speech = "Test runner completed with zero failures."
            else:
                fail_count = parsed["failed"] + parsed["errors"]
                top_fail = parsed["failures"][0]["name"] if parsed["failures"] else "test suite"
                speech = f"Test run failed: {fail_count} test{'s' if fail_count != 1 else ''} failed. First issue in {top_fail}."

            return {
                "success": passed_all,
                "framework": framework,
                "exit_code": proc.returncode,
                "total": parsed["total"],
                "passed": parsed["passed"],
                "failed": parsed["failed"],
                "errors": parsed["errors"],
                "skipped": parsed["skipped"],
                "duration": parsed["duration"],
                "failures": parsed["failures"],
                "speech_summary": speech,
                "raw_output": combined[-1500:] if len(combined) > 1500 else combined,
            }
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": f"Test execution timed out after {timeout} seconds.",
                "speech_summary": f"Test run timed out after {timeout} seconds.",
                "total": 0, "passed": 0, "failed": 0, "errors": 1, "skipped": 0, "failures": [],
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "speech_summary": f"Could not run tests: {e}",
                "total": 0, "passed": 0, "failed": 0, "errors": 1, "skipped": 0, "failures": [],
            }

    def _parse_pytest_output(self, output: str) -> Dict[str, Any]:
        """Extract pass/fail/error/duration metrics and failures from pytest output."""
        passed = 0
        failed = 0
        errors = 0
        skipped = 0
        duration = "0.0s"

        # Regex for summary line: matches both standard pytest (with ===) and quiet -q output
        # e.g. "7 passed, 1 warning in 1.87s" or "=== 78 passed, 18 warnings in 28.50s ==="
        p_match = re.search(r"\b(\d+)\s+passed\b", output)
        if p_match: passed = int(p_match.group(1))

        f_match = re.search(r"\b(\d+)\s+failed\b", output)
        if f_match: failed = int(f_match.group(1))

        e_match = re.search(r"\b(\d+)\s+error(?:s)?\b", output)
        if e_match: errors = int(e_match.group(1))

        s_match = re.search(r"\b(\d+)\s+skipped\b", output)
        if s_match: skipped = int(s_match.group(1))

        d_match = re.search(r"\bin\s+([\d\.]+[smh])\b", output)
        if d_match: duration = d_match.group(1)

        # Extract specific failures
        failures: List[Dict[str, str]] = []
        fail_blocks = re.findall(r"_{3,}\s*(.*?)\s*_{3,}(.*?)(?=(?:_{3,}|\Z|=+))", output, re.DOTALL)
        for name, details in fail_blocks[:5]:
            clean_name = name.strip()
            # Extract exception message line
            exc_line = ""
            for line in reversed(details.strip().splitlines()):
                if line.strip().startswith("E ") or "Error" in line:
                    exc_line = line.strip().lstrip("E ").strip()
                    break
            failures.append({
                "name": clean_name,
                "message": exc_line or "Test failure",
                "details": details.strip()[-400:],
            })

        total = passed + failed + errors + skipped
        return {
            "total": total,
            "passed": passed,
            "failed": failed,
            "errors": errors,
            "skipped": skipped,
            "duration": duration,
            "failures": failures,
        }

    def _parse_generic_test_output(self, output: str) -> Dict[str, Any]:
        """Generic parser for non-pytest output."""
        passed = 1 if "ok" in output.lower() and "fail" not in output.lower() else 0
        failed = 1 if "failed" in output.lower() or "error" in output.lower() else 0
        return {
            "total": passed + failed,
            "passed": passed,
            "failed": failed,
            "errors": 0,
            "skipped": 0,
            "duration": "N/A",
            "failures": [],
        }

    # -------------------------------------------------------------------------
    # 3. Stack Trace & Code Error Diagnosis
    # -------------------------------------------------------------------------
    def diagnose_error(
        self,
        error_text: str,
        context_code: Optional[str] = None,
        file_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Analyze a compiler error, exception, or traceback and isolate root cause and fix.
        """
        if not error_text:
            return {"diagnosed": False, "error": "No error text provided."}

        cleaned = error_text.strip()

        # 1. Detect Python Exception (e.g., NameError, KeyError, TypeError, FileNotFoundError)
        py_exc_match = re.search(r"([A-Za-z]+Error|[A-Za-z]+Exception):\s*(.*)", cleaned)
        exc_type = py_exc_match.group(1) if py_exc_match else "RuntimeError"
        exc_msg = py_exc_match.group(2).strip() if py_exc_match else cleaned.splitlines()[-1]

        # 2. Extract affected file and line number
        file_match = re.findall(r'File "(.*?)", line (\d+)(?:, in (.*))?', cleaned)
        affected_file = file_path or ""
        affected_line = 0
        affected_func = ""

        if file_match:
            # Pick the last traceback frame (closest to site of error)
            last_frame = file_match[-1]
            affected_file = last_frame[0]
            affected_line = int(last_frame[1])
            affected_func = last_frame[2] if len(last_frame) > 2 else ""

        # 3. Determine Root Cause & Fix Recommendation
        root_cause, recommendation = self._generate_recommendation(exc_type, exc_msg, affected_file, affected_line)

        # 4. Spoken summary
        if affected_line > 0:
            file_base = pathlib.Path(affected_file).name
            speech = f"{exc_type} detected on line {affected_line} of {file_base}. {root_cause}"
        else:
            speech = f"{exc_type} diagnosed: {root_cause}"

        return {
            "diagnosed": True,
            "error_type": exc_type,
            "error_message": exc_msg,
            "file": affected_file,
            "line": affected_line,
            "function": affected_func,
            "root_cause": root_cause,
            "recommendation": recommendation,
            "speech_summary": speech,
        }

    def _generate_recommendation(self, exc_type: str, msg: str, file_path: str, line_no: int) -> tuple[str, str]:
        """Provide domain-specific debugging insights and actionable remediation."""
        t = exc_type.lower()

        if "nameerror" in t:
            var_match = re.search(r"name '(.*?)' is not defined", msg)
            var_name = var_match.group(1) if var_match else "variable"
            return (
                f"The symbol '{var_name}' is referenced before declaration or missing an import.",
                f"Import '{var_name}' from its source module or ensure it is initialized prior to line {line_no}."
            )
        elif "importerror" in t or "modulenotfounderror" in t:
            mod_match = re.search(r"No module named '(.*?)'|cannot import name '(.*?)'", msg)
            mod_name = (mod_match.group(1) or mod_match.group(2)) if mod_match else "module"
            return (
                f"Module or symbol '{mod_name}' cannot be resolved in current virtual environment.",
                f"Verify the virtual environment is activated and install via: pip install {mod_name}."
            )
        elif "keyerror" in t:
            return (
                f"The dictionary key {msg} does not exist in the accessed object.",
                "Use dict.get(key, default) or verify the presence of the key with 'if key in dict:' before indexing."
            )
        elif "typeerror" in t:
            return (
                f"Invalid data type or signature mismatch: {msg}",
                "Check the function arguments or verify variable types using isinstance() before invocation."
            )
        elif "attributeerror" in t:
            return (
                f"Object has no attribute: {msg}",
                "Verify the object is initialized and not None before accessing properties."
            )
        elif "indexerror" in t:
            return (
                "Sequence index is out of bounds.",
                "Check the length of the list using len() before accessing by index."
            )
        elif "filenotfounderror" in t:
            return (
                f"Target file or path could not be located: {msg}",
                "Verify the relative file path and ensure os.path.exists() check is performed before opening."
            )
        elif "assertionerror" in t:
            return (
                f"Assertion condition failed during test execution: {msg or 'Expected condition not met'}",
                "Inspect the test assertion against actual function return value."
            )
        else:
            return (
                f"Runtime exception encountered: {msg}",
                "Wrap the offending call in a try/except block or check input validation."
            )


# Global singleton instance
_GLOBAL_CODING_ENGINE = CodingEngine()


def get_coding_engine() -> CodingEngine:
    """Access the global CodingEngine instance."""
    return _GLOBAL_CODING_ENGINE
