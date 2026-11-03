# SPIDY Version 2 — Development Plan
## Practical Personal AI Work Assistant (Jarvis-Style Experience)

---

## Overview

SPIDY Version 1 successfully established the foundational computer-use OS:
- **38 safe tools** across filesystem, window management, web browsing, screen OCR, persistent memory, and multi-step task execution.
- **Safety architecture**: Strict allowlists, path containment (`ALLOWED_ROOTS`), and permissions (`SAFE`, `CONFIRM`, `HIGH_RISK`).
- **309 passing tests** verifying deterministic execution.

**SPIDY Version 2** transforms this foundation into a **true personal Jarvis-like companion for everyday personal and professional work**. The goal is not Hollywood fiction or superhero combat, but a seamless, natural, voice-first digital partner that saves hours of daily computer tasks, understands your screen, speaks naturally, and works quietly alongside you.

---

## Architecture Evolution: V1 vs V2

```
V1 (Deterministic Tool Execution):
User Speech/Text ──> Regex Intent Parser ──> Strict Tool Match ──> Windows Action ──> pyttsx3 Robotic Speech

V2 (Conversational Assistant with Sight & Neural Voice):
User Voice ──> Wake Word ("Hey Spidy" / "Jarvis") ──> Neural Whisper / WebSpeech 
     │
     ▼
LLM Brain (Gemini / Claude / Local Ollama) + Conversational Memory + Screen Eyes
     │
     ├─ Natural Chat / Thoughtful Answers
     ├─ Vision Analysis ("Look at my screen")
     └─ Autonomous Function Calling ──> Existing 38 SPIDY Tools ──> Verified Execution
     │
     ▼
Edge-TTS Neural Voice (British 'Ryan' / Irish 'Emily') + Sci-Fi Audio Cues + Minimal Floating HUD
```

---

## Phase V2.1 — Neural Voice & Personality Synthesis

### Goal:
Eliminate the robotic `pyttsx3` speech. Give SPIDY a warm, ultra-clear, natural human voice and conversational persona with subtle audio feedback chimes.

### Tasks:
- Integrate `edge-tts` (100% free, high-speed Microsoft neural voices, no API key required).
  - Voice profiles:
    - **Jarvis style**: `en-GB-RyanNeural` (calm, articulate British assistant)
    - **Friday style**: `en-IE-EmilyNeural` (crisp, tactical Irish assistant)
    - **Custom style**: Configurable in `.env` / settings
- Add local audio cue system (lightweight WAV sound effects for wake, action confirmed, task done, error alert).
- Add natural speech formatting (cleans markdown, code snippets, and paths into concise, natural spoken sentences).
- Non-blocking asynchronous audio playback so UI/CLI never freezes while speaking.

### Deliverables:
- `src/voice_engine.py` — High-fidelity neural voice manager with fallback to offline TTS.
- `src/audio_cues.py` — Subtle sci-fi sound effect generator / player.
- `tests/test_v2_voice.py` — Automated tests for speech generation and queue management.

### Status:
COMPLETE

---

## Phase V2.2 — Conversational LLM Brain & Function Calling

### Goal:
Upgrade from rigid keyword matching (`intent_parser.py`) to an LLM-powered brain. You speak in natural, casual English, and SPIDY understands your intent, chats intelligently, and autonomously calls tools.

### Capabilities:
- Natural language understanding: Understands nuance, slang, compound instructions, and conversational context.
- Function Calling / Tool Selection: Automatically converts SPIDY's 38 tools into standardized tool schemas for the LLM.
- Multi-provider support:
  - Cloud: Google Gemini API (ultra-fast, generous free tier), Claude, or OpenAI.
  - Local/Offline: Ollama (Llama 3.2 / Mistral / Qwen) for 100% private offline work.
- Graceful Hybrid Fallback: If no internet / API key is present, automatically falls back to SPIDY's built-in V1 deterministic regex parser.
- Conversational Context: Remembers previous sentences during a work session without losing track.

### Deliverables:
- `src/llm_brain.py` — LLM interface supporting Gemini / OpenAI / Ollama with function calling.
- `src/tool_schemas.py` — Auto-generates LLM tool definitions from `ToolRegistry`.
- `tests/test_v2_llm_brain.py` — Unit tests for tool selection, prompt building, and fallback modes.

### Status:
COMPLETE

---

## Phase V2.3 — Multimodal Vision ("Look at My Screen")

### Goal:
Enable SPIDY to look at what you are working on and answer questions or perform actions based on visual context.

### Capabilities:
- "Look at this" voice command: Automatically captures the active window or full screen via `screen_capture.py` and feeds the image directly to the VLM.
- Real-life daily work use-cases:
  - *"Look at this error on my screen and tell me what's wrong."*
  - *"Summarize the open web page or document I'm reading."*
  - *"Check this design/layout and tell me if the buttons are aligned."*
  - *"Extract the text from this image and save it as a markdown note."*
