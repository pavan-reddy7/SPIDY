# SPIDY Changelog

All notable changes to the SPIDY project will be documented in this file.

## [UI Command Center Polish & Full Reference Mockup Alignment] - 2026-11-03

### Added
- **UI Sci-Fi Holographic Command Center**:
  - Full alignment with user reference HUD architecture:
    - Left column: `WAVEFORM` code (`0001010101`, `00.0.1 - PERSONAL AI`) and chronological `ACTIVITY` terminal.
    - Center column: Concentric Arc Reactor with dynamic `30%` and `21%` telemetry markers, rotating tick marks, inner orbital rings, `ACOUSTIC SCAN: SCANNING` floating badge, circular mic/convo/audio glass controls, and `✦ SECURE NEURAL LINK ESTABLISHED`.
    - Right column: `SYSTEM` (live CPU/RAM/Disk/Tools telemetry), `WEATHER / ENVIRONMENT` (28.7°C, wind, humidity), `CONVERSATION` box with ChatGPT-style dialogue stream, and `ARMOR` defense matrix status card with biometric lock trigger.
    - Bottom modular dock: `SYSTEM`, `WEATHER`, `CAMERA`, `UPTIME`, `NEWS`, `NOTES`, `FOCUS`, `TELEGRAM`, `ARMOR`, `LOG`, `CHAT`.
- **Fast Real-Time Web Intelligence** (`src/web_intel.py`, `src/tools/quick_web_answer.py`):
  - DuckDuckGo Instant Answer API & Wikipedia REST integration returning answers in <1.5s with zero API keys.
- **Windows System & Hardware Control** (`src/tools/windows_power_control.py`):
  - Native workstation lock (`ctypes.windll.user32.LockWorkStation`), battery telemetry, Wi-Fi network inspector, display brightness.
- **Pytest Configuration** (`pytest.ini`):
  - Standardized automated test runner on `tests/` directory with 100% pass rate (444 passed, 1 skipped, 0 failed).

## [Milestone 6 & 7 - Developer Coding Assistant & Media Control] - 2026-11-03

### Added
- **Coding & Developer Engine** (`src/coding_engine.py`):
  - Git porcelain status inspector, modified/untracked file extraction, and conventional commit message generator (`_suggest_commit_message`).
  - Safe project test suite execution and structured output parser for pytest and generic runners (`total`, `passed`, `failed`, `skipped`, `duration`, `failures`).
  - Code error and traceback diagnoser (`diagnose_error`): extracts affected file, line number, root cause, and remediation advice for NameError, KeyError, ModuleNotFoundError, TypeError, and AssertionErrors.
- **Developer Tools** (`src/tools/`):
  - `git_manager`: inspects git branch, diff stat, and suggests conventional commits.
  - `run_project_tests`: runs unit tests, reports pass/fail rates, and pinpoints exact failure lines.
  - `explain_code_error`: analyzes errors or stack traces to provide step-by-step fix recommendations.
- **PC Hardware & Media Control Tool** (`src/tools/media_control.py`):
  - Native Win32 virtual keyboard dispatch (`ctypes.windll.user32`) for master volume (`volume_up`, `volume_down`, `mute`) and media playback (`play`, `pause`, `next_track`, `prev_track`).
- **Test Suite**:
  - `tests/test_v3_coding.py`: 13 automated tests covering git status, commit heuristics, pytest runner execution, traceback diagnosis, and tool plugins. 100% passing.

## [Phase V2.7 Part C - Interactive Holographic Panels & Live Telemetry] - 2026-11-03

### Added
- **Interactive Holographic Modal Suite** (`src/ui_app/static/index.html`, `style.css`, `app.js`):
  - **Memory Cortex Inspector** (`#modal-memory`): View what SPIDY knows about you (preferences, facts, work habits), live search filter, add memory form, and one-click fact deletion (`DELETE /api/memory/{id}`).
  - **Scheduler & Reminders Panel** (`#modal-schedule`): Interactive list of active countdowns and recurring background alerts with cancel buttons, plus quick reminder creation form.
  - **System Audit Log Explorer** (`#modal-audit`): Searchable and filterable chronological record of executed tools, commands, timestamps, and security levels (`SAFE`, `CONFIRM`, `HIGH_RISK`).
  - **Settings & Voice Studio** (`#modal-settings`): Personality profile selector (SPIDY, FRIDAY, EDITH), voice rate slider (`+0%` to `+35%`), hotkey viewer, and Windows boot auto-start persistence toggle.
- **Live Environment Telemetry** (`src/server/app.py`, `src/ui_app/static/`):
  - Added `GET /api/weather` endpoint providing live temperature, humidity, wind speed, condition, and location telemetry with graceful offline fallbacks.
  - Dynamic top bar chip and Environment panel updates automatically every 60 seconds.
