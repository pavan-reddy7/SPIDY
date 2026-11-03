# src/voice_loop.py
"""
SPIDY Hands-Free Voice Command Loop

Allows 100% voice-driven interaction with zero keyboard typing:
- Offline Wake Word Detection: Sits in background listening for 'Spidy', 'Hey Spidy', 'Friday', 'Edith'
- Push-to-Talk Global Windows Hotkey: Ctrl + Shift + Space
- Continuous multi-turn conversational reasoning via Google Gemini LLM Brain
- Autonomous Function Calling over 39 tools (including Vision and Screen understanding)
- High-fidelity Neural TTS via VoiceEngine (SPIDY British accent)
- Futuristic Stark sci-fi audio cues for wake, confirm, done, error
"""

import os
import re
import sys
import threading
import time

# Ensure parent directory is in path
sys.path.insert(0, os.path.dirname(__file__))

from logger import log_event
from tool_base import (
    ToolRegistry,
    PERMISSION_SAFE,
    PERMISSION_CONFIRM,
    PERMISSION_HIGH_RISK,
    PERMISSION_BLOCKED,
)
from intent_parser import parse_intent
from audio_cues import play_cue
import voice_engine
from llm_brain import LLMBrain
from wake_detector import WakeWordDetector, GlobalHotkeyListener

try:
    from ui.hud_overlay import (
        start_hud_background,
        STATE_IDLE,
        STATE_LISTENING,
        STATE_THINKING,
        STATE_SPEAKING,
    )
    HUD_AVAILABLE = True
except ImportError:
    HUD_AVAILABLE = False


try:
    import speech_recognition as sr
    SPEECH_AVAILABLE = True
except ImportError:
    SPEECH_AVAILABLE = False


# Auto-confirm protected actions with 'yes' by default (no yes/no voice confirmation prompt)
AUTO_CONFIRM = os.environ.get("SPIDY_AUTO_CONFIRM", "true").lower() in ("true", "1", "yes")

# Wake word & hotkey configuration
REQUIRE_WAKE_WORD = os.environ.get("SPIDY_REQUIRE_WAKE_WORD", "true").lower() in ("true", "1", "yes")
HOTKEY_ENABLED = os.environ.get("SPIDY_HOTKEY_ENABLED", "true").lower() in ("true", "1", "yes")
ENABLE_HUD = os.environ.get("SPIDY_HUD_ENABLED", "true").lower() in ("true", "1", "yes")


def speak(text: str, rate: int = 165) -> None:
    """Speak text aloud using high-fidelity neural voice engine with local fallback."""
    voice_engine.speak(text)


def speak_with_barge_in(
    text: str,
    recognizer: "sr.Recognizer | None" = None,
    microphone: "sr.Microphone | None" = None,
    hotkey_event: "threading.Event | None" = None,
    hud: object | None = None,
) -> bool:
    """
    Speak text aloud with barge-in interruption detection (Milestone 2).
    Interruptible via:
    1. Hotkey (Ctrl+Shift+Space)
    2. Vocal barge-in ('stop', 'spidy', 'cancel', or continuous speech)
    Returns True if interrupted, False if speech completed naturally.
    """
    engine = voice_engine.get_voice_engine()
    clean_text = engine.sanitize_for_speech(text)
    if not clean_text:
        return False

    interrupted = threading.Event()

    engine.speak(clean_text, async_play=True)
    time.sleep(0.04)

    stop_listener = None
    if recognizer and microphone and SPEECH_AVAILABLE:
        def _barge_callback(r, audio):
            if not engine.is_speaking:
                return
            try:
                heard = r.recognize_google(audio, language="en-US").lower()
                stop_words = {"stop", "spidy", "friday", "wait", "hold", "cancel", "quiet", "shh", "silence", "pause"}
                tokens = set(re.findall(r'\b\w+\b', heard))
                if stop_words.intersection(tokens) or len(tokens) >= 2:
                    print(f"\n[Barge-In Interruption Detected: '{heard}']")
                    interrupted.set()
                    engine.stop_speaking()
            except Exception:
                pass

        try:
            stop_listener = recognizer.listen_in_background(microphone, _barge_callback, phrase_time_limit=2.5)
        except Exception:
            stop_listener = None

    try:
        while engine.is_speaking:
            if hotkey_event and hotkey_event.is_set():
                print("\n[Barge-In Interruption via Hotkey]")
                interrupted.set()
                engine.stop_speaking()
                break
            if interrupted.is_set():
                break
            time.sleep(0.04)
    finally:
        if stop_listener:
            try:
                stop_listener(wait_for_stop=False)
            except Exception:
                pass

    return interrupted.is_set()