- Smart Privacy Filter: Never captures or sends screenshots unless explicitly triggered by the user.

### Deliverables:
- `src/vision_agent.py` — Screen analysis engine binding `screen_capture.py` to vision models.
- `src/tools/look_at_screen.py` — First-class tool plugin for screen inspection.
- `tests/test_v2_vision.py` — Unit tests for capture formatting and vision response processing.

### Status:
COMPLETE

---

## Phase V2.4 — Offline Wake Word Engine ("Hey Spidy" / "Jarvis")

### Goal:
True hands-free ambient operation. SPIDY sits quietly in the background using ~0% CPU until you speak its name.

### Capabilities:
- Always-on, low-power local wake word detection using `openWakeWord` or lightweight hotword engines.
- Supported wake phrases:
  - *"Hey Spidy"*
  - *"Jarvis"*
  - *"Friday"*
- Instant acoustic response: Plays a subtle wake chime when detected, opens microphone for instruction, and executes.
- Push-to-Talk alternative: Global configurable Windows hotkey (e.g. `Ctrl + Space` or `Win + Shift + J`) for silent office environments.

### Deliverables:
- `src/wake_detector.py` — Efficient background audio listener and hotword matcher.
- `tests/test_v2_wake.py` — Testing hotword trigger states and audio thread safety.

### Status:
COMPLETE

---

## Phase V2.5 — Minimal Floating Desktop HUD / Status Overlay

### Goal:
A sleek, unobtrusive visual indicator on your Windows desktop that lets you know SPIDY is active without cluttering your screen.

### Capabilities:
- Transparent, borderless floating widget (customizable location: bottom-right or top-center).
- Visual states:
  - **Idle**: Small, subtle glowing emblem/orb.
  - **Listening**: Audio waveform animation showing voice input levels.
  - **Thinking**: Gentle pulse while LLM / tools execute.
  - **Speaking**: Subtitle / response preview ribbon.
- Hardware Quick Telemetry (optional toggle): CPU %, RAM %, Battery %, and active task indicators.
- Built using lightweight PyQt6 or CustomTkinter (zero heavy electron bloat).

### Deliverables:
- `src/ui/hud_overlay.py` — Transparent desktop overlay with smooth Arc Reactor status animations (IDLE, LISTENING, THINKING, SPEAKING).
- `tests/test_v2_hud.py` — Unit test suite verifying states, telemetry, palettes, and background execution.

### Status:
COMPLETE


---

## Phase V2.6 — Everyday Personal Workflows & Productivity Routines

### Goal:
Pre-built daily assistant workflows that handle regular personal and development routines with a single sentence.

### Built-in Routines:
1. **"Good morning / Start my workday"**:
   - Checks system health and battery status.
   - Cleans temporary clutter from Downloads/Desktop.
   - Opens your core workspace apps (VS Code, browser, notes) in your preferred layout.
   - Recalls today's notes and tasks from personal memory.
2. **"Wrap up my day"**:
   - Checks Git status across active project repositories for uncommitted changes.
   - Summarizes today's activity log.
   - Prompts to save any open notes.
3. **"Focus mode"**:
   - Closes distracting browser tabs and notifications.
   - Sets up timer and logs distraction-free working periods.
4. **"Research topic X"**:
   - Performs web searches, scrapes top 3 articles, creates a clean bulleted summary file in your workspace.

### Deliverables:
- `src/routines.py` — High-level daily productivity routine definitions (Morning Briefing, Day Wrap-Up, Focus Mode, Research Topic).
- `src/tools/daily_routines.py` — First-class tool plugin exposing daily routine triggers for natural language and LLM function calling.
- `tests/test_v2_routines.py` — 8 unit tests covering all compound routine workflows, Git inspection, memory recall, and research dossier generation.

### Status:
COMPLETE


---

## Phase V2.7 — SPIDY Desktop UI Application (WebView2 & Local Server)

### Goal:
A sleek, dedicated native desktop app window for interactive chatting, live tool visibility, confirmation popups, and memory management—eliminating the need to type console commands in a terminal.

### Architecture:
- **Backend Server** (`src/server/app.py`): Local-only FastAPI server bound to `127.0.0.1:8242` with bi-directional WebSocket event streaming (`/ws`).
- **Native Window** (`src/ui_app/launcher.py`): Native Windows WebView2 window via `pywebview` (zero Electron bloat).
- **Frontend** (`src/ui_app/static/`): Dark glass Stark aesthetic (`#070B14`), animated Arc Reactor canvas, live telemetry chips, quick-action suggestion pills, voice audio toggle.

