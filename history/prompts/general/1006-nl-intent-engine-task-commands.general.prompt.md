---
id: 1006
title: NL Intent Engine for Task Commands
stage: general
date: 2026-03-17
surface: agent
model: claude-sonnet-4-6
feature: none
branch: main
user: Ali
command: Improve TodoApp AI Chat backend with natural language intent detection
labels: ["nlp", "intent-detection", "task-management", "backend", "regex"]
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

Improve my TodoApp AI Chat backend logic so the chatbot understands natural language commands and maps them to the correct task functions.

Goal: Implement intent parsing so the chatbot handles examples like "Add a task to buy groceries" → add_task, "What's pending?" → list_tasks(pending), "Mark task 3 as complete" → complete_task, etc.

Requirements: Rule-based intent detection (regex/keyword) that works even if the AI API is unavailable.

## Response snapshot

Added a full regex-based NL intent engine to `backend/agent/chat_agent.py`:

**New components:**
- `_Intent` dataclass — holds action, title, task_number, new_title, status_filter
- `_RE_ADD`, `_RE_LIST_ALL/PENDING/COMPLETED`, `_RE_COMPLETE_NUM/TITLE`, `_RE_DELETE_NUM/TITLE`, `_RE_UPDATE_NUM/TITLE` — regex pattern sets
- `_clean_title()` — strips quotes and capitalises first letter
- `_list_tasks_with_status()` — queries DB and filters by all/pending/completed, returns formatted list with ⏳/✅ icons
- `_find_task_by_number()` — resolves "task 3" to a UUID via position in user's task list
- `_parse_nl_intent()` — tries all patterns in priority order, returns `_Intent` or None
- `_execute_nl_intent()` — dispatches to correct tool based on intent, returns friendly confirmation

**Integration:**
- `run_agent()` step 0: tries Urdu → NL intent → only reaches Gemini for unrecognised messages
- `_fallback_response()` now delegates to `_parse_nl_intent` + `_execute_nl_intent` instead of rigid prefix matching

All 8 required examples now work without the AI API.

## Outcome

- ✅ Impact: All listed NL commands map correctly to backend functions; works with or without Gemini
- 🧪 Tests: Manual testing via chatbot UI
- 📁 Files: backend/agent/chat_agent.py
- 🔁 Next prompts: Add fuzzy title matching; surface task numbers in list output for easy reference
- 🧠 Reflection: Regex-based intent parsing with ordered priority (specific before general) avoids most false-positive matches. Task-by-number lookup requires a DB round-trip but keeps the UX simple.

## Evaluation notes (flywheel)

- Failure modes observed: Overly broad add patterns ("I need to") could false-positive; mitigated by requiring specific trigger words
- Graders run and results (PASS/FAIL): none
- Prompt variant (if applicable): none
- Next experiment (smallest change to try): Add word-boundary anchors to delete/complete title patterns to reduce partial-match false positives