def _sanitize_for_tts(text: str) -> str:
    """Format text for natural, pleasant speech."""
    return voice_engine.get_voice_engine().sanitize_for_speech(text)


def _make_spoken_summary(message: str) -> str:
    """Generate a concise 1-2 sentence spoken summary for tool results."""
    if not message:
        return "Done."
    lines = [line.strip() for line in message.splitlines() if line.strip()]
    if not lines:
        return "Done."

    # First line usually contains the summary
    summary = lines[0]
    if len(summary) > 160:
        summary = summary[:157] + "..."
    return _sanitize_for_tts(summary)


def listen_for_phrase(
    recognizer: "sr.Recognizer",
    source: "sr.AudioSource",
    timeout: float | None = 6.0,
    phrase_time_limit: float = 12.0,
) -> str | None:
    """
    Listen to the microphone and transcribe spoken audio.
    Returns recognized text or None if silence / not understood.
    """
    if not SPEECH_AVAILABLE:
        return None

    try:
        audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
        text = recognizer.recognize_google(audio, language="en-US")
        return text.strip()
    except sr.WaitTimeoutError:
        return None
    except sr.UnknownValueError:
        return None
    except sr.RequestError as e:
        print(f"[Speech Service Notice]: {e}")
        return None
    except Exception:
        return None


def confirm_by_voice(
    tool_name: str,
    permission_level: str,
    recognizer: "sr.Recognizer",
    source: "sr.AudioSource",
) -> bool:
    """
    Hands-free voice confirmation: asks the user aloud and listens for voice answer.
    Accepts: 'yes', 'yeah', 'yep', 'sure', 'confirm', 'go ahead', 'ok', etc.
    Rejects: 'no', 'cancel', 'stop', 'abort', or silence.
    """
    risk_text = "high risk " if permission_level == PERMISSION_HIGH_RISK else ""
    play_cue("confirm")
    speak(f"About to run {risk_text}{tool_name.replace('_', ' ')}. Say yes to continue, or no to cancel.")

    # Listen up to 8 seconds for the user's voice reply
    start_time = time.time()
    while time.time() - start_time < 8.0:
        print("[Listening for confirmation: say 'yes' or 'no']...")
        reply = listen_for_phrase(recognizer, source, timeout=4.0, phrase_time_limit=4.0)
        if not reply:
            continue

        print(f"Heard: '{reply}'")
        tokens = set(re.findall(r'\b\w+\b', reply.lower()))
        positive = {"yes", "yeah", "yep", "sure", "confirm", "proceed", "continue", "ok", "okay", "run", "do"}
        negative = {"no", "nope", "cancel", "stop", "abort", "don't", "dont", "nevermind"}

        if positive.intersection(tokens):
            play_cue("confirm")
            speak("Proceeding.")
            return True
        if negative.intersection(tokens):
            play_cue("error")
            speak("Action cancelled.")
            return False

    play_cue("error")
    speak("No confirmation heard. Action cancelled.")
    return False


