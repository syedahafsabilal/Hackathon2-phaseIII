---
id: 1007
title: API Helper and Task List Component
stage: general
date: 2026-03-18
surface: agent
model: claude-sonnet-4-6
feature: none
branch: main
user: Ali
command: chat
labels: ["api","frontend","tasks","next.js","environment-variables"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - frontend/lib/api.js
  - frontend/components/TaskList.jsx
  - frontend/\.env.local.example
tests:
  - none
---

## Prompt

I have a full-stack project with a Next.js frontend and a FastAPI backend deployed on Hugging Face.

I want you to:

Write a small API helper file (api.js) for my frontend that fetches data from the backend.

Make sure it uses an environment variable NEXT_PUBLIC_API_BASE_URL for the backend URL, so it works both locally (localhost) and in production (Hugging Face backend URL).

Include example functions like fetchTasks() and addTask(title).

Show an example of using these functions in a React component that displays a task list.

Make the code clean, short, and ready-to-use — the developer should be able to copy it directly into the frontend project. my hugging face deployed backend url https://hafsabilal-todoappxai.hf.space

## Response snapshot

Created three files:
- `frontend/lib/api.js` — JS API helper using `NEXT_PUBLIC_API_BASE_URL`, covering auth, tasks (fetchTasks, addTask, updateTask, completeTask, deleteTask), and chat.
- `frontend/components/TaskList.jsx` — React component demonstrating fetchTasks, addTask, completeTask, deleteTask with loading/error states.
- `frontend/.env.local.example` — Template for local vs production env var.

The existing `frontend/lib/api.ts` (TypeScript) was left untouched.

## Outcome

- ✅ Impact: Developer can drop api.js and TaskList.jsx into any Next.js project and immediately connect to the HF backend by setting NEXT_PUBLIC_API_BASE_URL.
- 🧪 Tests: none
- 📁 Files: frontend/lib/api.js, frontend/components/TaskList.jsx, frontend/.env.local.example
- 🔁 Next prompts: Add TypeScript types to api.js if migrating; wire TaskList into a page route; set env var in Vercel dashboard.
- 🧠 Reflection: Project already had api.ts — api.js is a simpler JS copy for developers who prefer plain JS or want a standalone reference.

## Evaluation notes (flywheel)

- Failure modes observed: none
- Graders run and results (PASS/FAIL): n/a
- Prompt variant (if applicable): none
- Next experiment (smallest change to try): add SWR/React Query caching wrapper around fetchTasks
