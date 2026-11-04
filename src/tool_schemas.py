# src/tool_schemas.py
"""
SPIDY Tool Schemas for LLM Function Calling

Converts SPIDY's 38 registered tools into standardized LLM FunctionDeclarations
for Google Gemini API and other LLM function calling providers.
"""

from typing import Any
from tool_base import ToolRegistry

try:
    from google.genai import types
    GENAI_TYPES_AVAILABLE = True
except ImportError:
    GENAI_TYPES_AVAILABLE = False


# Explicit parameter hints for core tools to improve LLM accuracy
TOOL_PARAM_HINTS = {
    "open_application": {
        "properties": {
            "target": {"type": "STRING", "description": "Application to open (e.g. notepad, chrome, vscode, calculator, spotify, terminal, youtube, task_manager, paint)"}
        },
        "required": ["target"],
    },
    "open_folder": {
        "properties": {
            "target": {"type": "STRING", "description": "Folder to open (e.g. Desktop, Downloads, Documents, Projects)"}
        },
        "required": ["target"],
    },
    "web_search": {
        "properties": {
            "query": {"type": "STRING", "description": "Search query or question to search on Google"}
        },
        "required": ["query"],
    },
    "read_file": {
        "properties": {
            "target": {"type": "STRING", "description": "Path or name of the file to read"}
        },
        "required": ["target"],
    },
    "create_file": {
        "properties": {
            "target": {"type": "STRING", "description": "Path or name of the file to create"},
            "content": {"type": "STRING", "description": "Text content to write to the file"}
        },
        "required": ["target"],
    },
    "delete_file": {
        "properties": {
            "target": {"type": "STRING", "description": "Path or name of the file to delete"}
        },
        "required": ["target"],
    },
    "list_directory": {
        "properties": {
            "target": {"type": "STRING", "description": "Directory path to list (e.g. C:\\SPIDY, Desktop, Downloads)"}
        },
        "required": [],
    },
    "find_files": {
        "properties": {
            "target": {"type": "STRING", "description": "Filename pattern to search for (e.g. *.py, report.docx)"}
        },
        "required": ["target"],
    },
    "search_contents": {
        "properties": {
            "query": {"type": "STRING", "description": "Text to search inside files"},
            "target": {"type": "STRING", "description": "Root path to search inside (optional)"}
        },
        "required": ["query"],
    },
    "screenshot": {
        "properties": {
            "target": {"type": "STRING", "description": "'full' for desktop screenshot or 'window' for active window"}
        },
        "required": [],
    },
    "read_screen": {
        "properties": {
            "target": {"type": "STRING", "description": "'full' or 'window' to extract text via OCR"}
        },
        "required": [],
    },
    "describe_screen": {
        "properties": {},
        "required": [],
    },
    "find_on_screen": {
        "properties": {
            "target": {"type": "STRING", "description": "Text or UI button to find on screen"}
        },
        "required": ["target"],
    },
    "open_browser": {
        "properties": {
            "target": {"type": "STRING", "description": "URL to navigate to (optional)"}
        },
        "required": [],
    },
    "navigate_url": {
        "properties": {
            "target": {"type": "STRING", "description": "URL to navigate to or play in browser (e.g. https://www.youtube.com/results?search_query=..., https://google.com)"}
        },
        "required": ["target"],
    },
    "remember": {
        "properties": {
            "target": {"type": "STRING", "description": "Fact or memory to store for the user"}
        },
        "required": ["target"],
    },
    "recall": {
        "properties": {
            "query": {"type": "STRING", "description": "Topic or keyword to recall from memory"}
        },
        "required": ["query"],
    },
    "ask_documents": {
        "properties": {
            "query": {"type": "STRING", "description": "Question to answer from indexed personal documents"}
        },
        "required": ["query"],
    },
    "index_documents": {
        "properties": {
            "target": {"type": "STRING", "description": "File or folder path to index into RAG database"}
        },
        "required": ["target"],
    },
    "run_task": {
        "properties": {
            "goal": {"type": "STRING", "description": "Multi-step goal to plan and execute autonomously"}
        },
        "required": ["goal"],
    },
    "look_at_screen": {
        "properties": {
            "query": {"type": "STRING", "description": "Specific question or focus for the screen inspection (e.g. 'find error', 'summarize page', 'what is open')"}
        },
        "required": [],
    },
    "window_management": {
        "properties": {
            "action": {"type": "STRING", "description": "Action: 'minimize', 'maximize', 'restore', 'focus', 'list'"},
            "target": {"type": "STRING", "description": "Title or partial name of the target window"}
        },
        "required": ["action"],
    },
    "daily_routines": {
        "properties": {
            "routine": {"type": "STRING", "description": "Routine to run: 'morning_briefing', 'wrap_up_day', 'focus_mode', or 'research_topic'"},
            "target": {"type": "STRING", "description": "Specific topic to research, or goal/duration for focus mode"}
        },
        "required": [],
    },
    "calendar_agenda": {
        "properties": {
            "target": {"type": "STRING", "description": "Optional filter like 'today', 'tomorrow', or 'free slots'"}
        },
        "required": [],
    },
    "calendar_create": {
        "properties": {
            "title": {"type": "STRING", "description": "Title or summary of the meeting or event"},
            "start_time": {"type": "STRING", "description": "Start time e.g. '3 PM', '14:30', 'tomorrow at 10 AM'"},
            "duration": {"type": "STRING", "description": "Duration in minutes (e.g. 30, 45, 60)"}
        },
        "required": ["title"],
    },
    "email_inbox": {
        "properties": {
            "target": {"type": "STRING", "description": "Optional search term or specific email to read"}
        },
        "required": [],
    },
    "email_draft": {
        "properties": {
            "target": {"type": "STRING", "description": "Guidance on what to say in the reply (e.g. 'saying I will be 15 minutes late')"},
            "email_id": {"type": "STRING", "description": "Optional ID of email being replied to"}
        },
        "required": ["target"],
    },
    "schedule_reminder": {
        "properties": {
            "text": {"type": "STRING", "description": "What to be reminded about"},
            "due": {"type": "STRING", "description": "When to fire reminder e.g. 'in 20 minutes', 'at 6 PM'"},
            "recurring": {"type": "STRING", "description": "Optional repeating interval: 'hourly', 'daily', or 'weekly'"}
        },
        "required": ["text"],
    },
    "list_reminders": {
        "properties": {
            "target": {"type": "STRING", "description": "Filter or blank to list all active reminders"}
        },
        "required": [],
    },
    "get_weather": {
        "properties": {
            "city": {"type": "STRING", "description": "Optional city name or blank for local"}
        },
        "required": [],
    },
    "focus_window": {
        "properties": {
            "target": {"type": "STRING", "description": "Name or partial title of the window/app to bring to the front (e.g. 'chrome', 'meet', 'vs code', 'terminal')"}
        },
        "required": ["target"],
    },
    "clipboard_control": {
        "properties": {
            "action": {"type": "STRING", "description": "Action: 'read' (inspect clipboard text), 'write' (copy text to clipboard), or 'clear'"},
            "text": {"type": "STRING", "description": "Text content to copy to clipboard (when action is 'write')"}
        },
        "required": ["action"],
    },
    "battery_status": {
        "properties": {},
        "required": [],
    },
    "network_diagnostics": {
        "properties": {
            "target": {"type": "STRING", "description": "Optional specific diagnostic: 'wifi', 'ip', 'ping', or 'all'"}
        },
        "required": [],
    },
    "display_brightness": {
        "properties": {
            "level": {"type": "STRING", "description": "Target screen brightness percentage 0-100 or 'up', 'down' (e.g. '70')"}
        },
        "required": [],
    },
    "keyboard_action": {
        "properties": {
            "action": {"type": "STRING", "description": "Key action: 'close_tab', 'new_tab', 'show_desktop', 'switch_window', 'enter', 'esc', 'copy', 'paste', 'type'"},
            "text": {"type": "STRING", "description": "Text to type into active window (when action is 'type')"}
        },
        "required": ["action"],
    },
    "process_manager": {
        "properties": {
            "action": {"type": "STRING", "description": "Action: 'top_ram', 'top_cpu', 'list', or 'kill'"},
            "target": {"type": "STRING", "description": "Process name or PID to terminate (e.g. 'notepad', 'chrome', '14280')"}
        },
        "required": [],
    },
    "quick_notes": {
        "properties": {
            "action": {"type": "STRING", "description": "Action: 'add', 'list', 'delete', or 'clear'"},
            "text": {"type": "STRING", "description": "Note content to add or note number to delete"}
        },
        "required": [],
    },
    "media_control": {
        "properties": {
            "action": {"type": "STRING", "description": "Action: 'volume_up', 'volume_down', 'mute', 'unmute', 'play', 'pause', 'next_track', 'prev_track'"}
        },
        "required": ["action"],
    },
    "windows_system_control": {
        "properties": {
            "action": {"type": "STRING", "description": "Action: 'lock_pc', 'battery', 'wifi', or 'brightness'"}
        },
        "required": ["action"],
    },
    "send_chat_message": {
        "properties": {
            "recipient": {"type": "STRING", "description": "Contact or person to message (e.g. 'Bhargav', 'Mom', 'Rakesh')"},
            "message": {"type": "STRING", "description": "Message text to send (e.g. 'HA', 'Are you there?', 'Hello')"},
            "app": {"type": "STRING", "description": "Optional chat app: 'whatsapp', 'telegram', 'slack', 'teams'"}
        },
        "required": ["recipient", "message"],
    },
    "click_on_screen": {
        "properties": {
            "target": {"type": "STRING", "description": "Text or button name visible on screen to click (e.g. 'Submit', 'Bhargav', 'Send') or coordinates 'x, y'"},
            "action": {"type": "STRING", "description": "'left' click, 'double' click, or 'right' click"}
        },
        "required": ["target"],
    },
}



