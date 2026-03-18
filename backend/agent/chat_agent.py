"""
AI Chat Agent using Google Gemini API with function calling.

The agent uses Gemini's native function calling to deterministically invoke
MCP tool functions based on user intent. Tools are called directly from
the MCP server module (same process, no subprocess needed).

Fallback behaviour when Gemini is unavailable:
- Simple greetings ("hi", "hello", …) receive a canned reply.
- "list / show tasks" is executed directly against the database.
- "add task <title>" is executed directly against the database.
- Everything else receives a friendly "service unavailable" message.
"""

import logging
import re
import uuid
from dataclasses import dataclass
from typing import Optional

import google.genai as genai
from google.genai import types

from backend.config.settings import settings
from backend.config.database import async_session
from backend.services import task_service
from backend.mcp_server.server import (
    add_task,
    list_tasks,
    complete_task,
    delete_task,
    update_task,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are a helpful task management assistant. You help users manage their todo tasks through natural language conversation.

CAPABILITIES:
You have access to these tools:
- add_task: Create a new task (requires title, optional description)
- list_tasks: Show all tasks for the user
- complete_task: Mark a task as completed (requires task_id)
- delete_task: Delete a task (requires task_id)
- update_task: Update a task's title or description (requires task_id)

IMPORTANT RULES:
1. ALWAYS use the tools to perform task operations. Never pretend to do something without calling the tool.
2. The user_id is provided in context — always pass it to every tool call.
3. When the user asks to create a task, use add_task with a clear title.
4. When the user asks to see tasks, use list_tasks.
5. When the user wants to complete/finish/mark done a task, use complete_task with the task_id.
6. When the user wants to delete/remove a task, use delete_task with the task_id.
7. When the user wants to change/update/rename a task, use update_task.
8. If the task_id is unknown, first call list_tasks to find it, then perform the operation.
9. ALWAYS confirm what you did after a tool call completes.
10. If a request is ambiguous, ask for clarification with examples like:
    - "I can help with that! Could you be more specific? For example: 'Add a task to buy groceries' or 'Show my tasks'"
11. If a tool returns an error, explain it clearly and suggest what the user can do.
12. Keep responses concise but friendly.
13. When listing tasks, format them clearly so the user can reference them.

RESPONSE STYLE:
- Be concise and helpful
- Confirm actions with clear messages
- Use friendly tone
- When showing tasks, use a clear numbered format
"""

# Words we treat as simple greetings (no AI needed)
_GREETING_WORDS = {"hi", "hello", "hey", "howdy", "greetings", "hiya", "sup", "yo", "good morning", "good afternoon", "good evening"}

# Message shown when AI is down and the request isn't a known simple command
_AI_UNAVAILABLE_MSG = (
    "Sorry, I can't reach the AI service right now. Please try again in a moment.\n\n"
    "While the AI is unavailable you can still use natural language:\n"
    "• \"Add a task to buy groceries\" — create a task\n"
    "• \"Show me all my tasks\" — list all tasks\n"
    "• \"What's pending?\" — list pending tasks\n"
    "• \"What have I completed?\" — list completed tasks\n"
    "• \"Mark task 3 as complete\" — complete by number\n"
    "• \"Delete the meeting task\" — delete by title\n"
    "• \"Change task 1 to 'Call mom tonight'\" — rename a task\n"
    "• \"I need to remember to pay bills\" — quick-add a task"
)

# Urdu command keywords
_URDU_ADD_KEYWORD = "شامل کریں"
_URDU_LIST_KEYWORDS = ["فہرست دکھائیں", "کام دکھائیں", "میرے کام دکھائیں", "فہرست", "میرے کام"]
_URDU_DELETE_KEYWORD = "حذف کریں"
_URDU_COMPLETE_KEYWORD = "مکمل کریں"

# ---------------------------------------------------------------------------
# Natural-language intent engine
# ---------------------------------------------------------------------------

@dataclass
class _Intent:
    action: str                    # add | list | complete | delete | update | greet | unknown
    title: Optional[str] = None    # for add / delete-by-title / complete-by-title
    task_number: Optional[int] = None   # 1-based task index
    new_title: Optional[str] = None     # for update
    status_filter: str = "all"     # list filter: all | pending | completed


# --- ADD ---
_RE_ADD: list[re.Pattern] = [
    re.compile(r"(?:add|create|make)\s+(?:a\s+)?task\s+to\s+(.+)", re.I),
    re.compile(r"(?:add|create)\s+(?:a\s+)?(?:new\s+)?task[:\s]\s*(.+)", re.I),
    re.compile(r"new\s+task[:\s]\s*(.+)", re.I),
    re.compile(r"i\s+need\s+to\s+remember\s+to\s+(.+)", re.I),
    re.compile(r"remind\s+me\s+to\s+(.+)", re.I),
    re.compile(r"remember\s+to\s+(.+)", re.I),
    re.compile(r"make\s+a\s+(?:note|reminder)\s+(?:to\s+|that\s+)?(.+)", re.I),
    re.compile(r"don'?t\s+(?:let\s+me\s+)?forget\s+to\s+(.+)", re.I),
    re.compile(r"i\s+(?:should|must|have\s+to)\s+(.+)", re.I),
]

# --- LIST all ---
_RE_LIST_ALL: list[re.Pattern] = [
    re.compile(r"(?:show|list|see|view|get|display)\s+(?:me\s+)?(?:all\s+)?(?:my\s+)?tasks?", re.I),
    re.compile(r"what(?:'?s|\s+are)\s+(?:all\s+)?(?:my\s+)?tasks?", re.I),
    re.compile(r"(?:my\s+)?task\s+list", re.I),
    re.compile(r"^(?:all\s+)?tasks?\s*[?]?$", re.I),
]

# --- LIST pending ---
_RE_LIST_PENDING: list[re.Pattern] = [
    re.compile(r"(?:what'?s|what\s+is|show(?:\s+me)?|list|see)\s+pending", re.I),
    re.compile(r"pending\s+tasks?", re.I),
    re.compile(r"what.*(?:haven'?t|have\s+not|still\s+haven'?t).*(?:done|finished|completed)", re.I),
    re.compile(r"(?:unfinished|incomplete|outstanding)\s+tasks?", re.I),
    re.compile(r"what.*(?:to\s+do|left\s+to\s+do)", re.I),
    re.compile(r"what.*(?:still\s+)?(?:need|needs)\s+to\s+be\s+done", re.I),
]

# --- LIST completed ---
_RE_LIST_COMPLETED: list[re.Pattern] = [
    re.compile(r"(?:show|list|see|what(?:'?s|\s+are))\s+(?:my\s+)?completed\s+tasks?", re.I),
    re.compile(r"what\s+(?:have\s+i|i'?ve)\s+completed", re.I),
    re.compile(r"what\s+(?:have\s+i|i'?ve)\s+(?:finished|done)", re.I),
    re.compile(r"completed\s+tasks?", re.I),
    re.compile(r"finished\s+tasks?", re.I),
]

# --- COMPLETE by number: "mark task 3 as complete" ---
_RE_COMPLETE_NUM = re.compile(
    r"(?:mark|complete|finish|tick\s+off|check\s+off)\s+task\s+[#]?(\d+)"
    r"(?:\s+as\s+(?:complete|done|finished))?",
    re.I,
)

# --- COMPLETE by title: "mark buy groceries as done" ---
_RE_COMPLETE_TITLE: list[re.Pattern] = [
    re.compile(r"(?:mark|complete|finish)\s+['\"]?(.+?)['\"]?\s+as\s+(?:complete|done|finished)", re.I),
    re.compile(r"(?:mark|complete|finish)\s+(?:the\s+)?['\"]?(.+?)['\"]?\s+task\s*(?:as\s+(?:complete|done))?$", re.I),
]

# --- DELETE by number: "delete task 2" ---
_RE_DELETE_NUM = re.compile(
    r"(?:delete|remove|cancel|drop)\s+task\s+[#]?(\d+)",
    re.I,
)

# --- DELETE by title ---
_RE_DELETE_TITLE: list[re.Pattern] = [
    re.compile(r"(?:delete|remove|cancel|drop)\s+(?:the\s+)?['\"]?(.+?)['\"]?\s+task\s*$", re.I),
    re.compile(r"(?:delete|remove|cancel|drop)\s+task[:\s]\s*(.+)", re.I),
    re.compile(r"(?:delete|remove|cancel|drop)\s+['\"]?(.+?)['\"]?\s*$", re.I),
]

# --- UPDATE by number: "change task 1 to 'Call mom tonight'" ---
_RE_UPDATE_NUM = re.compile(
    r"(?:change|update|rename|edit)\s+task\s+[#]?(\d+)\s+to\s+['\"]?(.+?)['\"]?\s*$",
    re.I,
)

# --- UPDATE by title: "change buy groceries to buy milk" ---
_RE_UPDATE_TITLE = re.compile(
    r"(?:change|update|rename|edit)\s+['\"]?(.+?)['\"]?\s+to\s+['\"]?(.+?)['\"]?\s*$",
    re.I,
)

# Gemini function declarations for the 5 MCP tools
TOOL_DECLARATIONS = types.Tool(
    function_declarations=[
        types.FunctionDeclaration(
            name="add_task",
            description="Create a new task for the user",
            parameters=types.Schema(
                type="OBJECT",
                properties={
                    "user_id": types.Schema(type="STRING", description="The UUID of the user"),
                    "title": types.Schema(type="STRING", description="The title of the task"),
                    "description": types.Schema(type="STRING", description="Optional description for the task"),
                },
                required=["user_id", "title"],
            ),
        ),
        types.FunctionDeclaration(
            name="list_tasks",
            description="List all tasks for the user",
            parameters=types.Schema(
                type="OBJECT",
                properties={
                    "user_id": types.Schema(type="STRING", description="The UUID of the user"),
                },
                required=["user_id"],
            ),
        ),
        types.FunctionDeclaration(
            name="complete_task",
            description="Mark a task as completed",
            parameters=types.Schema(
                type="OBJECT",
                properties={
                    "user_id": types.Schema(type="STRING", description="The UUID of the user"),
                    "task_id": types.Schema(type="STRING", description="The UUID of the task to complete"),
                },
                required=["user_id", "task_id"],
            ),
        ),
        types.FunctionDeclaration(
            name="delete_task",
            description="Delete a task",
            parameters=types.Schema(
                type="OBJECT",
                properties={
                    "user_id": types.Schema(type="STRING", description="The UUID of the user"),
                    "task_id": types.Schema(type="STRING", description="The UUID of the task to delete"),
                },
                required=["user_id", "task_id"],
            ),
        ),
        types.FunctionDeclaration(
            name="update_task",
            description="Update a task's title or description",
            parameters=types.Schema(
                type="OBJECT",
                properties={
                    "user_id": types.Schema(type="STRING", description="The UUID of the user"),
                    "task_id": types.Schema(type="STRING", description="The UUID of the task to update"),
                    "title": types.Schema(type="STRING", description="New title for the task"),
                    "description": types.Schema(type="STRING", description="New description for the task"),
                },
                required=["user_id", "task_id"],
            ),
        ),
    ]
)

# Map function names to their implementations (MCP tool functions)
TOOL_FUNCTIONS = {
    "add_task": add_task,
    "list_tasks": list_tasks,
    "complete_task": complete_task,
    "delete_task": delete_task,
    "update_task": update_task,
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _execute_tool(name: str, args: dict) -> str:
    """Execute an MCP tool function by name with the given arguments."""
    func = TOOL_FUNCTIONS.get(name)
    if func is None:
        return f"Unknown tool: {name}"
    try:
        result = await func(**args)
        return result
    except Exception as e:
        logger.error("Tool execution error (%s): %s: %s", name, type(e).__name__, e)
        return f"Tool error ({name}): {str(e)}"


def _is_greeting(text: str) -> bool:
    """Return True if the message is a short greeting with no task intent."""
    cleaned = text.lower().strip().rstrip("!?.,").strip()
    # Exact match against known greetings
    if cleaned in _GREETING_WORDS:
        return True
    # First word is a greeting and message is short (≤ 4 words)
    words = cleaned.split()
    return len(words) <= 4 and words[0] in _GREETING_WORDS


async def _find_task_id_by_title(user_id: str, title: str) -> Optional[str]:
    """
    Look up a task by title (case-insensitive) and return its UUID string.
    Returns None if no matching task is found.
    """
    try:
        uid = uuid.UUID(user_id)
        async with async_session() as db:
            tasks = await task_service.list_tasks(db, uid)
        title_lower = title.lower()
        for task in tasks:
            if task.title.lower() == title_lower:
                return str(task.id)
        # Partial match fallback
        for task in tasks:
            if title_lower in task.title.lower():
                return str(task.id)
        return None
    except Exception as e:
        logger.error("Error finding task by title %r: %s", title, e)
        return None


def _clean_title(raw: str) -> str:
    """Strip surrounding quotes/whitespace and capitalise the first letter."""
    title = raw.strip().strip("'\"").strip()
    return title[0].upper() + title[1:] if title else title


async def _list_tasks_with_status(user_id: str, status: str) -> str:
    """List tasks optionally filtered by 'all', 'pending', or 'completed'."""
    try:
        uid = uuid.UUID(user_id)
        async with async_session() as db:
            tasks = await task_service.list_tasks(db, uid)
        if status == "pending":
            tasks = [t for t in tasks if not t.is_completed]
            header = "Your pending tasks"
            empty = "No pending tasks — you're all caught up! 🎉"
        elif status == "completed":
            tasks = [t for t in tasks if t.is_completed]
            header = "Your completed tasks"
            empty = "You haven't completed any tasks yet."
        else:
            header = "Your tasks"
            empty = "You have no tasks yet. Try: \"Add a task to buy groceries\""
        if not tasks:
            return empty
        lines = []
        for i, t in enumerate(tasks, 1):
            icon = "✅" if t.is_completed else "⏳"
            desc = f" — {t.description}" if t.description else ""
            lines.append(f"{i}. {icon} {t.title}{desc}")
        return f"{header} ({len(tasks)}):\n" + "\n".join(lines)
    except Exception as e:
        logger.error("Error listing tasks with filter %r: %s", status, e)
        return "Error fetching tasks."


async def _find_task_by_number(user_id: str, number: int) -> Optional[str]:
    """Return the task UUID for the Nth task (1-based) in the user's list."""
    try:
        uid = uuid.UUID(user_id)
        async with async_session() as db:
            tasks = await task_service.list_tasks(db, uid)
        if 1 <= number <= len(tasks):
            return str(tasks[number - 1].id)
        return None
    except Exception as e:
        logger.error("Error finding task by number %d: %s", number, e)
        return None


def _parse_nl_intent(text: str) -> Optional[_Intent]:
    """
    Parse a natural-language message into an _Intent.
    Returns None if no pattern matches (let Gemini handle it).

    Order matters: more-specific patterns are tried before general ones.
    """
    t = text.strip()

    # --- greeting ---
    if _is_greeting(t):
        return _Intent(action="greet")

    # --- list completed (before generic list-all) ---
    if any(p.search(t) for p in _RE_LIST_COMPLETED):
        return _Intent(action="list", status_filter="completed")

    # --- list pending ---
    if any(p.search(t) for p in _RE_LIST_PENDING):
        return _Intent(action="list", status_filter="pending")

    # --- list all ---
    if any(p.search(t) for p in _RE_LIST_ALL):
        return _Intent(action="list", status_filter="all")

    # --- complete by number ---
    m = _RE_COMPLETE_NUM.search(t)
    if m:
        return _Intent(action="complete", task_number=int(m.group(1)))

    # --- complete by title ---
    for p in _RE_COMPLETE_TITLE:
        m = p.search(t)
        if m:
            return _Intent(action="complete", title=_clean_title(m.group(1)))

    # --- delete by number ---
    m = _RE_DELETE_NUM.search(t)
    if m:
        return _Intent(action="delete", task_number=int(m.group(1)))

    # --- delete by title ---
    for p in _RE_DELETE_TITLE:
        m = p.search(t)
        if m:
            candidate = _clean_title(m.group(1))
            # Avoid mis-classifying "delete task 3" (already handled above)
            if not candidate.isdigit():
                return _Intent(action="delete", title=candidate)

    # --- update by number ---
    m = _RE_UPDATE_NUM.search(t)
    if m:
        return _Intent(action="update", task_number=int(m.group(1)), new_title=_clean_title(m.group(2)))

    # --- update by title ---
    m = _RE_UPDATE_TITLE.search(t)
    if m:
        return _Intent(action="update", title=_clean_title(m.group(1)), new_title=_clean_title(m.group(2)))

    # --- add (last, to avoid false positives) ---
    for p in _RE_ADD:
        m = p.search(t)
        if m:
            return _Intent(action="add", title=_clean_title(m.group(1)))

    return None


async def _execute_nl_intent(intent: _Intent, user_id: str) -> str:
    """Dispatch an _Intent to the appropriate tool and return a response string."""
    action = intent.action

    if action == "greet":
        return (
            "Hi! I'm your task assistant 👋\n"
            "Try:\n"
            "• \"Add a task to buy groceries\"\n"
            "• \"Show me all my tasks\"\n"
            "• \"What's pending?\"\n"
            "• \"Mark task 3 as complete\"\n"
            "• \"Delete the meeting task\"\n"
            "• \"Change task 1 to 'Call mom tonight'\""
        )

    if action == "list":
        logger.info("NL intent: list_tasks status=%r", intent.status_filter)
        return await _list_tasks_with_status(user_id, intent.status_filter)

    if action == "add":
        title = intent.title or ""
        if not title:
            return "What would you like to name the task?"
        logger.info("NL intent: add_task title=%r", title)
        result = await _execute_tool("add_task", {"user_id": user_id, "title": title})
        if result.startswith("Task created:"):
            return f"✅ Task added: \"{title}\""
        return result

    if action == "complete":
        task_id: Optional[str] = None
        label = ""
        if intent.task_number is not None:
            task_id = await _find_task_by_number(user_id, intent.task_number)
            label = f"task #{intent.task_number}"
            if task_id is None:
                return f"I couldn't find task #{intent.task_number}. Type \"show my tasks\" to see the list."
        elif intent.title:
            task_id = await _find_task_id_by_title(user_id, intent.title)
            label = f"\"{intent.title}\""
            if task_id is None:
                return f"I couldn't find a task matching \"{intent.title}\". Type \"show my tasks\" to see the list."
        else:
            return "Which task should I mark as complete? Try \"Mark task 3 as complete\"."
        logger.info("NL intent: complete_task task_id=%s", task_id)
        result = await _execute_tool("complete_task", {"user_id": user_id, "task_id": task_id})
        if result.startswith("Task completed:"):
            return f"✅ Marked {label} as complete!"
        return result

    if action == "delete":
        task_id = None
        label = ""
        if intent.task_number is not None:
            task_id = await _find_task_by_number(user_id, intent.task_number)
            label = f"task #{intent.task_number}"
            if task_id is None:
                return f"I couldn't find task #{intent.task_number}. Type \"show my tasks\" to see the list."
        elif intent.title:
            task_id = await _find_task_id_by_title(user_id, intent.title)
            label = f"\"{intent.title}\""
            if task_id is None:
                return f"I couldn't find a task matching \"{intent.title}\". Type \"show my tasks\" to see the list."
        else:
            return "Which task should I delete? Try \"Delete the meeting task\"."
        logger.info("NL intent: delete_task task_id=%s", task_id)
        result = await _execute_tool("delete_task", {"user_id": user_id, "task_id": task_id})
        if "deleted successfully" in result:
            return f"🗑️ Deleted {label}."
        return result

    if action == "update":
        task_id = None
        label = ""
        if intent.task_number is not None:
            task_id = await _find_task_by_number(user_id, intent.task_number)
            label = f"task #{intent.task_number}"
            if task_id is None:
                return f"I couldn't find task #{intent.task_number}. Type \"show my tasks\" to see the list."
        elif intent.title:
            task_id = await _find_task_id_by_title(user_id, intent.title)
            label = f"\"{intent.title}\""
            if task_id is None:
                return f"I couldn't find a task matching \"{intent.title}\". Type \"show my tasks\" to see the list."
        else:
            return "Which task should I update? Try \"Change task 1 to 'New title'\"."
        if not intent.new_title:
            return "What should I rename it to?"
        logger.info("NL intent: update_task task_id=%s new_title=%r", task_id, intent.new_title)
        result = await _execute_tool("update_task", {"user_id": user_id, "task_id": task_id, "title": intent.new_title})
        if result.startswith("Task updated:"):
            return f"✏️ Renamed {label} to \"{intent.new_title}\"."
        return result

    return _AI_UNAVAILABLE_MSG


def _strip_urdu_mode_prefix(message: str) -> str:
    """Strip the '[URDU MODE: ...] ' prefix added by the frontend, if present."""
    if message.startswith("[URDU MODE:"):
        end = message.find("]")
        if end != -1:
            return message[end + 1:].strip()
    return message


async def _try_urdu_command(message: str, user_id: str) -> Optional[str]:
    """
    Detect and execute Urdu task commands directly without calling the AI API.

    Supported patterns:
    - "<title> شامل کریں"           → add task
    - "فہرست دکھائیں" / "کام دکھائیں" → list tasks
    - "کام حذف کریں: <title>"       → delete task by title
    - "کام مکمل کریں: <title>"      → complete task by title

    Returns the response string if a command was matched, or None otherwise.
    """
    text = _strip_urdu_mode_prefix(message).strip()

    # --- list tasks ---
    if any(kw in text for kw in _URDU_LIST_KEYWORDS):
        logger.info("Urdu command: list_tasks")
        result = await _execute_tool("list_tasks", {"user_id": user_id})
        # Wrap in Urdu framing if the result is English
        if result.startswith("Your tasks:"):
            result = "آپ کے کام:\n" + result[len("Your tasks:"):].strip()
        elif result.startswith("You have no tasks"):
            result = "آپ کے پاس ابھی کوئی کام نہیں ہے۔ کیا آپ ایک نیا کام شامل کرنا چاہتے ہیں؟"
        return result

    # --- add task: "<title> شامل کریں" ---
    if _URDU_ADD_KEYWORD in text:
        title = text.replace(_URDU_ADD_KEYWORD, "").strip()
        if title:
            logger.info("Urdu command: add_task title=%r", title)
            result = await _execute_tool("add_task", {"user_id": user_id, "title": title})
            if result.startswith("Task created:"):
                task_title = title
                return f"کام شامل کر دیا گیا: '{task_title}' ✅"
            return result

    # --- delete task: "کام حذف کریں: <title>" ---
    if _URDU_DELETE_KEYWORD in text:
        colon_idx = text.find(":")
        if colon_idx != -1:
            title = text[colon_idx + 1:].strip()
        else:
            title = text.replace("کام حذف کریں", "").replace(_URDU_DELETE_KEYWORD, "").strip()
        if title:
            logger.info("Urdu command: delete_task title=%r", title)
            task_id = await _find_task_id_by_title(user_id, title)
            if task_id is None:
                return f"مجھے \"{title}\" نام کا کوئی کام نہیں ملا۔ اپنے کام دیکھنے کے لیے \"کام دکھائیں\" لکھیں۔"
            result = await _execute_tool("delete_task", {"user_id": user_id, "task_id": task_id})
            if "deleted successfully" in result:
                return f"کام حذف کر دیا گیا: '{title}' 🗑️"
            return result

    # --- complete task: "کام مکمل کریں: <title>" ---
    if _URDU_COMPLETE_KEYWORD in text:
        colon_idx = text.find(":")
        if colon_idx != -1:
            title = text[colon_idx + 1:].strip()
        else:
            title = text.replace("کام مکمل کریں", "").replace(_URDU_COMPLETE_KEYWORD, "").strip()
        if title:
            logger.info("Urdu command: complete_task title=%r", title)
            task_id = await _find_task_id_by_title(user_id, title)
            if task_id is None:
                return f"مجھے \"{title}\" نام کا کوئی کام نہیں ملا۔ اپنے کام دیکھنے کے لیے \"کام دکھائیں\" لکھیں۔"
            result = await _execute_tool("complete_task", {"user_id": user_id, "task_id": task_id})
            if result.startswith("Task completed:"):
                return f"کام مکمل ہو گیا: '{title}' ✅"
            return result

    return None


async def _fallback_response(message: str, user_id: str) -> str:
    """
    Handle a request without calling Gemini.
    Uses the NL intent engine; falls back to the service-unavailable message
    only when no intent is recognised.
    """
    # Strip URDU MODE prefix before parsing
    clean = _strip_urdu_mode_prefix(message)
    intent = _parse_nl_intent(clean)
    if intent is not None and intent.action != "unknown":
        logger.info("Fallback NL intent: action=%s", intent.action)
        return await _execute_nl_intent(intent, user_id)

    logger.info("Fallback: unrecognized request, returning service-unavailable message")
    return _AI_UNAVAILABLE_MSG


async def _call_gemini(
    client: genai.Client,
    contents: list,
    system_instruction: str,
) -> Optional[types.GenerateContentResponse]:
    """
    Make a single Gemini generate_content call.

    Returns the response object on success, or None if the call fails.
    Logs the exception detail so it appears in the server console.
    """
    try:
        response = await client.aio.models.generate_content(
            model="gemini-2.0-flash",
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                tools=[TOOL_DECLARATIONS],
                temperature=0.2,
            ),
        )
        return response
    except Exception as e:
        logger.error("Gemini API call failed — %s: %s", type(e).__name__, e)
        return None


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