- **Enhanced Settings Management**:
  - `GET /api/settings` and `POST /api/settings` extended to query and toggle Windows auto-start persistence via registry (`tray_app.py`).
- **Test Suite**:
  - `tests/test_v2_ui_server.py` expanded to 14 unit tests covering weather, memory API, schedule API, audit API, and settings endpoints. 100% passing.

## [Milestone 5 - Google Calendar & Workday Integrations] - 2026-10-30

### Added
- **Calendar Engine** (`src/calendar_engine.py`):
  - Persistent JSON event storage (`data/calendar_events.json`) and Google Calendar API integration.
  - Event parsing supporting 12h/24h clock and relative times.
  - Free working slots computation across workday hours.
  - Natural spoken daily agenda generation for executive briefings.
- **Email Engine** (`src/email_engine.py`):
  - Workday email triage, unread extraction, and executive inbox summaries.
  - Contextual reply drafting (`draft_reply`) preserving professional tone.
  - Strict Security Guardrail: Sending emails requires explicit user confirmation.
- **Workday Tools** (`src/tools/`):
  - `calendar_agenda`: view schedule, daily agenda, and free slots.
  - `calendar_create`: schedule meetings and events with confirmation.
  - `email_inbox`: check unread emails and inbox summary.
  - `email_draft`: draft replies and handle confirmed email dispatch.
- **Routines & UI Integration**:
  - `morning_briefing` updated in `src/routines.py` to weave today's calendar meetings and unread email count into the spoken executive summary.
  - New UI endpoints: `/api/calendar` (GET, POST, DELETE) and `/api/email/inbox`, `/api/email/draft`.
  - Added `CALENDAR` and `INBOX` tabs to the Command Center dock.
- **Test Suite**:
  - `tests/test_v3_workday.py`: 15 unit tests covering calendar, email triage, sending security guardrails, morning briefing integration, and tools. 100% passing.

## [Milestone 4 - Dynamic Agentic Planning with Vision Verification] - 2026-10-30

### Added
- **Dynamic Agentic Planner** (`src/agentic_planner.py`):
  - Autonomous LLM multi-step plan generation with structured `TaskStep` composition.
  - Graceful deterministic fallback to Phase 10 templates when offline.
  - Human-readable J.A.R.V.I.S. execution blueprints formatted for console and UI WebSocket (`format_plan_for_user`, `plan_to_dict`).
  - Multimodal Vision Verification: handles `vision:<expectation>` conditions via Gemini vision cortex or local OCR fallback.
  - Dynamic Self-Correction: `replan_on_failure` generates corrective recovery steps and injects them live into the active running plan.
- **Runner & Task Tool Integration** (`src/task_runner.py`, `src/task_planner.py`, `src/tools/run_task.py`):
  - `TaskRunner` updated with `agentic_replanner` hook for runtime step injection and `vision:` verification condition evaluation.
  - `parse_goal` supports `use_agentic=True`.
  - `RunTaskTool` renders plan blueprint and runs with agentic self-correction.
  - Added `/api/plan` endpoint in `src/server/app.py`.
- **Test Suite**:
  - `tests/test_v3_agentic_planner.py`: 13 automated tests covering dynamic plan creation, visual verification, self-correction step injection, and runner integration. 100% passing.

## [Milestone 3 - Persistent Scheduler & Proactive Intelligence Watcher] - 2026-10-29

### Added
- **Scheduler Engine** (`src/scheduler.py`):
  - Persistent job and reminder store surviving application restarts (`data/schedule.json`).
  - Natural language relative time parser (`"in 15 minutes"`, `"in 2 hours"`, `"in 30s"`).
  - Clock time parser with 12-hour AM/PM and 24-hour support (`"6 PM"`, `"18:30"`, `"tomorrow at 9 am"`).
  - Recurring scheduled alert support (`hourly`, `daily`, `weekly`).
  - Thread-safe atomic file writing.
- **Proactive Intelligence Watcher** (`src/proactive_watcher.py`):
  - Low-power autonomous background daemon.
  - Monitors and announces scheduled reminders when due.
  - Hardware battery monitor via `psutil`: warns at 15% and issues critical alert at 8% on battery power.
  - Workspace Git inspector: notices lingering uncommitted modifications across sessions.
  - Strict Interrupt Budget: enforces 15-minute cooldown between non-critical alerts, respects quiet hours (10:30 PM - 7:30 AM) and Focus Mode.
- **Scheduler Tool Plugins** (`src/tools/`):
  - `schedule_reminder`: allows hands-free voice or LLM reminder creation (`"remind me in 30 minutes to check the build"`).
  - `list_reminders`: lists all active and pending reminders.
  - `cancel_reminder`: cancels reminders by ID or topic.
