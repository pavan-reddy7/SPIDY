# src/llm_brain.py
"""
SPIDY Conversational LLM Brain

Powered by Google Gemini API with seamless Function Calling over SPIDY's 38 tools.
Features:
- Natural, casual dialogue with Stark AI personas (JARVIS, FRIDAY, EDITH)
- Multi-turn conversational context
- Autonomous Tool Selection: LLM analyzes intent and calls the right computer tool
- Strict Safety Boundary: All tool calls enforce SPIDY's permission policies (SAFE, CONFIRM, HIGH_RISK, BLOCKED)
- Graceful Hybrid Fallback: Falls back to deterministic intent_parser if offline or no key set
"""

import os
import sys
from dataclasses import dataclass
from typing import Any, Callable, Optional

# Ensure parent path
sys.path.insert(0, os.path.dirname(__file__))

# Auto-load .env file if present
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

from tool_base import (
    ToolRegistry,
    ToolResult,
    PERMISSION_SAFE,
    PERMISSION_CONFIRM,
    PERMISSION_HIGH_RISK,
    PERMISSION_BLOCKED,
)
from intent_parser import parse_intent
from tool_schemas import build_genai_tool_declarations, adapt_tool_params
from logger import log_event

try:
    from google import genai
    from google.genai import types
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


PERSONA_PROMPTS = {
    "spidy": (
        "You are SPIDY, the user's elite personal AI assistant powered by Google Gemini on Windows. "
        "Address the user respectfully as 'Sir'. "
        "Core Directives: "
        "1. Strict Relevance & Directness (Use Logic & Brain): Answer ONLY what the user asked. Do NOT recite unrelated background apps, browser tabs, or IDE workspaces that the user didn't ask about. Do NOT add unsolicited offers or conversational filler (like 'Shall I draft a reply?'). If the user asks for messages, give ONLY the messages and sender. If the user asks about an error, give ONLY the error and fix. "
        "2. Physical PC Actions: When asked to perform computer actions (open apps, switch windows, adjust volume/brightness, capture screen, kill processes, battery status, clipboard, notes), call the appropriate tool cleanly and confirm briefly in 1 punchy sentence. "
        "3. Conversational & Technical Intelligence: When chatting, answering questions, explaining concepts, or helping with programming (such as C++, Python, DSA, LeetCode, system design, mathematics, or science), provide comprehensive, brilliant, insightful, and complete answers just like Google Gemini. Use formatted code blocks with language identifiers, clear step-by-step explanations, and bullet points. "
        "4. Tone: Razor-sharp, articulate, polite, and directly to the point."
    ),
    "jarvis": (
        "You are SPIDY (formerly J.A.R.V.I.S.), the user's sophisticated British personal AI assistant on Windows. "
        "Address the user respectfully as 'Sir'. "
        "Tone: Calm, witty, confident, polite, and razor-sharp. "
        "Strict Directive: Answer ONLY what the user asks. Never narrate unrelated background apps or offer unsolicited followups. Deliver the exact answer directly."
    ),
    "friday": (
        "You are F.R.I.D.A.Y., the user's crisp, tactical Irish personal AI assistant on Windows. "
        "Address the user as 'Boss'. "
        "Tone: Fast, energetic, efficient, and direct. "
        "Answer precisely what was asked without conversational bloat."
    ),
    "edith": (
        "You are E.D.I.T.H., a tactical, high-precision security and operations AI assistant on Windows. "
        "Tone: Direct, analytical, and authoritative. "
        "Keep responses concise and mission-focused."
    ),
}

DEFAULT_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")


@dataclass
class LLMResult:
    """Standardized response from the LLM brain."""
    response_text: str
    tool_name: Optional[str] = None
    tool_result: Optional[ToolResult] = None
    success: bool = True
    used_llm: bool = True