async def run_agent(messages: list[dict], user_id: str) -> str:
    """
    Run the Gemini-powered agent with conversation history and tool calling.

    Args:
        messages: List of {"role": "user"|"assistant", "content": "..."} dicts
        user_id: The user's UUID string, passed to all tool calls

    Returns:
        The agent's response text
    """
    # ------------------------------------------------------------------ #
    # 0. Short-circuit: handle recognised commands without AI            #
    #    Priority: Urdu commands → NL intent engine                     #
    # ------------------------------------------------------------------ #
    last_user_msg = next(
        (m["content"] for m in reversed(messages) if m["role"] == "user"), ""
    )

    # Urdu commands
    urdu_result = await _try_urdu_command(last_user_msg, user_id)
    if urdu_result is not None:
        return urdu_result

    # English NL intent (regex-based, no AI needed)
    clean_msg = _strip_urdu_mode_prefix(last_user_msg)
    nl_intent = _parse_nl_intent(clean_msg)
    if nl_intent is not None and nl_intent.action != "unknown":
        logger.info("NL intent matched (pre-Gemini): action=%s", nl_intent.action)
        return await _execute_nl_intent(nl_intent, user_id)

    # ------------------------------------------------------------------ #
    # 1. Validate API key before touching Gemini                          #
    # ------------------------------------------------------------------ #
    api_key = settings.google_api_key  # GOOGLE_API_KEY preferred, GEMINI_API_KEY as fallback
    if not api_key:
        logger.error(
            "No Gemini API key configured. "
            "Set GOOGLE_API_KEY (or GEMINI_API_KEY) in backend/.env and restart."
        )
        return await _fallback_response(last_user_msg, user_id)

    client = genai.Client(api_key=api_key)

    # ------------------------------------------------------------------ #
    # 2. Build conversation history for Gemini                           #
    # ------------------------------------------------------------------ #
    contents = []
    for msg in messages:
        role = "user" if msg["role"] == "user" else "model"
        contents.append(types.Content(role=role, parts=[types.Part.from_text(text=msg["content"])]))

    system_instruction = (
        SYSTEM_PROMPT
        + f"\n\nCurrent user_id: {user_id}\nALWAYS pass this user_id to every tool call."
    )

    # Track whether any tools were executed so fallback messages are accurate
    tools_executed = False

    # ------------------------------------------------------------------ #
    # 3. Agentic loop: call Gemini → execute tools → repeat until text   #
    # ------------------------------------------------------------------ #
    max_iterations = 5
    for iteration in range(max_iterations):
        logger.info(
            "Gemini request: iteration=%d, model=gemini-2.0-flash, messages=%d",
            iteration, len(contents),
        )

        response = await _call_gemini(client, contents, system_instruction)

        if response is None:
            # Gemini call failed — use fallback
            logger.warning("Gemini unavailable on iteration %d, routing to fallback", iteration)
            if tools_executed:
                return (
                    "I've completed the requested actions, but I'm having trouble generating "
                    "a full response right now. Please check your task list to confirm the changes."
                )
            return await _fallback_response(last_user_msg, user_id)

        logger.info("Gemini response received: iteration=%d", iteration)

        # Check if the response contains function calls
        candidate = response.candidates[0]
        parts = candidate.content.parts
        function_calls = [p for p in parts if p.function_call is not None]

        if not function_calls:
            # No tool calls — extract and return the text response
            text_parts = [p.text for p in parts if p.text]
            return " ".join(text_parts) if text_parts else "I'm sorry, I couldn't process that request."

        # Append the model's tool-call response to contents
        contents.append(candidate.content)

        # Execute each function call
        function_response_parts = []
        for part in function_calls:
            fc = part.function_call
            args = dict(fc.args) if fc.args else {}
            if "user_id" not in args:
                args["user_id"] = user_id
            logger.info("Executing tool: %s with args keys=%s", fc.name, list(args.keys()))
            result = await _execute_tool(fc.name, args)
            logger.info(
                "Tool result (%s): %s",
                fc.name,
                result[:120] if len(result) > 120 else result,
            )
            tools_executed = True
            function_response_parts.append(
                types.Part.from_function_response(
                    name=fc.name,
                    response={"result": result},
                )
            )

        # Append function responses so Gemini can summarise them
        contents.append(types.Content(role="user", parts=function_response_parts))

    # Exhausted max_iterations
    return "I completed the requested actions. Is there anything else you'd like to do?"