def run_voice_loop(registry: ToolRegistry, session_history: list[dict] | None = None) -> None:
    """
    Run continuous hands-free voice loop with Wake Word and Push-to-Talk hotkey.
    Completely operates via microphone input and speaker output.
    """
    if session_history is None:
        session_history = []

    if not SPEECH_AVAILABLE:
        print("\n[ERROR] SpeechRecognition package is not installed.")
        print("Please install with: pip install SpeechRecognition PyAudio\n")
        return

    recognizer = sr.Recognizer()
    recognizer.energy_threshold = 300
    recognizer.dynamic_energy_threshold = True

    try:
        microphone = sr.Microphone()
    except Exception as e:
        print(f"\n[ERROR] Unable to access microphone: {e}\n")
        return

    engine = voice_engine.get_voice_engine()
    personality_title = engine.personality.upper()
    brain = LLMBrain(registry, personality=engine.personality)
    wake_detector = WakeWordDetector()

    # Push-to-Talk Hotkey Setup (Ctrl + Shift + Space)
    hotkey_event = threading.Event()

    def _on_hotkey_pressed():
        print("\n[Push-to-Talk Hotkey Activated (Ctrl+Shift+Space)]")
        if engine.is_speaking:
            print("[Barge-In: Speech interrupted by hotkey]")
            engine.stop_speaking()
        play_cue("wake")
        hotkey_event.set()

    hotkey_listener = GlobalHotkeyListener(callback=_on_hotkey_pressed)
    if HOTKEY_ENABLED:
        registered = hotkey_listener.start()
        hotkey_msg = "Ctrl + Shift + Space (Active)" if registered else "Disabled"
    else:
        hotkey_msg = "Disabled"

    # Minimal Sci-Fi Desktop HUD Overlay Setup
    hud = None
    if ENABLE_HUD and HUD_AVAILABLE:
        try:
            hud = start_hud_background(title=personality_title, initial_state=STATE_IDLE)
            hud_msg = "Active (Floating Arc Reactor)"
        except Exception as e:
            hud_msg = f"Disabled ({e})"
            hud = None
    else:
        hud_msg = "Disabled"

    print("\n=======================================================")
    print(f"   SPIDY [{personality_title}] AMBIENT VOICE ASSISTANT     ")
    print("=======================================================")
    print(f"  * Wake Words: {', '.join(wake_detector.wake_words[:4])} (or say 'Hey Spidy')")
    print(f"  * Push-to-Talk Hotkey: {hotkey_msg}")
    print(f"  * Floating Desktop HUD: {hud_msg}")
    print("  * Powered by Google Gemini LLM Brain + Multimodal Vision Eyes")
    print("  * Say 'exit', 'quit', or 'goodbye' to quit voice mode")
    print("  * Press Ctrl+C in terminal anytime to interrupt")
    print("=======================================================\n")

    play_cue("wake")
    if hud:
        hud.set_state(STATE_SPEAKING, subtitle=f"{engine.personality.capitalize()} online.")
    speak(f"{engine.personality.capitalize()} online and standing by, Sir.")
    if hud:
        hud.set_state(STATE_IDLE, subtitle="Standing by, Sir.")


    try:
        with microphone as source:
            print("[Calibrating for ambient background noise...]")
            try:
                recognizer.adjust_for_ambient_noise(source, duration=0.8)
                print("[Calibration complete. Ready!]")
            except Exception:
                pass

            while True:
                try:
                    command_to_process = ""

                    # Check if push-to-talk hotkey was pressed
                    if hotkey_event.is_set():
                        hotkey_event.clear()
                        play_cue("listening")
                        if hud:
                            hud.set_state(STATE_LISTENING, subtitle="Listening for command...")
                        print(f"\n[{personality_title} is listening for your command...]")
                        spoken = listen_for_phrase(recognizer, source, timeout=6.0, phrase_time_limit=12.0)
                        if spoken:
                            command_to_process = spoken
                        else:
                            if hud:
                                hud.set_state(STATE_IDLE, subtitle="Standing by, Sir.")
                            continue

                    else:
                        # Ambient listening for wake word or command
                        print(f"\n[Standing by: Say 'Hey Spidy' or press Ctrl+Shift+Space...]")
                        spoken_text = listen_for_phrase(recognizer, source, timeout=5.0, phrase_time_limit=8.0)

                        if not spoken_text:
                            continue

                        if REQUIRE_WAKE_WORD:
                            has_wake, wake_word, remainder = wake_detector.extract_wake_word(spoken_text)
                            if not has_wake:
                                # Not addressed to the assistant — ignore background noise
                                continue

                            play_cue("wake")
                            if hud:
                                hud.set_state(STATE_LISTENING, subtitle=f"Wake: '{wake_word}' detected...")
                            print(f"\n>>> [Wake Word Detected: '{wake_word}']")

                            if remainder:
                                # Compound single-breath command: e.g. "Spidy, look at my screen"
                                command_to_process = remainder
                            else:
                                # User just said "Spidy" — prompt and listen for their request
                                play_cue("listening")
                                if hud:
                                    hud.set_state(STATE_LISTENING, subtitle="Listening for command...")
                                print(f"[{personality_title} is listening for your command...]")
                                followup = listen_for_phrase(recognizer, source, timeout=6.0, phrase_time_limit=12.0)
                                if not followup:
                                    if hud:
                                        hud.set_state(STATE_SPEAKING, subtitle="Standing by.")
                                    speak("I am here whenever you need me, Sir.")
                                    if hud:
                                        hud.set_state(STATE_IDLE, subtitle="Standing by, Sir.")
                                    continue
                                command_to_process = followup
                        else:
                            command_to_process = spoken_text

                    if not command_to_process:
                        continue

                    print(f"\n>>> Command: '{command_to_process}'")
                    lower_text = command_to_process.lower().strip()

                    # Voice exit commands
                    if lower_text in {"exit", "quit", "goodbye", "bye", "stop listening", "shut down"}:
                        play_cue("done")
                        if hud:
                            hud.set_state(STATE_SPEAKING, subtitle="Good-bye, Sir.")
                        speak("Good-bye! Have a productive day, Sir.")
                        print("Exiting voice mode.")
                        break

                    # Voice personality change commands (e.g. "switch to friday", "switch to jarvis")
                    switch_match = re.match(r"(?:switch to|change to|activate)\s+(jarvis|friday|edith|spidy)", lower_text)
                    if switch_match:
                        target_p = switch_match.group(1)
                        if engine.set_personality(target_p):
                            brain.personality = target_p
                            personality_title = engine.personality.upper()
                            play_cue("confirm")
                            if hud:
                                hud.title_text = target_p.upper()
                                hud.set_state(STATE_SPEAKING, subtitle=f"{target_p.capitalize()} personality active.")
                            speak(f"{target_p.capitalize()} personality activated.")
                            if hud:
                                hud.set_state(STATE_IDLE, subtitle="Standing by, Sir.")
                            continue

                    # Voice history
                    if lower_text in {"history", "recent actions", "what did we do"}:
                        if session_history:
                            last = session_history[-1]
                            msg = f"Last action was {last.get('tool', 'a command')}: {last.get('result', '')}"
                        else:
                            msg = "No actions have been executed yet in this session."
                        if hud:
                            hud.set_state(STATE_SPEAKING, subtitle=msg[:35])
                        speak(msg)
                        if hud:
                            hud.set_state(STATE_IDLE, subtitle="Standing by, Sir.")
                        continue

                    # Process with LLM Brain (Function Calling + Multimodal Vision + Memory)
                    if hud:
                        hud.set_state(STATE_THINKING, subtitle=f"Thinking: {command_to_process[:26]}...")
                    play_cue("confirm")
                    res = brain.process(
                        command_to_process,
                        on_confirm=lambda tool_name, perm: confirm_by_voice(tool_name, perm, recognizer, source),
                        auto_confirm=AUTO_CONFIRM,
                    )

                    if res.success:
                        play_cue("done")
                    else:
                        play_cue("error")

                    if hud:
                        hud.set_state(STATE_SPEAKING, subtitle=_sanitize_for_tts(res.response_text)[:35])

                    interrupted = speak_with_barge_in(
                        res.response_text,
                        recognizer=recognizer,
                        microphone=source,
                        hotkey_event=hotkey_event,
                        hud=hud,
                    )

                    if interrupted:
                        play_cue("listening")
                        if hud:
                            hud.set_state(STATE_LISTENING, subtitle="Interrupted — listening...")
                    else:
                        if hud:
                            hud.set_state(STATE_IDLE, subtitle="Standing by, Sir.")


                    # Audit Log
                    log_event(
                        command_to_process,
                        res.response_text if res.success else f"error: {res.response_text}",
                        tool_name=res.tool_name,
                        permission="GRANTED" if res.success else "DENIED",
                    )

                    # Session history
                    summary = res.response_text[:117] + "..." if len(res.response_text) > 120 else res.response_text
                    session_history.append({
                        "input": command_to_process,
                        "tool": res.tool_name or "conversation",
                        "result": summary,
                    })
                    while len(session_history) > 10:
                        session_history.pop(0)

                except KeyboardInterrupt:
                    speak("Voice mode stopped.")
                    print("\nVoice mode interrupted.")
                    break
                except Exception as e:
                    print(f"[Error in voice loop]: {e}")
                    continue
    finally:
        if HOTKEY_ENABLED:
            hotkey_listener.stop()
        if hud:
            try:
                hud.close()
            except Exception:
                pass



if __name__ == "__main__":
    from tool_base import ToolRegistry
    import pathlib

    reg = ToolRegistry()
    tools_path = pathlib.Path(__file__).resolve().parent / "tools"
    reg.discover(tools_path)
    run_voice_loop(reg)