- **Desktop UI & API Integration** (`src/server/app.py`, `src/ui_app/static/`):
  - Added `/api/schedule` endpoint (GET, POST, DELETE).
  - Added `SCHEDULE` dock tab to Holographic Command Center.
  - Real-time CPU telemetry via `psutil.cpu_percent()`.
  - WebSocket proactive alert broadcasting (`type: "proactive_alert"`).
- **Test Suite**:
  - `tests/test_v3_scheduler.py`: 12 automated unit tests covering relative/clock parsing, recurring intervals, quiet hours, interrupt budget, battery alerts, and reminder tools. 100% passing.

## [Milestone 2 - Natural Interruptible Voice & Barge-In] - 2026-10-29

### Added
- **Instant Speech Interruption Engine** (`src/voice_engine.py`):
  - Sliced playback monitor with `_stop_event` flag breaking sounddevice audio within 40ms.
  - Added `stop_speaking()` and `interrupt()` methods to halt audio playback immediately from any thread.
  - Fixed voice switching glitch in background threads by enforcing explicit event loop binding and Unicode punctuation sanitization.
- **Barge-In Voice Loop** (`src/voice_loop.py`):
  - Push-to-Talk Hotkey (`Ctrl+Shift+Space`) interrupts ongoing speech instantly with 0ms delay and switches straight to listening.
  - `speak_with_barge_in()` vocal interruption detector: listens in background during playback for stop cues (`"stop"`, `"jarvis"`, `"hold on"`, `"cancel"`) or spoken commands to interrupt Jarvis mid-sentence.
- **Test Suite**:
  - `tests/test_v3_barge_in.py`: 5 unit tests validating stop event signaling, sounddevice halt calls, hotkey barge-in, and natural completion. 100% passing.

## [Milestone 1 - Windows System Tray & Auto-Start Persistence] - 2026-10-29

### Added
- **Windows System Tray App** (`src/tray_app.py`):
  - Sits quietly in Windows taskbar tray next to the system clock using ~0% CPU.
  - High-tech 64x64 RGBA glowing Arc Reactor tray icon dynamically generated via PIL.
  - Left-click toggles the Holographic Command Center window.
  - Context menu: Status display, Open Command Center, Ambient Voice Assistant, Audio Mute toggle, Run at Windows Startup, and Graceful Exit.
- **Auto-Boot Persistence**:
  - Registry integration with `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`.
  - Query and toggle functions (`is_auto_start_enabled()`, `set_auto_start()`).
- **Launcher Integration** (`src/ui_app/launcher.py`):
  - Native WebView2 launcher starts tray icon in detached background thread.
- **Test Suite**:
  - `tests/test_v3_tray.py`: 7 automated unit tests covering icon generation, registry queries, startup toggles, and context menu structure. 100% passing.

## [Phase V2.7 (Parts a & b) - Holographic Command Center UI & Confirmation Modal] - 2026-10-29

### Added
- **J.A.R.V.I.S. Command Center UI** (`src/ui_app/static/`):
  - Completely redesigned widescreen layout matching the user's high-tech sci-fi HUD reference.
  - Deep space matrix grid background with subtle neon cyan gridlines and vignette depth.
  - Top bar with live time/date, latency metrics, and weather chip.
  - Large central animated Arc Reactor Core with multi-ring radar sweeps and status chip.
  - Left-hand **Activity Terminal Panel** with live timestamped operations and color-coded status syntax (info, success, warning, error).
  - Right-hand **System Telemetry Panel** (CPU% progress bar, 4-box metrics grid for CPU, RAM, Disk, and Tools count).
  - Conversation drawer with input box and directive transmit button.
  - Bottom modular navigation dock (`SYSTEM`, `BRIEFING`, `VISION`, `FOCUS`, `RESEARCH`, `WRAP UP`, `AUDIT LOG`).
- **Interactive Security Confirmation Modal** (Part b):
  - Holographic alert modal overlay triggered automatically whenever a `CONFIRM` or `HIGH_RISK` action is attempted.
  - Displays tool name, risk tier badge, and directive details.
  - Thread-safe approval/denial resolution via `threading.Event()` and WebSocket `confirmation_response`.
- **Backend Server Upgrades** (`src/server/app.py`):
  - `/api/activity` endpoint for live activity retrieval.
  - Cross-thread activity logger (`log_activity_event`) broadcasting live execution events.
  - Enforced `auto_confirm=False` so dangerous actions must be approved in the UI modal before execution.
- **Launcher Configuration** (`src/ui_app/launcher.py`):
  - Expanded native WebView2 window to widescreen command center dimensions (`1240x820`).
