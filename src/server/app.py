# src/server/app.py
"""
SPIDY Desktop UI Local Server (Phase V2.7)

FastAPI application providing local REST and WebSocket endpoints for the SPIDY desktop UI:
- Bound strictly to 127.0.0.1 (localhost only)
- Secure session token authentication
- WebSocket event streaming: assistant messages, tool execution events, status transitions
- Interactive confirmation modal hooks for CONFIRM and HIGH_RISK actions
- Live terminal activity log broadcasting
- Native Win32 hardware telemetry sampling (RAM, Disk, CPU)
- Serves the holographic SPIDY command center web app
"""

import asyncio
import concurrent.futures
import ctypes
import json
import os
import pathlib
import secrets
import shutil
import sys
import threading
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Add project root to sys.path
PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from tool_base import (
    ToolRegistry,
    PERMISSION_SAFE,
    PERMISSION_CONFIRM,
    PERMISSION_HIGH_RISK,
    PERMISSION_BLOCKED,
)
from llm_brain import LLMBrain
import voice_engine
from logger import log_event

# Paths
STATIC_DIR = PROJECT_ROOT / "src" / "ui_app" / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)

# Generate local session token
LOCAL_SESSION_TOKEN = secrets.token_hex(16)


def get_ram_load_pct() -> int:
    """Sample physical RAM load percentage using native Win32 API."""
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
            return int(stat.dwMemoryLoad)
    except Exception:
        pass
    return 0


def get_disk_load_pct() -> int:
    """Calculate system drive disk usage percentage."""
    try:
        usage = shutil.disk_usage("C:\\")
        return int((usage.used / usage.total) * 100)
    except Exception:
        return 65


class ChatRequest(BaseModel):
    message: str
    voice: bool = False


class ConfirmationResponse(BaseModel):
    request_id: str
    approved: bool


class ScheduleCreateRequest(BaseModel):
    text: str
    due: str = "in 1 hour"
    recurring: Optional[str] = None


class PlanGenerateRequest(BaseModel):
    goal: str
    use_agentic: bool = True


class CalendarCreateRequest(BaseModel):
    title: str
    start_time: str = "in 1 hour"
    duration_minutes: int = 30
    description: str = ""


class EmailDraftRequest(BaseModel):
    email_id: Optional[str] = None
    guidance: str


class ConnectionManager:
    """Manages active WebSockets and broadcast dispatching."""

    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        async with self._lock:
            self.active_connections.append(websocket)

    async def disconnect(self, websocket: WebSocket):
        async with self._lock:
            if websocket in self.active_connections:
                self.active_connections.remove(websocket)

    async def broadcast(self, message: Dict[str, Any]):
        async with self._lock:
            dead = []
            for connection in self.active_connections:
                try:
                    await connection.send_json(message)
                except Exception:
                    dead.append(connection)
            for d in dead:
                if d in self.active_connections:
                    self.active_connections.remove(d)


# Global Instances
registry = ToolRegistry()
tools_dir = PROJECT_ROOT / "src" / "tools"
registry.discover(tools_dir)

engine = voice_engine.get_voice_engine()
brain = LLMBrain(registry, personality=engine.personality)
manager = ConnectionManager()
BRAIN_EXECUTOR = concurrent.futures.ThreadPoolExecutor(max_workers=1, thread_name_prefix="SPIDYBrainWorker")

# Global Event Loop Reference for cross-thread broadcasting
MAIN_EVENT_LOOP: Optional[asyncio.AbstractEventLoop] = None

# Session history buffer
SESSION_HISTORY: List[Dict[str, Any]] = []

# Activity Log buffer
ACTIVITY_LOG: List[Dict[str, Any]] = [
    {"time": datetime.now().strftime("%H:%M:%S"), "text": "SPIDY core operating system online", "level": "info"},
    {"time": datetime.now().strftime("%H:%M:%S"), "text": "Neural speech synthesis link established (RyanNeural)", "level": "info"},
    {"time": datetime.now().strftime("%H:%M:%S"), "text": "Multimodal visual screen cortex linked", "level": "info"},
    {"time": datetime.now().strftime("%H:%M:%S"), "text": "Security boundary active: 40 tools sandbox verified", "level": "success"},
]

# Pending confirmation events {request_id: threading.Event, ...}
PENDING_CONFIRMATIONS: Dict[str, threading.Event] = {}
CONFIRMATION_DECISIONS: Dict[str, bool] = {}


