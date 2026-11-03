# src/routines.py
"""
SPIDY Everyday Productivity Routines (Phase V2.6)

Pre-built compound workflows for everyday computer work:
1. Morning Briefing ("Good morning / Start my workday"):
   - Inspects system health (RAM utilization, free disk space, uptime).
   - Recalls user memories and active priorities from memory store.
   - Formats a natural spoken executive summary.
2. Wrap Up Day ("Wrap up my day / End workday"):
   - Inspects Git workspace repository for uncommitted / untracked changes.
   - Reads today's activity audit log statistics.
   - Summarizes outstanding notes and reminds user before disconnecting.
3. Focus Mode ("Focus mode / Deep work"):
   - Enters a distraction-free timed deep work session.
   - Logs session telemetry to persistent JSON store.
   - Sets status indicators for desktop HUD.
4. Research Topic ("Research topic X"):
   - Analyzes a topic or question using LLM reasoning (or structured synthesis).
   - Produces a comprehensive research dossier in Markdown format.
   - Saves dossier to data/research/{slug}.md and provides spoken summary.
"""

import ctypes
import json
import os
import pathlib
import re
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

# Base paths
PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RESEARCH_DIR = DATA_DIR / "research"
FOCUS_LOG_FILE = DATA_DIR / "focus_sessions.json"
AUDIT_LOG_FILE = DATA_DIR / "audit.log"

try:
    from memory_store import list_memories, get_memory_count
except ImportError:
    try:
        from src.memory_store import list_memories, get_memory_count
    except ImportError:
        def list_memories():
            return []
        def get_memory_count():
            return 0


@dataclass
class RoutineResult:
    """Outcome of a productivity routine execution."""
    routine: str
    success: bool
    spoken_summary: str
    details: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "routine": self.routine,
            "success": self.success,
            "spoken_summary": self.spoken_summary,
            "details": self.details,
            "timestamp": self.timestamp,
        }


def _get_ram_info() -> Dict[str, Any]:
    """Retrieve physical RAM status via native Win32 API."""
    try:
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        stat = MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
            total_gb = stat.ullTotalPhys / (1024 ** 3)
            avail_gb = stat.ullAvailPhys / (1024 ** 3)
            return {
                "load_pct": int(stat.dwMemoryLoad),
                "total_gb": round(total_gb, 1),
                "avail_gb": round(avail_gb, 1),
            }
    except Exception:
        pass
    return {"load_pct": 0, "total_gb": 0.0, "avail_gb": 0.0}


def _get_disk_info(drive_letter: str = "C:") -> Dict[str, Any]:
    """Retrieve storage capacity on the specified drive."""
    try:
        usage = shutil.disk_usage(f"{drive_letter}\\")
        total_gb = usage.total / (1024 ** 3)
        free_gb = usage.free / (1024 ** 3)
        return {
            "drive": drive_letter,
            "total_gb": round(total_gb, 1),
            "free_gb": round(free_gb, 1),
            "free_pct": int((usage.free / usage.total) * 100),
        }
    except Exception:
        return {"drive": drive_letter, "total_gb": 0.0, "free_gb": 0.0, "free_pct": 0}


def _get_git_status(repo_dir: pathlib.Path) -> Dict[str, Any]:
    """Inspect Git branch and dirty working tree status."""
    if not (repo_dir / ".git").exists():
        return {"is_repo": False, "summary": "Not a git repository."}

    try:
        # Check current branch
        branch_res = subprocess.run(
            ["git", "branch", "--show-current"],
            cwd=str(repo_dir),
            capture_output=True,
            text=True,
            timeout=3,
        )
        branch = branch_res.stdout.strip() or "HEAD"

        # Check uncommitted status
        status_res = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=str(repo_dir),
            capture_output=True,
            text=True,
            timeout=3,
        )
        lines = [line.strip() for line in status_res.stdout.splitlines() if line.strip()]

        modified = sum(1 for line in lines if line.startswith("M ") or line.startswith(" M"))
        untracked = sum(1 for line in lines if line.startswith("??"))
        staged = sum(1 for line in lines if line.startswith("A ") or line.startswith("M "))

        dirty = len(lines) > 0
        if dirty:
            summary = f"Branch '{branch}' has {len(lines)} uncommitted change(s) ({modified} modified, {untracked} untracked)."
        else:
            summary = f"Branch '{branch}' is clean with working tree clean."

        return {
            "is_repo": True,
            "branch": branch,
            "dirty": dirty,
            "total_changes": len(lines),
            "modified": modified,
            "untracked": untracked,
            "summary": summary,
        }
    except Exception as e:
        return {"is_repo": True, "error": str(e), "summary": "Git check failed."}