- **Test Suite**:
  - `tests/test_v2_ui_server.py`: 7 automated tests covering status, history, activity, chat, and WebSocket confirmation flows. 100% passing.


## [Phase V2.6 - Everyday Personal Workflows & Productivity Routines] - 2026-10-29



### Added
- **Productivity Routines Engine** (`src/routines.py`):
  - Pre-built compound daily assistant routines with natural spoken feedback:
    1. **Morning Briefing** (`"Good morning"`, `"Start my workday"`):
       - Real-time system health checks (RAM load via native Win32, free disk space, uptime).
       - Recalls user's stored priorities, active tasks, and personal notes from `data/memory.json`.
       - Formats a natural spoken executive briefing.
    2. **Day Wrap-Up** (`"Wrap up my day"`, `"End workday"`):
       - Inspects Git repository (`git status --porcelain` and `git branch`) to alert on uncommitted/untracked code changes.
       - Summarizes today's operations count and most active tools from `data/audit.log`.
       - Reminds the user of pending items before signing off.
    3. **Focus Mode** (`"Focus mode"`, `"Deep work"`):
       - Engages a timed deep work session (customizable duration, e.g. 25m, 45m).
       - Persists session telemetry to `data/focus_sessions.json`.
       - Mutes unnecessary voice interruptions while standing by silently.
    4. **Topic Research** (`"Research topic X"`, `"Deep dive on X"`):
       - Synthesizes technical analysis with Gemini LLM reasoning (or structured synthesis offline).
       - Generates and writes a clean Markdown dossier to `data/research/research_<topic>.md`.
       - Provides a concise executive summary for spoken or visual feedback.
- **Daily Routines Tool Plugin** (`src/tools/daily_routines.py`):
  - First-class tool plugin with `PERMISSION_SAFE` integration.
  - Exposes natural language keywords and Gemini function declaration schemas in `src/tool_schemas.py`.
- **Test Suite**:
  - `tests/test_v2_routines.py`: 8 comprehensive unit tests covering morning briefing, Git inspection, focus logging, research file generation, tool metadata, and intent parser routing. 100% passing.


## [Phase V2.5 - Minimal Floating Desktop HUD / Status Overlay] - 2026-10-29


### Added
- **Desktop HUD & Arc Reactor Overlay** (`src/ui/hud_overlay.py`):
  - Sleek, borderless, semi-transparent floating desktop widget for Windows (`-alpha 0.92`, dark glass aesthetic).
  - Positioned non-intrusively in the bottom-right corner of the primary display, with smooth mouse-drag support across multi-monitor setups.
  - Four distinct animated visual states:
    - **IDLE**: Soft cyan breathing pulse (Jarvis standing by).
    - **LISTENING**: Concentric expanding waveforms & bright glowing audio rings.
    - **THINKING**: Amber rotating energy segment ring (Gemini & tool processing).
    - **SPEAKING**: Green dynamic equalizing audio waveform bars.
  - Dynamic Subtitle / Dialogue ribbon displaying real-time speech previews.
  - Live Hardware Telemetry: native Win32 `kernel32.GlobalMemoryStatusEx` integration measuring real-time physical RAM utilization without external pip dependencies.
  - Thread-safe command queue enabling non-blocking state updates from voice loops and background threads.
- **Voice Loop Lifecycle Integration** (`src/voice_loop.py`):
  - Automatically initializes floating HUD when voice mode starts.
  - Smoothly drives HUD transitions across Standby -> Wake/Hotkey Listening -> LLM Thinking -> Neural Speech -> Standby.
  - Dynamic personality switching reflects in HUD title and color tone.
  - Graceful thread-safe cleanup on exit.
- **Test Suite**:
  - `tests/test_v2_hud.py`: 7 comprehensive unit tests verifying HUD initialization, color palette completeness, queue-driven state transitions, telemetry updates, Windows memory sampling, and background thread execution. 100% passing.


## [Phase V2.4 - Offline Wake Word Engine & Push-to-Talk Hotkey] - 2026-10-29


### Added
- **Wake Word Engine** (`src/wake_detector.py`):
  - Low-power wake word spotting for *"Jarvis"*, *"Hey Jarvis"*, *"Friday"*, *"Hey Friday"*, *"Edith"*, and *"Spidy"*.
  - Compound single-breath command extraction (e.g., *"Jarvis, look at my screen"* activates, parses, and executes immediately without requiring repeated commands).
  - Background filtering: ignores ambient noise and conversation until addressed directly.