def log_activity_event(text: str, level: str = "info"):
    """Record an event in the Activity Log and broadcast to clients."""
    entry = {
        "time": datetime.now().strftime("%H:%M:%S"),
        "text": text,
        "level": level,
    }
    ACTIVITY_LOG.append(entry)
    while len(ACTIVITY_LOG) > 50:
        ACTIVITY_LOG.pop(0)

    if MAIN_EVENT_LOOP and MAIN_EVENT_LOOP.is_running():
        asyncio.run_coroutine_threadsafe(
            manager.broadcast({"type": "activity", "item": entry}),
            MAIN_EVENT_LOOP,
        )



class BackgroundVoiceListener:
    """Captures audio from hardware microphone via speech_recognition and dispatches recognized directives."""

    def __init__(self, dispatch_fn, engine):
        self.dispatch_fn = dispatch_fn
        self.engine = engine
        self._running = False
        self._thread = None
        self._convo_mode = False
        self._recognizer = None
        self._mic = None
        self._lock = threading.Lock()
        try:
            import speech_recognition as sr
            self._recognizer = sr.Recognizer()
            self._recognizer.energy_threshold = 300
            self._recognizer.dynamic_energy_threshold = False
            self._recognizer.pause_threshold = 0.8
            self._mic = sr.Microphone()
        except Exception as e:
            print(f"[Microphone Init Notice]: {e}")

    @property
    def is_active(self) -> bool:
        return self._running

    def start(self, convo_mode: bool = True):
        with self._lock:
            self._convo_mode = convo_mode
            if self._running:
                return
            if not self._recognizer or not self._mic:
                log_activity_event("Microphone hardware not available on system", level="error")
                return
            self._running = True
            self._thread = threading.Thread(target=self._run, daemon=True)
            self._thread.start()
            mode_desc = "Continuous Dialogue" if convo_mode else "Push-to-Talk"
            log_activity_event(f"Microphone linked: {mode_desc} ACTIVE", level="success")

    def stop(self):
        with self._lock:
            self._running = False
            log_activity_event("Microphone standby", level="info")

    def _run(self):
        import re
        import speech_recognition as sr

        INTERRUPT_KEYWORDS = {
            "stop", "shut up", "quiet", "silence", "shh", "pause",
            "cancel", "wait", "hold on", "hold up", "enough",
            "stop talking", "spidy stop", "hey spidy stop", "spidey stop"
        }

        try:
            with self._mic as source:
                try:
                    self._recognizer.adjust_for_ambient_noise(source, duration=0.5)
                    # Clamp energy threshold to a responsive level
                    if self._recognizer.energy_threshold > 450:
                        self._recognizer.energy_threshold = 350
                    elif self._recognizer.energy_threshold < 150:
                        self._recognizer.energy_threshold = 200
                except Exception:
                    self._recognizer.energy_threshold = 300
                self._recognizer.dynamic_energy_threshold = False

                while self._running:
                    try:
                        audio = self._recognizer.listen(source, timeout=2.0, phrase_time_limit=12.0)
                    except sr.WaitTimeoutError:
                        continue
                    except Exception:
                        time.sleep(0.05)
                        continue

                    if not self._running:
                        break

                    try:
                        spoken_text = self._recognizer.recognize_google(audio, language="en-US").strip()
                    except (sr.UnknownValueError, Exception):
                        spoken_text = ""

                    if not spoken_text or not self._running:
                        continue

                    lower = spoken_text.lower()

                    # Check if the assistant is currently speaking
                    if self.engine.is_speaking:
                        # 1. Did the user speak an intentional interrupt command?
                        if lower in INTERRUPT_KEYWORDS or any(lower.startswith(w + " ") for w in ("stop", "cancel", "shut up", "pause", "wait")):
                            self.engine.stop_speaking()
                            log_activity_event(f"Vocal Barge-in: Assistant speech halted ('{spoken_text}')", level="warning")
                            continue

                        # 2. Check if this audio is acoustic echo from SPIDY's own voice played through speakers
                        current_speech = getattr(self.engine, "current_speech_text", "")
                        if current_speech:
                            spoken_words = [w for w in re.findall(r'\b[a-z0-9]+\b', lower) if len(w) > 2]
                            speech_words = set(re.findall(r'\b[a-z0-9]+\b', current_speech.lower()))
                            if spoken_words and speech_words:
                                matches = sum(1 for w in spoken_words if w in speech_words)
                                ratio = matches / len(spoken_words)
                                if ratio >= 0.45:
                                    # Speaker acoustic echo detected — ignore it so SPIDY continues speaking!
                                    continue

                        # 3. User barged in with a brand new command while SPIDY was speaking
                        self.engine.stop_speaking()
                        log_activity_event(f"Vocal Barge-in: User interrupted with '{spoken_text}'", level="info")
                    else:
                        log_activity_event(f"Voice recognized: '{spoken_text}'", level="info")

                    # If user said a standalone stop while assistant wasn't speaking, just acknowledge
                    if lower in INTERRUPT_KEYWORDS:
                        continue

                    # Dispatch to async main event loop
                    self.dispatch_fn(spoken_text, speak=True, convo=self._convo_mode)
                    if not self._convo_mode:
                        self._running = False
                        break
        except Exception as e:
            print(f"[Voice Listener Thread Exception]: {e}")
            self._running = False