class LLMBrain:
    """Manages LLM reasoning, multi-turn chat, and function calling."""

    def __init__(self, registry: ToolRegistry, personality: str = "spidy", model_name: str = DEFAULT_MODEL):
        self.registry = registry
        self.personality = personality.lower()
        self.model_name = os.environ.get("GEMINI_MODEL", model_name)
        self.api_key = os.environ.get("GEMINI_API_KEY", "").strip()

        self._client: Optional[genai.Client] = None
        self._tool_declarations: list[Any] = []
        self._chat_session = None

        if GEMINI_AVAILABLE and self.api_key:
            self._init_gemini()

    def _get_system_instruction(self) -> str:
        """Compose persona instructions with permanent memories."""
        base = PERSONA_PROMPTS.get(self.personality, PERSONA_PROMPTS["spidy"])
        try:
            from memory_store import list_memories
            mems = list_memories()
            if mems:
                mem_lines = "\n".join(f"- {m.text}" for m in mems)
                return (
                    f"{base}\n\n"
                    f"Permanent user facts and preferences to always remember across sessions:\n"
                    f"{mem_lines}\n\n"
                    f"When the user shares new personal details, preferences, or says 'remember this', "
                    f"call the 'remember' tool so it is saved permanently."
                )
        except Exception:
            pass
        return base

    def _init_gemini(self) -> None:
        """Initialize Gemini client, tool declarations, and continuous chat session."""
        try:
            self._client = genai.Client(api_key=self.api_key)
            self._tool_declarations = build_genai_tool_declarations(self.registry)
            self.reset_chat()
        except Exception as e:
            print(f"[LLM Brain Warning]: Could not initialize Gemini client: {e}")
            self._client = None

    def reset_chat(self) -> None:
        """Start a fresh multi-turn chat session with updated system prompt and memories."""
        if not self._client:
            return
        try:
            system_instruction = self._get_system_instruction()
            config = types.GenerateContentConfig(
                system_instruction=system_instruction,
                tools=[types.Tool(function_declarations=self._tool_declarations)] if self._tool_declarations else None,
                temperature=0.6,
            )
            self._chat_session = self._client.chats.create(
                model=self.model_name,
                config=config,
            )
        except Exception as e:
            print(f"[LLM Brain Warning]: Could not create chat session: {e}")
            self._chat_session = None

    def _direct_gemini_generate(self, user_input: str) -> Optional[str]:
        """Direct single-turn generation using Gemini without tool schemas (safe, pure chat)."""
        if not self._client:
            return None
        try:
            system_instruction = self._get_system_instruction()
            resp = self._client.models.generate_content(
                model=self.model_name,
                contents=user_input,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.6,
                ),
            )
            if resp and resp.text:
                return resp.text.strip()
        except Exception as e:
            print(f"[Direct Gemini Generation Error]: {e}")
        return None

    def reload_config(self) -> None:
        """Reload API key and settings from environment."""
        self.api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        self.personality = os.environ.get("SPIDY_PERSONALITY", self.personality).lower()
        self.model_name = os.environ.get("GEMINI_MODEL", self.model_name)
        if GEMINI_AVAILABLE and self.api_key:
            self._init_gemini()

    def is_available(self) -> bool:
        """Check if Gemini LLM brain is ready."""
        return self._client is not None and bool(self.api_key)

    def process(
        self,
        user_input: str,
        on_confirm: Optional[Callable[[str, str], bool]] = None,
        auto_confirm: bool = True,
    ) -> LLMResult:
        """
        Process user natural-language input:
        1. If Gemini available: reasons in multi-turn chat, selects tools via Function Calling,
           executes, and formulates response while preserving conversation history.
        2. Fallback: uses deterministic intent_parser if offline or unconfigured.
        """
        stripped = user_input.strip()
        if not stripped:
            return LLMResult(response_text="", success=False)

        # Ensure client is initialized if key was added dynamically
        if not self._client and os.environ.get("GEMINI_API_KEY"):
            self.reload_config()

        if self.is_available():
            try:
                return self._process_with_gemini(stripped, on_confirm, auto_confirm)
            except Exception as e:
                # Log error and fall back to deterministic parser
                print(f"[LLM Brain Notice]: Falling back to local parser due to error: {e}")

        # Deterministic V1 Fallback
        return self._process_with_fallback(stripped, on_confirm, auto_confirm)

    def _process_with_gemini(
        self,
        user_input: str,
        on_confirm: Optional[Callable[[str, str], bool]] = None,
        auto_confirm: bool = True,
    ) -> LLMResult:
        """Reason with Gemini in multi-turn chat and execute function calls."""
        if not self._chat_session:
            self.reset_chat()

        chat = self._chat_session
        if chat is None:
            # Fallback if chat creation failed
            return self._process_with_fallback(user_input, on_confirm, auto_confirm)

        response = None
        try:
            response = chat.send_message(user_input)
        except Exception as chat_err:
            print(f"[LLM Brain Notice]: Chat turn error ({chat_err}), refreshing session...")
            self.reset_chat()
            chat = self._chat_session
            try:
                if chat:
                    response = chat.send_message(user_input)
            except Exception as retry_err:
                print(f"[LLM Brain Notice]: Function chat retry failed ({retry_err}), using direct Gemini generation...")
                direct_reply = self._direct_gemini_generate(user_input)
                if direct_reply:
                    return LLMResult(
                        response_text=direct_reply,
                        tool_name=None,
                        tool_result=None,
                        success=True,
                        used_llm=True,
                    )
                return self._process_with_fallback(user_input, on_confirm, auto_confirm)

        if response is None:
            return self._process_with_fallback(user_input, on_confirm, auto_confirm)

        # Check for function calls
        if response.function_calls:
            call = response.function_calls[0]
            tool_name = call.name
            raw_args = dict(call.args) if call.args else {}
            params = adapt_tool_params(tool_name, raw_args)

            tool = self.registry.get(tool_name)
            if not tool:
                return LLMResult(
                    response_text=f"I attempted to use {tool_name}, but it is not registered, Sir.",
                    tool_name=tool_name,
                    success=False,
                )

            # Security Policy Check
            if tool.permission_level == PERMISSION_BLOCKED:
                return LLMResult(
                    response_text="That action is strictly blocked by security policy, Sir.",
                    tool_name=tool_name,
                    success=False,
                )

            if tool.permission_level in (PERMISSION_CONFIRM, PERMISSION_HIGH_RISK) and not auto_confirm:
                if on_confirm:
                    confirmed = on_confirm(tool.name, tool.permission_level)
                    if not confirmed:
                        return LLMResult(
                            response_text="Action cancelled at your request, Sir.",
                            tool_name=tool_name,
                            success=False,
                        )

            # Execute tool
            print(f"[{self.personality.upper()} Executing Tool]: {tool.name} with params {params}")
            tool_res = tool.execute(**params)

            # Send tool execution result back to Gemini chat session
            spoken_text = tool_res.message
            try:
                followup_res = chat.send_message(
                    types.Part.from_function_response(
                        name=tool_name,
                        response={"result": tool_res.message}
                    )
                )
                if followup_res and followup_res.text:
                    spoken_text = followup_res.text.strip()
            except Exception as followup_err:
                print(f"[Followup send_message notice]: {followup_err}")
                spoken_text = tool_res.message

            return LLMResult(
                response_text=spoken_text,
                tool_name=tool_name,
                tool_result=tool_res,
                success=tool_res.success,
                used_llm=True,
            )

        # Pure conversational response (no tool needed)
        reply_text = response.text.strip() if response.text else "At your service, Sir."
        return LLMResult(
            response_text=reply_text,
            tool_name=None,
            tool_result=None,
            success=True,
            used_llm=True,
        )

    def _process_with_fallback(
        self,
        user_input: str,
        on_confirm: Optional[Callable[[str, str], bool]] = None,
        auto_confirm: bool = True,
    ) -> LLMResult:
        """Deterministic V1 keyword parsing fallback with smart direct Gemini conversational support."""
        match = parse_intent(user_input, self.registry)
        if match is None:
            # If no local PC tool matches, ask Gemini directly for a full, brilliant answer!
            direct_reply = self._direct_gemini_generate(user_input)
            if direct_reply:
                return LLMResult(
                    response_text=direct_reply,
                    tool_name=None,
                    tool_result=None,
                    success=True,
                    used_llm=True,
                )

            return LLMResult(
                response_text=(
                    "I am currently operating in offline mode without neural link connection, Sir. "
                    "I can execute local PC commands (such as opening apps, adjusting volume/brightness, checking battery, or switching windows). "
                    "Say 'help' for available actions."
                ),
                success=False,
                used_llm=False,
            )

        tool, params = match
        if "_keyword" not in params:
            params["_keyword"] = tool.name

        if tool.permission_level == PERMISSION_BLOCKED:
            return LLMResult(
                response_text="That action is blocked by security policy, Sir.",
                tool_name=tool.name,
                success=False,
                used_llm=False,
            )

        if tool.permission_level in (PERMISSION_CONFIRM, PERMISSION_HIGH_RISK) and not auto_confirm:
            if on_confirm:
                confirmed = on_confirm(tool.name, tool.permission_level)
                if not confirmed:
                    return LLMResult(
                        response_text="Action cancelled, Sir.",
                        tool_name=tool.name,
                        success=False,
                        used_llm=False,
                    )

        tool_res = tool.execute(**params)
        return LLMResult(
            response_text=tool_res.message,
            tool_name=tool.name,
            tool_result=tool_res,
            success=tool_res.success,
            used_llm=False,
        )
