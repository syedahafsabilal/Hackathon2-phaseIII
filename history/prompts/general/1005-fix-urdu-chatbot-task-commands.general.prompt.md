---
id: 1005
title: Fix Urdu Chatbot Task Commands
stage: general
date: 2026-03-16
surface: agent
model: claude-sonnet-4-6
feature: none
branch: main
user: Ali
command: Fix the Urdu chatbot task command system in my TodoApp project.
labels: ["urdu", "chatbot", "task-management", "bug-fix", "backend"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - backend/agent/chat_agent.py
tests:
  - none
---

## Prompt

Fix the Urdu chatbot task command system in my TodoApp project.

Problem

When the user types a task command in Urdu (example: "دودھ خریدیں شامل کریں"), the chatbot responds with "Please try again in a moment" and the task is not adکام حذف کریں: <نام>" — کام حذف کریں
• "کام مکمل کریں: <نام>" — کام مکمل کریں

Ensure the task is actually created in the database when the user types an Urdu add command.

Do not rely on the AI API for these basic commands — handle them directly in the backend logic.

Keep the UI and chat design the same.

## Response snapshot

Added Urdu command interception to `backend/agent/chat_agent.py`:

1. Added three new constants: `_URDU_ADD_KEYWORD`, `_URDU_LIST_KEYWORDS`, `_URDU_DELETE_KEYWORD`, `_URDU_COMPLETE_KEYWORD`.
2. Added `_strip_urdu_mode_prefix()` — strips the `[URDU MODE: ...] ` prefix the frontend prepends to every message.
3. Added `_try_urdu_command()` — detects and directly executes Urdu task commands (add/list/delete/complete) without calling Gemini. Returns Urdu confirmation messages.
4. Wired `_try_urdu_command` as step 0 in `run_agent()`, short-circuiting before any Gemini call.
5. Removed two now-redundant `last_user_msg` re-assignments inside `run_agent`.

Supported Urdu command patterns:
- `<title> شامل کریں` → add task
- `فہرست دکھائیں` / `کام دکھائیں` / `میرے کام` → list tasks
- `کام حذف کریں: <title>` → delete task by title
- `کام مکمل کریں: <title>` → complete task by title

## Outcome

- ✅ Impact: Urdu task commands now create/list/delete/complete tasks directly in the database without requiring the AI API.
- 🧪 Tests: Manual testing via chatbot UI
- 📁 Files: backend/agent/chat_agent.py
- 🔁 Next prompts: Add Urdu responses from the MCP tools themselves; test edge cases with partial title matches
- 🧠 Reflection: Root cause was twofold: (1) fallback only matched English patterns, (2) no pre-Gemini interception for structured Urdu commands. Both are now fixed.

## Evaluation notes (flywheel)

- Failure modes observed: Urdu commands bypassed by `[URDU MODE: ...]` prefix; English-only fallback patterns; no short-circuit before Gemini call
- Graders run and results (PASS/FAIL): none
- Prompt variant (if applicable): none
- Next experiment (smallest change to try): Add Urdu to the `_fallback_response` function as a second layer of defence