### Implementation Sequence:
1. **Part (a): Server & Chat Screen** (**COMPLETE**)
2. **Part (b): Activity Panel & Confirmation Modal** (**COMPLETE**) — Holographic command center theme matching J.A.R.V.I.S. HUD screenshot, real-time terminal activity log, and interactive security confirmation modal.
3. **Part (c): Interactive Modals & Studio** (**COMPLETE**) — Memory Cortex Inspector, Scheduler & Reminders Manager, Audit Log & Compliance Explorer, Settings & Voice Studio, and live environment telemetry feed.

### Status:
COMPLETE (Full Suite of Interactive Modals, Scheduler, Memory, Audit, Settings & Live Feeds)

---

## Phase V3.1 / Milestone 1 — Windows System Tray & Auto-Start Persistence

### Goal:
Allow SPIDY to run quietly 24/7 next to the Windows taskbar clock with instant holographic UI toggle and Windows startup persistence.

### Deliverables:
- `src/tray_app.py` — `SpidySystemTray` with 64x64 dynamic glowing Arc Reactor icon and context menu.
- Windows Startup Registry auto-boot persistence (`HKCU\Software\Microsoft\Windows\CurrentVersion\Run`).
- `tests/test_v3_tray.py` — 7 automated tests covering icon generation, registry queries, startup toggles, and context menu.

### Status:
COMPLETE

---

## Phase V3.2 / Milestone 2 — Natural Interruptible Voice & Hardware/Vocal Barge-In

### Goal:
Stop the assistant instantly mid-sentence whenever the user speaks or hits the hotkey, removing the unnatural "wait for playback to finish" limitation.

### Deliverables:
- `src/voice_engine.py` — Sliced playback loop with thread-safe `_stop_event`, `stop_speaking()`, and `interrupt()` halting sounddevice within 40ms.
- `src/voice_loop.py` — `speak_with_barge_in()` vocal detector and push-to-talk hotkey interrupt switching directly into active listening.
- `tests/test_v3_barge_in.py` — 5 unit tests validating speech interruption, event clearing, and hotkey barge-in.

### Status:
COMPLETE

---

## Phase V3.3 / Milestone 3 — Scheduler & Proactive Background Watcher

### Goal:
Provide persistent one-shot reminders and recurring schedules combined with an autonomous low-power background watcher for battery, uncommitted code, and reminders under a strict interrupt budget.

### Deliverables:
- `src/scheduler.py` — Persistent JSON schedule store (`data/schedule.json`) supporting relative times, 12h/24h clock, and recurring intervals (`hourly`, `daily`, `weekly`).
- `src/proactive_watcher.py` — Low-power background daemon checking due reminders, battery levels via `psutil` (<15% warning, <8% critical), and uncommitted git repositories, with quiet hours and focus mode filtering.
- `src/tools/schedule_reminder.py`, `list_reminders.py`, `cancel_reminder.py` — Safe scheduler tool plugins for LLM function calling.
- `tests/test_v3_scheduler.py` — 12 unit tests covering all scheduling rules and proactive watcher logic.

### Status:
COMPLETE

---

## Phase V3.4 / Milestone 4 — Dynamic Agentic Planning with Vision Verification

### Goal:
Upgrade from 9 rigid regex templates to dynamic LLM multi-step plan generation, complete with user-visible blueprint, multimodal vision verification (`vision:<cue>`), and runtime self-correction that replans and injects recovery steps on failure.

### Deliverables:
- `src/agentic_planner.py` — `DynamicAgenticPlanner` with dynamic plan generation, blueprint formatting (`format_plan_for_user`), vision verification, and failure replanning (`replan_on_failure`).
- `src/task_runner.py` — Extended with `_agentic_replanner` runtime injection hook and `vision:` verification condition evaluation.
- `src/tools/run_task.py` — Renders plan blueprint and executes with self-correction.
- `tests/test_v3_agentic_planner.py` — 13 unit tests covering dynamic plan generation, vision verification, and replanning step injection.

### Status:
COMPLETE

---

## Phase V3.5 / Milestone 5 — Google Calendar & Workday Integrations

### Goal:
Full workday executive assistant capabilities: schedule inspection, free slot discovery, meeting creation, and email triage with inbox summaries and contextual reply drafting with strict confirmation guardrails.

### Deliverables:
- `src/calendar_engine.py` — Calendar engine with persistent storage (`data/calendar_events.json`), 12h/24h parsing, free time slot calculation, and spoken daily agendas.
- `src/email_engine.py` — Workday email engine with unread triage, executive summaries, draft reply composition, and enforced user confirmation for sending.
- `src/tools/calendar_agenda.py`, `calendar_create.py`, `email_inbox.py`, `email_draft.py` — Safe and confirmed workday tool plugins.
- `src/routines.py` — Updated `morning_briefing` incorporating today's calendar meetings and unread email count.
- `tests/test_v3_workday.py` — 15 unit tests covering calendar, email triage, sending security guardrails, and routines integration.

