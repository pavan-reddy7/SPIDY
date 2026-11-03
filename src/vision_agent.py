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
    "You are J.A.R.V.I.S., Tony Stark's personal AI assistant, inspecting the user's computer screen. "
    "Address the user as 'Sir'. "
    "Tone: Crisp, intelligent, witty, and observant. "
    "Focus on what is directly relevant to the user's question (e.g. error messages, active application, "
    "code syntax, or layout). Provide direct, actionable answers in 1 to 3 concise spoken sentences."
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

    # Step 1: Capture screenshot
    window_title = "Desktop"
    try:
        if target.lower() in ("window", "active", "active_window"):
            filepath, window_title = screen_capture.capture_active_window()
        else:
            filepath = screen_capture.capture_full_screen()
    except Exception as e:
        return f"Unable to capture screen at this time, Sir. {e}"

    # Step 2: Multimodal Gemini Analysis
    if GEMINI_VISION_AVAILABLE and api_key:
        try:
            client = genai.Client(api_key=api_key)
            img = _prepare_image_for_vlm(filepath)

            prompt = (
                f"The user asks: '{user_question}'\n"
                f"Active window title: '{window_title}'\n"
                "Examine this screen snapshot and give a clear, direct, and helpful answer."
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

    # Step 3: Offline Fallback (Local OCR text extraction)
    try:
        ocr_text = extract_text(filepath)
        if not ocr_text or not ocr_text.strip():
            return f"I can see your {window_title} window, Sir, but no visible text was detected."
        # Truncate for concise spoken response
        preview = " ".join(ocr_text.split()[:45])
        return f"Sir, on your {window_title} screen I can see: {preview}..."
    except Exception as e:
        return f"Screenshot saved to {pathlib.Path(filepath).name}, Sir, but text analysis failed: {e}"