- **Push-to-Talk Windows Global Hotkey**:
  - System-wide native Win32 `RegisterHotKey` daemon (`Ctrl + Shift + Space`).
  - Activates Jarvis instantly from any background window or full-screen app without needing to speak a wake word.
  - Zero external pip package dependencies; uses native `ctypes` and `user32.dll`.
- **Voice Loop Upgrades** (`src/voice_loop.py`):
  - Upgraded voice loop to ambient standby mode with Stark acoustic wake chimes.
  - Non-blocking push-to-talk integration and graceful thread cleanup on shutdown.
- **Test Suite**:
  - `tests/test_v2_wake.py`: 7 comprehensive unit tests covering wake word extraction, single-breath compound commands, case-insensitivity, noise filtering, hotkey lifecycle, and thread safety. All passing.


## [Phase V2.3 - Multimodal Vision Eyes ("Look at My Screen")] - 2026-10-28

### Added
- **Multimodal Vision Agent** (`src/vision_agent.py`):
  - Integrates Gemini Multimodal Vision with SPIDY's `screen_capture.py` engine.
  - Inspects full desktop or active foreground window to answer natural visual questions.
  - Resolves UI errors, visible code bugs in terminals/IDEs, open documents, and website layouts.
  - Smart image downscaling (max dimension 1920) preserving crisp text while ensuring ultra-fast API transmission.
  - Offline local fallback: automatically switches to local OCR text extraction if cloud vision is unreachable.
- **New Vision Tool Plugin** (`src/tools/look_at_screen.py`):
  - `look_at_screen` (`PERMISSION_SAFE`) — Visually inspects the screen or active window with AI vision.
  - Keywords: `look at screen`, `look at my screen`, `inspect screen`, `check screen`, `analyze screen`, `see screen`.
  - Full schema representation in `src/tool_schemas.py` for autonomous LLM function calling.
- **Test Suite**:
  - `tests/test_v2_vision.py`: 7 comprehensive unit tests covering image preparation/downscaling, mocked Gemini vision responses, local OCR fallback, tool registration, execution, and intent routing. All passing.


## [Phase V2.2 - Conversational LLM Brain & Function Calling] - 2026-10-28

### Added
- **Conversational LLM Brain** (`src/llm_brain.py`):
  - Integrates Google Gemini (`gemini-3.5-flash-lite`, sub-1.5s latency) for intelligent conversational reasoning.
  - Multi-persona system prompts (J.A.R.V.I.S., F.R.I.D.A.Y., E.D.I.T.H.) addressing user respectfully ("Sir", "Boss").
  - Autonomous Function Calling: Gemini dynamically evaluates intent and chooses the right computer tool from all 38 registered tools.
  - Conversational context with natural spoken summary feedback.
  - Security Enforcement: Every LLM tool call validates SPIDY permission policies (`SAFE`, `CONFIRM`, `HIGH_RISK`, `BLOCKED`).
  - Graceful Hybrid Fallback: Seamlessly falls back to deterministic regex parser (`parse_intent`) if offline or unconfigured.
- **Dynamic Tool Schema Generator** (`src/tool_schemas.py`):
  - Auto-converts SPIDY tools from `ToolRegistry` into `google.genai` `FunctionDeclaration` schemas with parameter hints.
  - Adapts flexible parameter naming (`app_name`, `path`, `query`, `goal` -> canonical `target`).
- **Core Loop Upgrades**:
  - `src/voice_loop.py` and `src/main.py` upgraded to use `LLMBrain` for hands-free natural voice and CLI interactions.
- **Test Suite**:
  - `tests/test_v2_llm_brain.py`: 7 comprehensive unit tests covering tool schema building, parameter adaptation, persona prompts, mocked function calling execution, permission enforcement, and deterministic fallback. 100% passing.


## [Phase V2.1 - Neural Voice Engine & Personality Synthesis] - 2026-10-28

### Added
- **Neural Voice Engine** (`src/voice_engine.py`):
  - High-fidelity streaming speech synthesis powered by `edge-tts` (zero API key needed).
  - Personality profiles with tailored voices and honorifics:
    - **JARVIS**: `en-GB-RyanNeural` (calm, British conversational assistant, "Sir").
    - **FRIDAY**: `en-IE-EmilyNeural` (crisp, tactical Irish assistant, "Boss").
    - **EDITH**: `en-US-AriaNeural` (tactical system assistant).
    - **SPIDY**: `en-US-GuyNeural` (friendly modern assistant).
  - Seamless in-memory MP3 decoding via `miniaudio` and playback via `sounddevice`.
  - Automatic fallback to offline `pyttsx3` when disconnected or during network delays.
  - Disk caching (`data/audio_cache/`) with MD5 hashing for instant zero-latency speech repetition.
  - Speech sanitizer that strips markdown, resolves paths to friendly names, and condenses verbosity for natural conversation.
  - Dynamic runtime personality switching (e.g., "switch to friday", "switch to jarvis").