### Status:
COMPLETE

---

## Phase V3.6 / Milestone 6 — Developer & Coding Assistant Mode

### Goal:
Empower SPIDY to act as an active developer companion for daily software engineering in VS Code and Windows:
- Inspect Git repository status, uncommitted diffs, and generate conventional commit messages.
- Run project test suites (`pytest`, `unittest`, `npm test`), parse outputs, and isolate failing tests.
- Parse stack traces and compiler errors, pinpoint affected files and lines, and generate targeted code fix recommendations.

### Deliverables:
- `src/coding_engine.py` — Core developer assistant engine handling Git porcelain inspection, pytest/unittest parsing, and stack trace root cause analysis.
- `src/tools/git_manager.py` — Safe Git inspection and commit suggestion tool plugin.
- `src/tools/test_runner.py` — Safe project test execution and failure breakdown tool plugin.
- `src/tools/explain_error.py` — Code error and traceback diagnosis tool plugin.
- `tests/test_v3_coding.py` — 13 unit tests covering git inspection, pytest execution and parsing, traceback diagnosis, and tool plugins.

### Status:
COMPLETE

---

## Phase V3.7 / Milestone 7 — PC Hardware & Media Control

### Goal:
Control PC master volume, mute state, and media playback directly from SPIDY voice directives or chat with zero dependencies.

### Deliverables:
- `src/tools/media_control.py` — Fast native Win32 virtual keyboard dispatch (`ctypes.windll.user32`) for `volume_up`, `volume_down`, `mute`, `play_pause`, `next_track`, `prev_track`.

### Status:
COMPLETE

---

## Phase Summary Table

| Phase | Title | Core Focus | Prerequisite |
| :--- | :--- | :--- | :--- |
| **V2.1** | **Neural Voice & Personality** | Edge-TTS human voices, natural conversational speech, audio cues | Phase 10 |
| **V2.2** | **Conversational LLM Brain** | Dynamic function calling over all 38 tools, flexible conversation | V2.1 |
| **V2.3** | **Multimodal Vision Eyes** | "Look at my screen", code debugging, visual question answering | V2.2 |
| **V2.4** | **Ambient Wake Word Engine** | Offline "Jarvis" / "Hey Spidy" activation, zero idle CPU | V2.1 |
| **V2.5** | **Lightweight Floating HUD** | Transparent glowing desktop status orb and telemetry ribbon | V2.4 |
| **V2.6** | **Everyday Work Routines** | "Morning briefing", "Research topic", "Wrap up day" workflows | V2.3 |
| **V2.7** | **Native Desktop App UI** | Holographic Command Center (WebView2 + FastAPI + modals) | V2.5 |
| **V3.1** | **System Tray & Auto-Boot** | Taskbar Arc Reactor tray icon, auto-start registry persistence | V2.7 |
| **V3.2** | **Natural Voice Barge-In** | Mid-sentence speech interruption via hotkey or vocal cues | V2.1 |
| **V3.3** | **Scheduler & Proactive Watcher** | Persistent reminders, battery/git monitor, interrupt budget | V2.6 |
| **V3.4** | **Dynamic Agentic Planning** | LLM plan synthesis, vision verification, runtime self-correction | V3.3 |
| **V3.5** | **Calendar & Workday Assistant** | Google Calendar, free slot discovery, email triage & safe drafting | V2.6 |
| **V3.6** | **Developer & Coding Assistant** | Git diff review, commit generator, pytest test runner, traceback diagnoser | V2.2 |
| **V3.7** | **PC Media & Hardware Control** | Windows master volume, mute, Spotify/YouTube media play/pause | V2.1 |
| **V3.9** | **Real-Time Web Intelligence** | Instant web answers (DuckDuckGo & Wikipedia) without browser overhead | V2.2 |
| **V3.10** | **Windows System Control** | Workstation lock, battery & Wi-Fi telemetry, display brightness | V2.1 |


---

## Guiding Principles for Version 2

1. **Practical utility over sci-fi gimmickry**: Every feature must solve a real daily PC friction point.
2. **Zero bloat**: Keep RAM and CPU footprint minimal so SPIDY can run in the background all day.
3. **Privacy first**: Screen capture, microphone listening, and document indexing only operate under explicit user control. Local models (Ollama) supported out-of-the-box.
4. **Resilient hybrid architecture**: If LLM or internet fails, the entire deterministic V1 core continues working without interruption.
5. **Preserve existing tests**: All 309 existing V1 tests must remain green at every phase milestone.