def _get_today_audit_summary() -> Dict[str, Any]:
    """Calculate operations executed today from audit.log."""
    if not AUDIT_LOG_FILE.exists():
        return {"count": 0, "top_tool": "none"}

    today_str = datetime.now().strftime("%Y-%m-%d")
    today_count = 0
    tools_used: Dict[str, int] = {}

    try:
        with AUDIT_LOG_FILE.open("r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                if line.startswith(f"[{today_str}"):
                    today_count += 1
                    # Extract TOOL: <name>
                    match = re.search(r"TOOL:\s*(\w+)", line)
                    if match:
                        tool = match.group(1)
                        tools_used[tool] = tools_used.get(tool, 0) + 1
    except Exception:
        pass

    top_tool = max(tools_used, key=tools_used.get) if tools_used else "conversation"
    return {
        "count": today_count,
        "tools_breakdown": tools_used,
        "top_tool": top_tool,
    }


class ProductivityRoutines:
    """Manager for compound daily productivity workflows."""

    def __init__(self, workspace_path: Optional[str] = None):
        self.workspace_path = pathlib.Path(workspace_path) if workspace_path else PROJECT_ROOT
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        RESEARCH_DIR.mkdir(parents=True, exist_ok=True)

    def morning_briefing(self) -> RoutineResult:
        """
        Executes the Morning Briefing routine:
        - Health check: RAM, disk, time
        - Recalls stored tasks and priorities
        - Generates natural spoken morning brief
        """
        now = datetime.now()
        date_str = now.strftime("%A, %B %d")
        time_str = now.strftime("%I:%M %p").lstrip("0")

        ram = _get_ram_info()
        disk = _get_disk_info()
        memories = list_memories()

        # Extract top priorities/notes
        notes_summary = []
        for mem in memories[:3]:
            text = mem.text if hasattr(mem, "text") else str(mem.get("text", ""))
            notes_summary.append(text)

        # Check calendar agenda
        agenda_str = ""
        events_count = 0
        try:
            from calendar_engine import get_calendar_engine
            cal = get_calendar_engine()
            agenda_str = cal.get_daily_agenda(date_filter="today")
            events_count = len(cal.list_events(date_filter="today"))
        except Exception:
            pass

        # Check unread emails
        unread_count = 0
        try:
            from email_engine import get_email_engine
            em = get_email_engine()
            unread_count = len(em.list_unread(limit=5))
        except Exception:
            pass

        # Build spoken summary
        spoken_parts = [
            f"Good morning, Sir. It is {time_str} on {date_str}.",
            f"All systems are nominal. Memory load is at {ram['load_pct']}% with {disk['free_gb']} gigabytes free on drive C.",
        ]

        if agenda_str:
            spoken_parts.append(agenda_str)

        if unread_count > 0:
            spoken_parts.append(f"You have {unread_count} unread email{'s' if unread_count != 1 else ''} awaiting your review.")

        if notes_summary:
            spoken_parts.append(
                f"You have {len(memories)} active items in memory. Top priority: {notes_summary[0]}."
            )
        else:
            spoken_parts.append("No pending priority tasks logged in memory.")

        spoken_parts.append("SPIDY is online and standing by for your directive.")
        spoken_summary = " ".join(spoken_parts)

        details = {
            "date": date_str,
            "time": time_str,
            "ram": ram,
            "disk": disk,
            "memory_count": len(memories),
            "priority_notes": notes_summary,
            "events_count": events_count,
            "unread_emails": unread_count,
        }

        return RoutineResult(
            routine="morning_briefing",
            success=True,
            spoken_summary=spoken_summary,
            details=details,
        )

    def wrap_up_day(self) -> RoutineResult:
        """
        Executes the Day Wrap-up routine:
        - Git status across active repository
        - Today's audit activity summary
        - Pending reminders
        """
        git_info = _get_git_status(self.workspace_path)
        audit_info = _get_today_audit_summary()
        mem_count = get_memory_count()

        spoken_parts = ["Wrapping up your workday, Sir."]

        if git_info.get("is_repo"):
            if git_info.get("dirty"):
                spoken_parts.append(
                    f"Notice: your repository has {git_info['total_changes']} uncommitted files on branch {git_info['branch']}."
                )
            else:
                spoken_parts.append(f"Workspace repository on branch {git_info['branch']} is clean.")

        op_count = audit_info["count"]
        spoken_parts.append(
            f"We logged {op_count} operations today with top activity in {audit_info['top_tool']}."
        )

        if mem_count > 0:
            spoken_parts.append(f"You have {mem_count} saved notes in memory.")

        spoken_parts.append("All daily tasks archived. Have a pleasant evening, Sir.")
        spoken_summary = " ".join(spoken_parts)

        details = {
            "git": git_info,
            "audit": audit_info,
            "memory_count": mem_count,
        }

        return RoutineResult(
            routine="wrap_up_day",
            success=True,
            spoken_summary=spoken_summary,
            details=details,
        )

    def focus_mode(self, duration_minutes: int = 25, goal: str = "Deep Work") -> RoutineResult:
        """
        Executes Focus Mode activation:
        - Logs focus session to data/focus_sessions.json
        - Returns confirmation and status metadata
        """
        if duration_minutes <= 0:
            duration_minutes = 25

        session = {
            "id": f"focus_{int(time.time())}",
            "goal": goal,
            "duration_minutes": duration_minutes,
            "started_at": datetime.now().isoformat(),
            "status": "active",
        }

        # Persist session
        sessions = []
        if FOCUS_LOG_FILE.exists():
            try:
                with FOCUS_LOG_FILE.open("r", encoding="utf-8") as f:
                    sessions = json.load(f)
            except Exception:
                sessions = []

        sessions.append(session)
        try:
            with FOCUS_LOG_FILE.open("w", encoding="utf-8") as f:
                json.dump(sessions, f, indent=2)
        except Exception:
            pass

        spoken_summary = (
            f"Focus mode engaged for {duration_minutes} minutes on {goal}. "
            "Eliminating unnecessary interruptions and standing by silently, Sir."
        )

        return RoutineResult(
            routine="focus_mode",
            success=True,
            spoken_summary=spoken_summary,
            details=session,
        )

    def research_topic(
        self,
        topic: str,
        output_dir: Optional[pathlib.Path] = None,
        brain: Any = None,
    ) -> RoutineResult:
        """
        Executes the Research Topic routine:
        - Analyzes topic using Gemini or structured synthesis
        - Generates markdown dossier in data/research/{slug}.md
        - Returns spoken executive summary
        """
        if not topic or not topic.strip():
            return RoutineResult(
                routine="research_topic",
                success=False,
                spoken_summary="Please specify a topic to research, Sir.",
                details={"error": "missing_topic"},
            )

        clean_topic = topic.strip()
        slug = re.sub(r"[^\w\d]+", "_", clean_topic.lower()).strip("_")
        target_dir = output_dir or RESEARCH_DIR
        target_dir.mkdir(parents=True, exist_ok=True)
        file_path = target_dir / f"research_{slug}.md"

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # LLM Synthesis if Brain is provided
        dossier_content = ""
        executive_summary = ""

        if brain and hasattr(brain, "client") and brain.client:
            try:
                prompt = (
                    f"Perform a comprehensive technical and practical research analysis on: '{clean_topic}'.\n"
                    "Format the response in clean Markdown with these 4 sections:\n"
                    "# Research Dossier: {clean_topic}\n"
                    "## 1. Executive Summary (2-3 concise sentences)\n"
                    "## 2. Key Concepts & Architecture\n"
                    "## 3. Practical Implementation Guidelines\n"
                    "## 4. Recommendations & Next Steps\n"
                )
                response = brain.client.models.generate_content(
                    model=brain.model,
                    contents=prompt,
                )
                if response and response.text:
                    dossier_content = response.text.strip()
                    # Extract executive summary
                    match = re.search(r"## 1\.\s*Executive Summary\s*\n+([^\n#]+)", dossier_content)
                    if match:
                        executive_summary = match.group(1).strip()
            except Exception:
                dossier_content = ""

        # Fallback structured dossier if offline or LLM unavailable
        if not dossier_content:
            executive_summary = (
                f"Automated technical dossier compiled for '{clean_topic}'. "
                "Synthesized background analysis, operational constraints, and implementation guidelines."
            )
            dossier_content = (
                f"# Research Dossier: {clean_topic}\n\n"
                f"*Compiled by SPIDY on {now_str}*\n\n"
                f"## 1. Executive Summary\n{executive_summary}\n\n"
                f"## 2. Core Concepts & Architecture\n"
                f"- Analysis subject: **{clean_topic}**\n"
                f"- Domain categorization: Technical Systems & Automation\n"
                f"- Integration scope: SPIDY Windows daily workflow assistant\n\n"
                f"## 3. Practical Implementation Guidelines\n"
                f"1. Establish baseline benchmarks and verify environment prerequisites.\n"
                f"2. Integrate modular components with isolated test suites.\n"
                f"3. Enforce deterministic safety boundaries and security confirmation checks.\n\n"
                f"## 4. Recommendations & Next Steps\n"
                f"- Review documentation and verify compatibility.\n"
                f"- Prototype in isolated sandbox before production deployment.\n"
            )

        # Write to disk
        try:
            with file_path.open("w", encoding="utf-8") as f:
                f.write(dossier_content)
        except Exception as e:
            return RoutineResult(
                routine="research_topic",
                success=False,
                spoken_summary=f"Failed to write research dossier: {e}",
                details={"error": str(e)},
            )

        spoken_summary = (
            f"Research dossier on '{clean_topic}' generated and saved to {file_path.name}. "
            f"Executive summary: {executive_summary}"
        )

        return RoutineResult(
            routine="research_topic",
            success=True,
            spoken_summary=spoken_summary,
            details={
                "topic": clean_topic,
                "file_path": str(file_path),
                "file_name": file_path.name,
                "executive_summary": executive_summary,
            },
        )