- **Futuristic Audio Cues** (`src/audio_cues.py`):
  - Pure harmonic synthesis of sci-fi sound effects:
    - `wake`: Ascending dual-tone Stark chime (587Hz -> 880Hz).
    - `confirm`: Crisp tactical blip (1046Hz -> 1318Hz).
    - `done`: Harmonic success chord (C-E-G triad).
    - `error`: Subdued low warning tone.
    - `listening`: Soft prompt ping.
  - Thread-safe, non-blocking asynchronous playback with zero external asset dependencies.
- **Voice Loop Integration** (`src/voice_loop.py`):
  - Upgraded voice loop to use `voice_engine` and `audio_cues`.
  - Audio cue triggers on wake, confirmation prompts, tool execution success, and errors.
- **Test Suite**:
  - `tests/test_v2_voice.py`: 10 comprehensive unit tests covering cue synthesis, WAV integrity, personality profiles, text sanitization, cache indexing, and voice confirmation. 100% passing.


## [Hands-Free Voice Mode & Universal Command Matching] - 2026-10-25

### Added
- **100% Hands-Free Voice Assistant Mode**:
  - `src/voice_loop.py` — continuous voice loop with microphone listening, Google Web Speech API recognition, dynamic noise threshold calibration, and pyttsx3 spoken feedback.
  - Hands-free voice confirmation for protected tools (`PERMISSION_CONFIRM` and `PERMISSION_HIGH_RISK`): prompts the user aloud and listens for spoken "yes/no/cancel".
  - Dedicated entrypoint `src/voice_main.py` to start SPIDY completely by voice commands with zero keyboard typing.
  - Voice flag `--voice` and `-v` added to `src/main.py`, as well as `voice` command in console.
- **Universal Flexible Command Matching**:
  - `src/intent_parser.py` upgraded with token-based indexing:
    - Any case: lowercase, UPPERCASE, Title Case, or mixed case (`OPEN BROWSER`, `open browser`, `Open Browser`).
    - With or without underscores, spaces, or hyphens (`speech_to_text`, `speech to text`, `speech-to-text`).
    - Automatic inclusion of canonical tool names and stripped `get_` names.
    - Parameter paths and filenames with underscores (e.g. `read_file C:\path\my_file.py`) preserved intact.
- **Test Suite**: `tests/test_flexible_and_voice.py` — comprehensive unit tests for all variations and voice helpers. All 309 tests passing.

## [Phase 10 - Multi-Step Computer Use] - 2026-10-25

### Added
- **Task Planner**: `src/task_planner.py` — parses natural-language goals into ordered `Plan` / `TaskStep` lists. 9 goal templates (demo, git, screen, files, web, memory, RAG, open-app, generic). Each step supports retry policy, fallback tool, result key for context storage, and condition expressions.
- **Task Runner**: `src/task_runner.py` — executes plans against the ToolRegistry with:
  - **Sequential execution** with per-step progress callbacks
  - **5 step types**: ACTION, VERIFY, BRANCH, LOOP, WAIT
  - **Retry** with configurable `max_retries` and `retry_delay_s` per step
  - **Fallback tool** invoked when all retries are exhausted
  - **Error recovery**: failed steps log and continue (plan does not abort)
  - **VERIFY** steps evaluate Python expressions in shared context; stop plan on failure
  - **BRANCH** steps evaluate conditions and jump to arbitrary step indices
  - **LOOP** steps repeat inner step lists N times
  - **Pause / resume** via `threading.Event` (thread-safe)
  - **Cancellation** via `threading.Event` — graceful mid-wait interrupt
  - **RunReport**: structured result with per-step status, output, retry count, elapsed time
- **Task Manager**: `src/task_manager.py` — module-level singleton managing background task threads:
  - `submit(plan, registry)` — run plan in daemon thread; returns task_id
  - `run_inline(plan, registry)` — synchronous execution for REPL / tests
  - `cancel / pause / resume` — thread-safe task control
  - `status / report / drain_progress` — inspect running and completed tasks
  - `cleanup_done()` — remove finished tasks from memory
- **2 new tool plugins**:
  - `run_task` (CONFIRM) — accepts a natural-language goal, plans it, and executes it autonomously with live progress output. Keywords: `run task`, `execute task`, `multi step task`, etc.
  - `task_status` (SAFE) — list all tasks, show per-task report, cancel / pause / resume by task_id. Keywords: `task status`, `list tasks`, `cancel task`, etc.
- **Test suite**: `tests/test_phase10_tasks.py` — 78 tests across 7 test classes covering planner, runner, manager, tool plugins, intent routing, tool discovery, and end-to-end integration.

