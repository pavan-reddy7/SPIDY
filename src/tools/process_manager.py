# src/tools/process_manager.py
"""
Tool: Process & Task Manager (Phase V3.8 - Jarvis Suite)

Inspects running system processes, top CPU/RAM hogs, and terminates tasks cleanly.
Protected against terminating critical Windows system services or SPIDY itself.
"""

import os
import sys
from typing import Any

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False

CRITICAL_SYSTEM_PROCESSES = {
    "system", "system idle process", "registry", "smss.exe", "csrss.exe",
    "wininit.exe", "services.exe", "lsass.exe", "svchost.exe", "winlogon.exe",
    "dwm.exe", "fontdrvhost.exe", "memory compression"
}


def get_top_processes(sort_by: str = "memory", count: int = 5) -> list[dict[str, Any]]:
    """Return top resource-consuming processes sorted by 'memory' or 'cpu'."""
    if not PSUTIL_AVAILABLE:
        return []

    procs = []
    current_pid = os.getpid()

    for p in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info']):
        try:
            info = p.info
            pid = info.get('pid')
            name = info.get('name') or "Unknown"
            if pid == current_pid or pid == 0:
                continue

            mem_bytes = info['memory_info'].rss if info.get('memory_info') else 0
            mem_mb = round(mem_bytes / (1024 * 1024), 1)
            cpu_pct = round(info.get('cpu_percent') or 0.0, 1)

            procs.append({
                "pid": pid,
                "name": name,
                "cpu_percent": cpu_pct,
                "memory_mb": mem_mb,
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    if sort_by.lower() in ("cpu", "processor"):
        procs.sort(key=lambda x: x["cpu_percent"], reverse=True)
    else:
        procs.sort(key=lambda x: x["memory_mb"], reverse=True)

    return procs[:count]


def kill_target_process(target: str) -> tuple[bool, str, int]:
    """
    Terminate a process by name or PID.
    Returns (success, message, count_killed).
    """
    if not PSUTIL_AVAILABLE:
        return False, "psutil is not installed to terminate processes.", 0

    target_str = str(target).strip()
    if not target_str:
        return False, "No process name or PID specified to terminate.", 0

    current_pid = os.getpid()
    target_lower = target_str.lower()

    # Block killing system critical processes or SPIDY
    if target_lower in CRITICAL_SYSTEM_PROCESSES:
        return False, f"Refusing to terminate critical system process '{target_str}'.", 0

    killed_count = 0
    errors = []

    # Case 1: Numeric PID
    if target_str.isdigit():
        pid = int(target_str)
        if pid == current_pid:
            return False, "Refusing to terminate SPIDY's own process.", 0
        try:
            p = psutil.Process(pid)
            p_name = p.name()
            if p_name.lower() in CRITICAL_SYSTEM_PROCESSES:
                return False, f"Refusing to terminate critical process {p_name} (PID {pid}).", 0
            p.terminate()
            try:
                p.wait(timeout=2)
            except psutil.TimeoutExpired:
                p.kill()
            return True, f"Terminated process '{p_name}' (PID: {pid}).", 1
        except psutil.NoSuchProcess:
            return False, f"No process found with PID {pid}.", 0
        except psutil.AccessDenied:
            return False, f"Access denied when trying to terminate PID {pid}.", 0
        except Exception as e:
            return False, f"Error terminating PID {pid}: {e}", 0

    # Case 2: Process Name (e.g. 'notepad', 'chrome.exe', 'discord')
    if not target_lower.endswith(".exe"):
        search_target = target_lower + ".exe"
    else:
        search_target = target_lower

    for p in psutil.process_iter(['pid', 'name']):
        try:
            p_name = (p.info.get('name') or "").lower()
            if p_name == search_target or p_name == target_lower or target_lower in p_name:
                pid = p.info.get('pid')
                if pid == current_pid:
                    continue
                if p_name in CRITICAL_SYSTEM_PROCESSES:
                    continue
                p.terminate()
                killed_count += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        except Exception as e:
            errors.append(str(e))

    if killed_count > 0:
        return True, f"Terminated {killed_count} instance{'s' if killed_count != 1 else ''} of '{target_str}'.", killed_count
    elif errors:
        return False, f"Failed to terminate '{target_str}': {', '.join(errors[:2])}", 0
    else:
        return False, f"No running processes found matching '{target_str}'.", 0


class ProcessManagerTool(Tool):
    """Inspect and manage Windows running processes, top CPU/RAM hogs, and terminate tasks."""

    @property
    def name(self) -> str:
        return "process_manager"

    @property
    def description(self) -> str:
        return (
            "Inspect running system tasks and terminate processes. "
            "Actions: 'top_ram', 'top_cpu', 'list', 'kill'. "
            "Examples: 'what is using the most RAM?', 'top CPU processes', 'kill process notepad', 'end task chrome'."
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "process manager",
            "task manager",
            "running processes",
            "top processes",
            "what is using ram",
            "what is using memory",
            "what is using cpu",
            "cpu hogs",
            "ram hogs",
            "kill process",
            "end task",
            "terminate process",
            "close process",
            "close app",
            "kill task",
        ]

    def execute(self, **params) -> ToolResult:
        if not PSUTIL_AVAILABLE:
            return ToolResult(success=False, message="psutil is not installed.")

        action = (params.get("action") or "").lower().strip()
        target = (params.get("target") or params.get("process") or "").strip()
        raw_cmd = (params.get("command") or params.get("_keyword") or "").lower()

        # Deduce action if not provided
        if not action:
            if any(k in raw_cmd for k in ("kill", "end", "terminate", "close", "stop")):
                action = "kill"
            elif any(k in raw_cmd for k in ("cpu", "processor")):
                action = "top_cpu"
            elif any(k in raw_cmd for k in ("ram", "mem", "memory")):
                action = "top_ram"
            else:
                action = "list"

        if action in ("kill", "end_task", "terminate", "stop"):
            if not target:
                # Try to extract target from raw command if missing
                for trigger in ["kill process", "kill task", "end task", "terminate process", "close process", "kill", "close"]:
                    if trigger in raw_cmd:
                        target = raw_cmd.split(trigger, 1)[1].strip()
                        break
            if not target:
                return ToolResult(success=False, message="Please specify the application or process name to terminate.")

            success, msg, count = kill_target_process(target)
            return ToolResult(
                success=success,
                message=msg,
                data={"target": target, "killed_count": count}
            )

        elif action in ("top_cpu", "cpu"):
            procs = get_top_processes(sort_by="cpu", count=5)
            if not procs:
                return ToolResult(success=True, message="No significant CPU-consuming processes detected.")
            summary_lines = [f"• {p['name']} (PID: {p['pid']}): {p['cpu_percent']}% CPU | {p['memory_mb']} MB RAM" for p in procs]
            msg = "Top CPU-consuming processes:\n" + "\n".join(summary_lines)
            return ToolResult(success=True, message=msg, data={"processes": procs, "sort_by": "cpu"})

        elif action in ("top_ram", "top_memory", "memory", "ram"):
            procs = get_top_processes(sort_by="memory", count=5)
            if not procs:
                return ToolResult(success=True, message="No significant RAM-consuming processes detected.")
            summary_lines = [f"• {p['name']} (PID: {p['pid']}): {p['memory_mb']} MB RAM | {p['cpu_percent']}% CPU" for p in procs]
            msg = "Top memory-consuming processes:\n" + "\n".join(summary_lines)
            return ToolResult(success=True, message=msg, data={"processes": procs, "sort_by": "memory"})

        else: # general overview / list
            ram_procs = get_top_processes(sort_by="memory", count=5)
            summary_lines = [f"• {p['name']}: {p['memory_mb']} MB RAM" for p in ram_procs]
            total_procs = len(list(psutil.process_iter()))
            msg = f"System currently running {total_procs} processes. Top consumers:\n" + "\n".join(summary_lines)
            return ToolResult(success=True, message=msg, data={"total_processes": total_procs, "top_ram": ram_procs})