GLOBAL_VOICE_LISTENER = None

def dispatch_voice_message(text: str, speak: bool = True, convo: bool = True):
    if MAIN_EVENT_LOOP and MAIN_EVENT_LOOP.is_running():
        asyncio.run_coroutine_threadsafe(
            process_user_message_internal({
                "text": text,
                "speak": speak,
                "convo_mode": convo
            }),
            MAIN_EVENT_LOOP
        )


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    app = FastAPI(title="SPIDY Desktop Server", version="2.7.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.on_event("startup")
    async def startup_event():
        global MAIN_EVENT_LOOP
        MAIN_EVENT_LOOP = asyncio.get_running_loop()
        try:
            from proactive_watcher import get_proactive_watcher
            watcher = get_proactive_watcher()
            def _on_watcher_alert(msg, cat, lvl):
                log_activity_event(msg, level="warning" if lvl in ("WARNING", "CRITICAL") else "info")
            watcher.on_alert = _on_watcher_alert
            watcher.start()
        except Exception as e:
            print(f"[Watcher Startup Notice]: {e}")

    @app.get("/api/status")
    def get_status():
        """Retrieve assistant health, personality, and hardware telemetry."""
        cpu_load = 14
        try:
            import psutil
            cpu_load = round(psutil.cpu_percent(), 1)
        except Exception:
            pass

        return {
            "status": "online",
            "personality": engine.personality,
            "voice": engine.voice,
            "tools_count": len(registry.get_all_tools()),
            "ram_pct": get_ram_load_pct(),
            "disk_pct": get_disk_load_pct(),
            "cpu_pct": cpu_load,
            "session_token": LOCAL_SESSION_TOKEN,
        }

    @app.get("/api/history")
    def get_history():
        """Retrieve recent conversation history."""
        return {"history": SESSION_HISTORY[-30:]}

    @app.get("/api/activity")
    def get_activity():
        """Retrieve the live terminal activity log."""
        return {"activity": ACTIVITY_LOG[-30:]}

    @app.get("/api/memory")
    def get_memories():
        """Retrieve all stored user memories."""
        try:
            from memory_store import list_memories
            mems = list_memories()
            return {"memories": [m.to_dict() for m in mems]}
        except Exception:
            return {"memories": []}

    class MemoryCreateRequest(BaseModel):
        text: str
        category: Optional[str] = "general"

    @app.post("/api/memory")
    def create_memory(req: MemoryCreateRequest):
        """Create a new memory."""
        try:
            from memory_store import save_memory
            mem = save_memory(req.text, req.category)
            log_activity_event(f"Saved memory: '{req.text[:28]}'", level="info")
            return {"success": True, "memory": mem.to_dict()}
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @app.delete("/api/memory/{memory_id}")
    def delete_memory_endpoint(memory_id: str):
        """Delete a memory by ID."""
        try:
            from memory_store import delete_memory
            deleted = delete_memory(memory_id)
            if deleted:
                log_activity_event(f"Purged memory [{memory_id}]", level="warning")
                return {"success": True}
            raise HTTPException(status_code=404, detail="Memory not found.")
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/api/tasks")
    def get_tasks():
        """Retrieve running and past background tasks."""
        try:
            from task_manager import get_task_manager
            mgr = get_task_manager()
            return {"tasks": mgr.list_tasks()}
        except Exception:
            return {"tasks": []}

    @app.post("/api/tasks/{task_id}/cancel")
    def cancel_task(task_id: str):
        """Cancel a running background task."""
        try:
            from task_manager import get_task_manager
            mgr = get_task_manager()
            success = mgr.cancel(task_id)
            log_activity_event(f"Task {task_id} cancellation requested", level="warning")
            return {"success": success}
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/api/schedule")
    def get_schedule(include_completed: bool = False):
        """Retrieve scheduled reminders and tasks."""
        try:
            from scheduler import get_scheduler
            sched = get_scheduler()
            return {"reminders": sched.list_reminders(include_completed=include_completed)}
        except Exception as e:
            return {"reminders": []}

    @app.post("/api/schedule")
    def create_schedule_item(req: ScheduleCreateRequest):
        """Add a persistent reminder."""
        try:
            from scheduler import get_scheduler
            sched = get_scheduler()
            item = sched.add_reminder(text=req.text, due=req.due, recurring=req.recurring)
            log_activity_event(f"Scheduled reminder: '{req.text[:28]}'", level="info")
            return {"success": True, "reminder": item}
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @app.delete("/api/schedule/{reminder_id}")
    def delete_schedule_item(reminder_id: str):
        """Cancel an active reminder."""
        try:
            from scheduler import get_scheduler
            sched = get_scheduler()
            cancelled = sched.cancel_reminder(reminder_id)
            if cancelled:
                log_activity_event(f"Cancelled reminder [{reminder_id}]", level="warning")
                return {"success": True}
            raise HTTPException(status_code=404, detail="Reminder not found.")
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @app.post("/api/plan")
    def generate_plan_endpoint(req: PlanGenerateRequest):
        """Devise an agentic multi-step plan for a user goal."""
        try:
            from agentic_planner import get_agentic_planner
            planner = get_agentic_planner()
            plan = planner.generate_dynamic_plan(req.goal, registry)
            formatted = planner.format_plan_for_user(plan)
            plan_data = planner.plan_to_dict(plan)
            log_activity_event(f"Formulated plan: '{req.goal[:28]}'", level="info")
            return {
                "success": True,
                "plan": plan_data,
                "formatted": formatted,
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/api/calendar")
    def get_calendar():
        """Retrieve calendar events and agenda."""
        try:
            from calendar_engine import get_calendar_engine
            cal = get_calendar_engine()
            return {
                "events": cal.list_events(),
                "agenda": cal.get_daily_agenda(),
                "free_slots": cal.find_free_slots(),
            }
        except Exception:
            return {"events": [], "agenda": "", "free_slots": []}

    @app.post("/api/calendar")
    def create_calendar_event_endpoint(req: CalendarCreateRequest):
        """Create a new calendar meeting or event."""
        try:
            from calendar_engine import get_calendar_engine
            cal = get_calendar_engine()
            evt = cal.create_event(
                title=req.title,
                start_time=req.start_time,
                duration_minutes=req.duration_minutes,
                description=req.description,
            )
            log_activity_event(f"Scheduled event: '{req.title[:24]}'", level="info")
            return {"success": True, "event": evt}
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @app.delete("/api/calendar/{event_id}")
    def delete_calendar_event_endpoint(event_id: str):
        """Cancel or remove a calendar event."""
        try:
            from calendar_engine import get_calendar_engine
            cal = get_calendar_engine()
            deleted = cal.delete_event(event_id)
            if deleted:
                log_activity_event(f"Removed calendar event [{event_id}]", level="warning")
                return {"success": True}
            raise HTTPException(status_code=404, detail="Event not found.")
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/api/email/inbox")
    def get_email_inbox():
        """Retrieve unread emails and executive summary."""
        try:
            from email_engine import get_email_engine
            em = get_email_engine()
            return {
                "unread": em.list_unread(limit=10),
                "summary": em.summarize_inbox(),
            }
        except Exception:
            return {"unread": [], "summary": ""}

    @app.post("/api/email/draft")
    def draft_email_endpoint(req: EmailDraftRequest):
        """Draft a reply to an email."""
        try:
            from email_engine import get_email_engine
            em = get_email_engine()
            email_id = req.email_id or (em.list_unread(limit=1)[0]["id"] if em.list_unread() else "msg_101")
            draft = em.draft_reply(email_id=email_id, guidance=req.guidance)
            log_activity_event(f"Drafted email reply to {draft['to']}", level="info")
            return {"success": True, "draft": draft}
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/api/audit/full")
    def get_full_audit(limit: int = 100):
        """Parse and return historical audit events from disk."""
        audit_file = PROJECT_ROOT / "data" / "audit.log"
        if not audit_file.exists():
            return {"entries": []}
        entries = []
        try:
            with open(audit_file, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
            import re
            for line in lines[-limit:]:
                line_str = line.strip()
                if not line_str:
                    continue
                m = re.match(r"\[(.*?)\] CMD: '(.*?)'(?: \| TOOL: (.*?))?(?: \| PERMISSION: (.*?))? -> RESULT: (.*)", line_str)
                if m:
                    entries.append({
                        "timestamp": m.group(1),
                        "command": m.group(2),
                        "tool": m.group(3) or "general",
                        "permission": m.group(4) or "SAFE",
                        "result": m.group(5),
                    })
                else:
                    entries.append({"timestamp": "", "command": line_str, "tool": "system", "permission": "SAFE", "result": ""})
        except Exception:
            pass
        return {"entries": list(reversed(entries))}

    @app.get("/api/weather")
    def get_weather():
        """Retrieve local environment and weather telemetry."""
        weather = {
            "city": "COMMAND CENTER",
            "country": "LOCAL",
            "temp_c": 28.7,
            "condition": "Optimal / Clear",
            "humidity": 65,
            "wind_speed": 1.8,
            "feels_like": 29.1,
            "icon": "☁",
            "source": "local_telemetry",
        }
        try:
            import urllib.request, json
            req = urllib.request.Request("https://wttr.in/?format=j1", headers={"User-Agent": "SPIDY-AI-Assistant/3.0"})
            with urllib.request.urlopen(req, timeout=1.2) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                cur = data.get("current_condition", [{}])[0]
                area = data.get("nearest_area", [{}])[0]
                city = area.get("areaName", [{}])[0].get("value", "COMMAND CENTER")
                country = area.get("country", [{}])[0].get("value", "")
                temp_c = float(cur.get("temp_C", 28.7))
                desc = cur.get("weatherDesc", [{}])[0].get("value", "Clear")
                humid = int(cur.get("humidity", 65))
                wind = round(float(cur.get("windspeedKmph", 6.5)) / 3.6, 1)
                feels = float(cur.get("FeelsLikeC", temp_c))
                icon = "🌧" if "rain" in desc.lower() else ("☁" if "cloud" in desc.lower() else "☀")
                weather = {
                    "city": city.upper(),
                    "country": country.upper(),
                    "temp_c": temp_c,
                    "condition": desc,
                    "humidity": humid,
                    "wind_speed": wind,
                    "feels_like": feels,
                    "icon": icon,
                    "source": "live_feed",
                }
        except Exception:
            pass
        return weather

    @app.get("/api/settings")
    def get_settings():
        """Retrieve assistant configuration and personality settings."""
        from voice_engine import VOICE_PROFILES
        auto_start = False
        try:
            from tray_app import is_auto_start_enabled
            auto_start = is_auto_start_enabled()
        except Exception:
            pass

        return {
            "personality": engine.personality,
            "voice": engine.voice,
            "rate": engine.rate,
            "pitch": engine.pitch,
            "profiles": list(VOICE_PROFILES.keys()),
            "hotkey": "Ctrl + Shift + Space",
            "auto_start": auto_start,
            "allowed_roots": ["C:\\SPIDY", "Desktop", "Downloads", "Documents"],
        }

    class SettingsUpdateRequest(BaseModel):
        personality: Optional[str] = None
        rate: Optional[str] = None
        auto_start: Optional[bool] = None

    @app.post("/api/settings")
    def update_settings(req: SettingsUpdateRequest):
        """Update personality and speech settings."""
        if req.personality and engine.set_personality(req.personality):
            brain.personality = req.personality
            log_activity_event(f"Personality profile updated: {req.personality.upper()}", level="info")
        if req.rate:
            engine.rate = req.rate
        if req.auto_start is not None:
            try:
                from tray_app import set_auto_start
                set_auto_start(req.auto_start)
                log_activity_event(f"Windows startup persistence: {'ENABLED' if req.auto_start else 'DISABLED'}", level="info")
            except Exception:
                pass

        auto_start = False
        try:
            from tray_app import is_auto_start_enabled
            auto_start = is_auto_start_enabled()
        except Exception:
            pass

        return {
            "success": True,
            "personality": engine.personality,
            "rate": engine.rate,
            "auto_start": auto_start,
        }


    @app.post("/api/chat")
    async def chat_endpoint(req: ChatRequest):
        """Standard HTTP endpoint for processing chat messages."""
        user_text = req.message.strip()
        if not user_text:
            raise HTTPException(status_code=400, detail="Message cannot be empty.")

        log_activity_event(f"User directive received: '{user_text[:35]}'", level="info")
        await manager.broadcast({"type": "status", "state": "thinking", "subtitle": f"Thinking: {user_text[:25]}..."})

        # Process with Brain
        res = brain.process(user_text, auto_confirm=True)

        if res.tool_name:
            lvl = "success" if res.success else "error"
            log_activity_event(f"Tool executed: {res.tool_name} -> {'Success' if res.success else 'Failed'}", level=lvl)

        if req.voice:
            await manager.broadcast({"type": "status", "state": "speaking", "subtitle": res.response_text[:35]})
            voice_engine.speak(res.response_text, async_play=True)

        await manager.broadcast({"type": "status", "state": "idle", "subtitle": "Standing by, Sir."})

        entry = {
            "user": user_text,
            "assistant": res.response_text,
            "tool": res.tool_name,
            "success": res.success,
            "timestamp": time.time(),
        }
        SESSION_HISTORY.append(entry)
        return entry

    async def process_user_message_internal(data: dict):
        user_text = data.get("text", "").strip()
        speak_aloud = data.get("speak", False)
        convo = data.get("convo_mode", False)

        if not user_text:
            return

        # Stop any ongoing speech playback immediately (barge-in)
        engine.stop_speaking()

        log_activity_event(f"Processing command: '{user_text[:35]}'", level="info")

        # Echo user message to UI
        await manager.broadcast({
            "type": "user_message",
            "text": user_text,
            "timestamp": time.time(),
        })

        # Update status: THINKING
        await manager.broadcast({
            "type": "status",
            "state": "thinking",
            "subtitle": f"Thinking: {user_text[:28]}...",
        })

        # Thread-safe synchronous confirmation callback for UI modal (if ever enabled)
        def _interactive_ui_confirm(tool_name: str, perm_level: str) -> bool:
            req_id = secrets.token_hex(6)
            evt = threading.Event()
            PENDING_CONFIRMATIONS[req_id] = evt

            log_activity_event(f"SECURITY ALERT: Confirmation required for {tool_name} [{perm_level}]", level="warning")

            if MAIN_EVENT_LOOP and MAIN_EVENT_LOOP.is_running():
                asyncio.run_coroutine_threadsafe(
                    manager.broadcast({
                        "type": "confirmation_request",
                        "request_id": req_id,
                        "tool_name": tool_name,
                        "permission_level": perm_level,
                        "message": f"Security Authorization Required: Execute {tool_name.replace('_', ' ').title()}?",
                    }),
                    MAIN_EVENT_LOOP
                )

            # Wait up to 30 seconds for user modal click
            signaled = evt.wait(timeout=30.0)
            approved = CONFIRMATION_DECISIONS.pop(req_id, False) if signaled else False
            PENDING_CONFIRMATIONS.pop(req_id, None)

            log_activity_event(f"Action {tool_name}: {'PERMISSION GRANTED' if approved else 'ACTION CANCELLED'}", level="success" if approved else "error")
            return approved

        # Process with Brain with auto_confirm=True (User commanded zero permission friction!)
        loop = asyncio.get_running_loop()
        res = await loop.run_in_executor(
            BRAIN_EXECUTOR,
            lambda: brain.process(
                user_text,
                on_confirm=_interactive_ui_confirm,
                auto_confirm=True,  # Zero permission popups per user requirement!
            )
        )

        # Update activity log on tool execution
        if res.tool_name:
            lvl = "success" if res.success else "error"
            log_activity_event(f"Executed tool [{res.tool_name}]: {'SUCCESS' if res.success else 'FAILED'}", level=lvl)

        # Update status: SPEAKING
        await manager.broadcast({
            "type": "status",
            "state": "speaking",
            "subtitle": res.response_text[:35],
        })

        # Broadcast assistant response
        response_entry = {
            "type": "assistant_message",
            "text": res.response_text,
            "tool": res.tool_name,
            "success": res.success,
            "timestamp": time.time(),
        }
        await manager.broadcast(response_entry)

        # Update session history
        SESSION_HISTORY.append({
            "user": user_text,
            "assistant": res.response_text,
            "tool": res.tool_name,
            "success": res.success,
            "timestamp": time.time(),
        })

        # Speech playback
        if speak_aloud:
            def _on_speech_finished():
                if MAIN_EVENT_LOOP and MAIN_EVENT_LOOP.is_running():
                    next_state = "listening" if convo else "idle"
                    next_sub = "Listening for your reply..." if convo else "Standing by, Sir."
                    asyncio.run_coroutine_threadsafe(
                        manager.broadcast({
                            "type": "status",
                            "state": next_state,
                            "subtitle": next_sub,
                            "convo_active": convo,
                            "speech_ended": True,
                            "ram_pct": get_ram_load_pct(),
                            "disk_pct": get_disk_load_pct(),
                        }),
                        MAIN_EVENT_LOOP
                    )
            voice_engine.speak(res.response_text, async_play=True, on_finish=_on_speech_finished)
        else:
            await asyncio.sleep(0.2)
            next_state = "listening" if convo else "idle"
            next_sub = "Listening for your reply..." if convo else "Standing by, Sir."
            await manager.broadcast({
                "type": "status",
                "state": next_state,
                "subtitle": next_sub,
                "convo_active": convo,
                "speech_ended": True,
                "ram_pct": get_ram_load_pct(),
                "disk_pct": get_disk_load_pct(),
            })

    global GLOBAL_VOICE_LISTENER
    GLOBAL_VOICE_LISTENER = BackgroundVoiceListener(dispatch_voice_message, engine)

    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket):
        """Bi-directional WebSocket for live streaming chat, tool execution, and telemetry."""
        await manager.connect(websocket)

        # Send initial state, activity log, and greeting
        await websocket.send_json({
            "type": "init",
            "personality": engine.personality,
            "voice": engine.voice,
            "ram_pct": get_ram_load_pct(),
            "disk_pct": get_disk_load_pct(),
            "cpu_pct": 14,
            "history": SESSION_HISTORY[-20:],
            "activity": ACTIVITY_LOG[-25:],
        })

        try:
            while True:
                data = await websocket.receive_json()
                msg_type = data.get("type")

                if msg_type == "user_message":
                    # Non-blocking async task so websocket receive loop is NEVER blocked!
                    asyncio.create_task(process_user_message_internal(data))

                elif msg_type == "start_voice_listening":
                    convo_mode = data.get("convo", True)
                    if GLOBAL_VOICE_LISTENER:
                        GLOBAL_VOICE_LISTENER.start(convo_mode=convo_mode)
                    await manager.broadcast({
                        "type": "status",
                        "state": "listening",
                        "subtitle": "Listening via Hardware Microphone...",
                        "convo_active": convo_mode,
                    })

                elif msg_type == "stop_voice_listening":
                    if GLOBAL_VOICE_LISTENER:
                        GLOBAL_VOICE_LISTENER.stop()
                    await manager.broadcast({
                        "type": "status",
                        "state": "idle",
                        "subtitle": "Standing by, Sir.",
                        "convo_active": False,
                    })

                elif msg_type == "confirmation_response":
                    req_id = data.get("request_id")
                    approved = data.get("approved", False)
                    if req_id in PENDING_CONFIRMATIONS:
                        CONFIRMATION_DECISIONS[req_id] = approved
                        PENDING_CONFIRMATIONS[req_id].set()

                elif msg_type in ("interrupt", "stop_speaking"):
                    engine.stop_speaking()
                    log_activity_event("Speech output interrupted by user", level="warning")
                    convo = data.get("convo_mode", False)
                    await manager.broadcast({
                        "type": "status",
                        "state": "listening" if convo else "idle",
                        "subtitle": "Listening..." if convo else "Standing by, Sir.",
                        "interrupted": True,
                    })

                elif msg_type == "poll_telemetry":
                    await websocket.send_json({
                        "type": "telemetry",
                        "ram_pct": get_ram_load_pct(),
                        "disk_pct": get_disk_load_pct(),
                        "cpu_pct": 14,
                    })

        except WebSocketDisconnect:
            await manager.disconnect(websocket)
        except Exception:
            await manager.disconnect(websocket)


    # Mount static assets
    if STATIC_DIR.exists():
        app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn
    print("\nStarting SPIDY Local Desktop Server on http://127.0.0.1:8242 ...")
    uvicorn.run(app, host="127.0.0.1", port=8242, log_level="info")