### Design Decisions
- **No LLM required for planning**: Rule-based keyword-pattern matching selects deterministic plan templates, keeping planning fast, offline, and predictable.
- **Continue-on-failure recovery**: Failed ACTION steps log and continue rather than aborting the whole plan, maximising the number of steps completed in partial-success scenarios.
- **Shared context dict**: Steps store `result.data` or `result.message` in a per-run context dict keyed by `result_key`; VERIFY and BRANCH steps evaluate expressions against this context.
- **Thread-safe background tasks**: Daemon threads with `threading.Event` primitives avoid blocking the REPL while long-running task sequences execute.
- **38 total tools**: `run_task` + `task_status` added to existing 36.

## [Phase 9 - Screen Understanding] - 2026-10-22


### Added
- **Screen capture engine**: `src/screen_capture.py` — captures full desktop, active window, and arbitrary bounding box regions via Win32 GDI BitBlt and Pillow ImageGrab fallback. Automatic filename generation with microsecond timestamps and auto-cleanup retaining the most recent 50 screenshots in `data/screenshots/`.
- **OCR engine**: `src/ocr_engine.py` — fully local optical character recognition powered by Windows built-in WinRT OCR (`Windows.Media.Ocr` via `winocr`). Provides structured line-level text extraction with bounding boxes, case-insensitive substring search, and text summaries.
- **UI inspector**: `src/ui_inspector.py` — detects and enumerates visible top-level windows (process name, HWND, geometry, z-order) and child UI controls (buttons, text fields, labels, list views, etc.) using ctypes Win32 API. Provides full screen structure representation.
- **4 new tool plugins**:
  - `screenshot` — Capture full desktop or active window and list saved screenshots (`take a screenshot`, `capture screen`, `screenshot window`).
  - `read_screen` — Extract all visible text from the desktop or active window via OCR (`read screen`, `read my screen`, `ocr screen`).
  - `describe_screen` — Overview of open windows, active window, resolution, and visible UI controls (`what is on my screen`, `describe screen`).
  - `find_on_screen` — Locate specific text, buttons, or controls using combined UI inspection and OCR (`find on screen Submit`, `find button OK`).
- **Dependencies**: `Pillow`, `winocr`
- **Test suite**: `tests/test_phase9_screen.py` — 43 tests covering screen capture, OCR engine, UI inspector, tool plugins, intent routing, and security permissions. All 225 test suite tests passing.

### Design Decisions
- **Rock-solid capture**: Win32 GDI BitBlt as primary capture method avoids failures in background and locked sessions.
- **Non-blocking OCR**: ThreadPool execution prevents event-loop collisions with async WinRT operations.
- **Safe permissions**: All 4 screen understanding tools are marked `PERMISSION_SAFE` (read-only desktop inspection).
- **Data privacy**: Screenshots are saved locally only (`data/screenshots/` excluded in `.gitignore`), no network calls.

## [Phase 8 - Personal RAG] - 2026-10-17

### Added
- **Document parsers**: `src/rag_parsers.py` — extracts plain text from TXT, Markdown, PDF (via pypdf), DOCX (via python-docx), and XLSX (via openpyxl). Enforces 10 MB file-size limit.
- **RAG document store**: `src/rag_store.py` — JSON-backed index (`data/rag_index.json`) with document metadata, content-hash deduplication, and chunk storage (`data/rag_chunks/`). Capped at 1,000 documents.
- **RAG engine**: `src/rag_engine.py` — sentence-aware text chunking (2,000 chars, 250 overlap), TF-IDF vectorization via scikit-learn, cosine-similarity search, and incremental indexing pipeline.
- **3 new tool plugins**:
  - `index_documents` — Index files or folders for RAG search (e.g. `index documents C:\SPIDY`)
  - `ask_documents` — Query indexed documents with natural language (e.g. `ask documents what are permissions`)
  - `manage_index` — List, delete, re-index, or clear indexed documents (e.g. `list indexed`, `clear index`)
- **New dependencies**: pypdf, python-docx, openpyxl, scikit-learn (+ numpy, scipy, joblib, lxml)
- **Test suite**: `tests/test_phase8_rag.py` — 41 tests covering parsers, chunking, store CRUD, engine pipeline, tool plugins, integration, and intent routing. 100% pass rate.

### Design Decisions
- **Fully local**: TF-IDF embeddings via scikit-learn — no API keys or network calls needed.
- **Incremental indexing**: Content-hash based — unchanged files are skipped on re-index.
- **Source references**: Every search result cites the source filename and chunk number.
- **Security**: Only files within `ALLOWED_ROOTS` can be indexed. Path traversal blocked. CONFIRM permission for index/delete operations.