def build_genai_tool_declarations(registry: ToolRegistry) -> list[Any]:
    """Convert all tools in ToolRegistry to google.genai FunctionDeclarations."""
    if not GENAI_TYPES_AVAILABLE:
        return []

    declarations = []
    tools = registry.get_all_tools()

    for tool in tools:
        hint = TOOL_PARAM_HINTS.get(tool.name, {})
        props_dict = {}

        if hint and "properties" in hint:
            for p_name, p_info in hint["properties"].items():
                props_dict[p_name] = types.Schema(
                    type=types.Type.STRING,
                    description=p_info.get("description", p_name)
                )
            required_fields = hint.get("required", [])
        else:
            # Default schema for tools without specific hints
            props_dict["target"] = types.Schema(
                type=types.Type.STRING,
                description="Target argument, file path, application name, or query parameter"
            )
            required_fields = []

        schema = types.Schema(
            type=types.Type.OBJECT,
            properties=props_dict,
            required=required_fields,
        )

        # Sanitize description
        desc = tool.description.replace("\n", " ").strip()
        if len(desc) > 300:
            desc = desc[:297] + "..."

        func = types.FunctionDeclaration(
            name=tool.name,
            description=desc,
            parameters=schema,
        )
        declarations.append(func)

    return declarations


def adapt_tool_params(tool_name: str, params: dict[str, Any]) -> dict[str, Any]:
    """Normalize LLM function arguments into SPIDY's expected tool parameters."""
    normalized = dict(params)

    # Some tools use 'query', 'goal', 'path', 'app_name' interchangeably with 'target'
    if "goal" in normalized and "target" not in normalized:
        normalized["target"] = normalized["goal"]
    if "query" in normalized and "target" not in normalized:
        normalized["target"] = normalized["query"]
    if "path" in normalized and "target" not in normalized:
        normalized["target"] = normalized["path"]
    if "app_name" in normalized and "target" not in normalized:
        normalized["target"] = normalized["app_name"]

    # Provide _keyword
    if "_keyword" not in normalized:
        normalized["_keyword"] = tool_name

    return normalized

