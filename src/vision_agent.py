# src/vision_agent.py
"""
SPIDY Multimodal Vision Agent

Connects SPIDY's screen capture engine directly to Google Gemini's multimodal
vision cortex.

Features:
- "Look at my screen": inspects full desktop or active window
- Analyzes code errors in terminals, IDEs, browser forms, and UI layouts
- Smart compression: downscales 4K/2K screens to crisp 1080p for fast transmission
- Privacy safeguard: Only captures and sends images on explicit user request
- Offline fallback: Uses local OCR engine when disconnected
"""

import os
import sys
import pathlib
from typing import Optional, Tuple
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))

import screen_capture
from ocr_engine import extract_text
import window_inspector

# Load .env if present
_env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
if os.path.exists(_env_path):
    try:
        with open(_env_path, "r", encoding="utf-8") as _f:
            for _line in _f:
                _s = _line.strip()
                if _s and not _s.startswith("#") and "=" in _s:
                    _k, _v = _s.split("=", 1)
                    if _k.strip() not in os.environ:
                        os.environ[_k.strip()] = _v.strip().strip('"').strip("'")
    except Exception:
        pass

try:
    from google import genai
    from google.genai import types
    GEMINI_VISION_AVAILABLE = True
except ImportError:
    GEMINI_VISION_AVAILABLE = False


VISION_SYSTEM_INSTRUCTION = (
    "You are SPIDY, the user's razor-sharp, highly intelligent personal AI assistant on Windows. "
    "Address the user as 'Sir'. "
    "CRITICAL LOGIC & RELEVANCE RULES: "
    "1. Answer ONLY what the user asked directly. Do NOT volunteer unsolicited summaries of unrelated background apps, open browser tabs, or code workspaces. "
    "2. If the user asks about messages (e.g. WhatsApp, Slack, Teams), give ONLY the message content and sender directly. "
    "3. If the user asks about an error, state ONLY the error and how to fix it. "
    "4. Do NOT recite what other applications are open (like 'You have Chrome open next to your IDE') unless the user explicitly asked 'what is on my screen?' or 'what apps are open?'. "
    "5. Do NOT add unsolicited offers or conversational filler (like 'Shall I draft a reply?'). State the answer cleanly, accurately, and stop."
)


def _prepare_image_for_vlm(image_path: str, max_dimension: int = 1920) -> Image.Image:
    """Load and optionally downscale image to ensure fast API round-trip while preserving text readability."""
    img = Image.open(image_path)
    # Convert RGBA to RGB if needed
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")

    width, height = img.size
    if width > max_dimension or height > max_dimension:
        img.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)
    return img


def inspect_screen(
    user_question: str = "What is on my screen? Point out any open apps, errors, or key information.",
    target: str = "full",
    personality: str = "spidy",
) -> str:
    """
    Capture the screen or active window and analyze it with Gemini Multimodal Vision.
    target: 'full' for entire desktop, 'window' for active foreground window.
    """
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    model_name = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")

    # Step 0: Gather background applications and open windows
    desktop_summary = window_inspector.get_desktop_summary(include_spidy=False)

    # Step 1: Capture screenshot (revealing real desktop if SPIDY HUD is covering)
    window_title = "Desktop"
    spidy_hwnd = None
    try:
        import ctypes
        user32 = ctypes.windll.user32
        fg = user32.GetForegroundWindow()
        buf = ctypes.create_unicode_buffer(260)
        user32.GetWindowTextW(fg, buf, 260)
        fg_title = buf.value

        if "SPIDY" in fg_title and "Command Center" in fg_title:
            spidy_hwnd = fg
            user32.ShowWindow(spidy_hwnd, 0)  # SW_HIDE
            import time
            time.sleep(0.08)

        if target.lower() in ("window", "active", "active_window") and not spidy_hwnd:
            filepath, window_title = screen_capture.capture_active_window()
        else:
            filepath = screen_capture.capture_full_screen()
    except Exception as e:
        return f"Unable to capture screen at this time, Sir. {e}"
    finally:
        if spidy_hwnd:
            try:
                user32.ShowWindow(spidy_hwnd, 5)  # SW_SHOW
                user32.SetForegroundWindow(spidy_hwnd)
            except Exception:
                pass

    # Step 2: Multimodal Gemini Analysis
    if GEMINI_VISION_AVAILABLE and api_key:
        try:
            client = genai.Client(api_key=api_key)
            img = _prepare_image_for_vlm(filepath)

            prompt = (
                f"USER QUESTION / DIRECTIVE: '{user_question}'\n\n"
                f"Background system window inventory (reference only, do not narrate unless asked):\n{desktop_summary}\n\n"
                "INSTRUCTIONS:\n"
                "- Examine the screen image and answer the user's specific question directly and concisely.\n"
                "- Provide ONLY the information requested. Do not narrate unrelated background apps or windows.\n"
                "- No conversational filler or unsolicited follow-up offers."
            )

            response = client.models.generate_content(
                model=model_name,
                contents=[img, prompt],
                config=types.GenerateContentConfig(
                    system_instruction=VISION_SYSTEM_INSTRUCTION,
                    temperature=0.2,
                ),
            )
            if response.text:
                return response.text.strip()
        except Exception as e:
            print(f"[Vision Notice]: Cloud vision unavailable ({e}), using local OCR fallback.")

    # Step 3: Offline Fallback (Desktop Windows + Local OCR)
    try:
        ocr_text = extract_text(filepath)
        ocr_preview = ""
        if ocr_text and ocr_text.strip():
            ocr_preview = " ".join(ocr_text.split()[:40])

        ans = f"Sir, here is what is currently running on your desktop:\n{desktop_summary}"
        if ocr_preview:
            ans += f"\n\nVisible on screen: {ocr_preview}..."
        return ans
    except Exception as e:
        return f"Sir, here is what is running on your desktop:\n{desktop_summary}"