## [Phase 4 - Memory & Context] - 2026-09-03

### Added
- **Persistent memory store**: `src/memory_store.py` — JSON-backed local storage (`data/memory.json`) with save, search, list, delete, and clear operations. Auto-categorises memories as `general`, `project`, `preference`, or `entity`. Capped at 500 memories.
- **3 new tool plugins**:
  - `remember` — Store explicit user memories (e.g. `remember that SPIDY is in C:\SPIDY`)
  - `recall` — Search, list, or filter memories by category (e.g. `my memories`, `recall SPIDY`)
  - `forget` — Delete by ID, by text search, or clear all (e.g. `forget everything`)
- **Short-term session memory**: Last 10 interactions tracked in-memory. Type `history` to view.
- **Intent parser enhancement**: Colon-separator support (e.g. `remember this: my name is Pavan`)
- **Test suite**: `tests/test_phase4_memory.py` — 18 tests covering memory store, tools, intents, permissions, and session history.

## [Phase 3 - Read-Only Filesystem] - 2026-09-02

### Added
- **4 new tool plugins** for inspecting the filesystem safely:
  - `find_files` — Search for files by name or glob pattern within allowed directories.
  - `file_metadata` — Get metadata (size, type, created/modified dates, path) about a file.
  - `read_file` — Read text file contents with safety limits (500 lines, 50 KB, binary blocking).
  - `search_contents` — Perform grep-like text search inside files with line limits and match caps.
- **Security**: All Phase 3 tools inherit strict security, ensuring read-only operations, traversal blocking, and limitation to `ALLOWED_ROOTS`.
- **Test suite**: Added `tests/test_phase3_tools.py` covering all new tools, intent routing, and security.

### Fixed
- **Filesystem containment**: Normalized allowed-root checks now use path-aware containment and preserve Windows case-insensitive behavior.
- **Symlink safety**: File discovery and content searching exclude file symlinks whose targets resolve outside an allowed root.
- **Search limits**: Text searches now enforce the documented 1,000-match maximum, including when a single file contains many matches, and skip extensionless binary content.

## [Phase 2 - Multiple Safe Tools] - 2026-09-01

### Added
- **Plugin-based tool architecture**: `tool_base.py` with `Tool` ABC, `ToolResult` dataclass, and `ToolRegistry` with auto-discovery from `tools/` directory.
- **Intent parser**: `intent_parser.py` with verb stripping, keyword matching, parameter extraction, and synonym support.
- **6 tool plugins** auto-discovered from `src/tools/`:
  - `open_application` — Launch allowlisted Windows applications (Notepad, VS Code, Calculator, File Explorer, Terminal)
  - `get_system_info` — OS, hostname, CPU, RAM, disk usage, uptime via ctypes Win32 API
  - `get_active_window` — Foreground window title and process name via Win32 API
  - `list_directory` — List files/folders with security-enforced allowed roots and path traversal blocking
  - `open_folder` — Open a folder in File Explorer with same security restrictions
  - `window_management` — Minimize, maximize, close, restore windows by title via Win32 API
- **Security**: Allowed-roots enforcement for filesystem tools, path traversal blocking, permission levels (SAFE/CONFIRM)
- **Test suite**: `tests/test_tool_base.py`, `tests/test_intent_parser.py`, `tests/test_tools.py`

### Changed
- Refactored `src/main.py` to be a pure agent loop with zero tool-specific code
- Extracted open_application logic from main.py into `src/tools/open_application.py`

## [Phase 1 - MVP Agent Core] - 2026-09-01

### Added
- Dynamic Windows application path resolution supporting `calc.exe` for Calculator, `code.cmd` / `%LOCALAPPDATA%` for VS Code, `powershell.exe` / `wt.exe` for Terminal, `explorer.exe` for File Explorer, and `notepad.exe` for Notepad.
- Flexible natural language intent parsing with support for aliases (`calc`, `code`, `powershell`, `vs code`, `vscode`, `explorer`) and action verbs (`open`, `launch`, `start`, `run`).
- Structured tool registry with tool permissions (`CONFIRM` level requirement for application launching).
- Application-enforced security allowlist preventing execution of unauthorized binaries (e.g. `chrome`, `malware.exe`).
- Structured audit logging formatting `[TIMESTAMP] CMD: 'command' | TOOL: tool_name | PERMISSION: status -> RESULT: result` appended to `data/audit.log`.
- Unit tests (`src/test_main.py`), function tests (`test_functions.py`), and interactive subprocess tests (`test_interaction.py`) with 100% pass rate.

### Fixed
- Resolved `FileNotFoundError` issues for Calculator, VS Code, and Terminal launching on Windows.
