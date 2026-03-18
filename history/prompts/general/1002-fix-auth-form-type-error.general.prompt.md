---
id: 1002
title: Fix Auth Form Type Error
stage: general
date: 2026-03-16
surface: agent
model: claude-sonnet-4-6
feature: none
branch: main
user: Ali
command: fix vercel deploy type error
labels: ["bugfix","typescript","auth","vercel"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - frontend/components/auth/form.tsx
tests:
  - none
---

## Prompt

fix this error i faced when i tryed to deploy my app on vercel  Linting and checking validity of types  ...Failed to compile.

./components/auth/form.tsx:74:9
Type error: Type 'string | null' is not assignable to type 'boolean'.
  Type 'null' is not assignable to type 'boolean'.

  72 |
  73 |       if (type === 'login') {
> 74 |         success = await login(formData.email, formData.password);
     |         ^
  75 |       } else {
  76 |         success = await register(formData.name, formData.email, formData.password);
  77 |       }

## Response snapshot

The `login` and `register` functions in `auth-context.tsx` return `Promise<string | null>` (a JWT token or null), but `success` was declared as `boolean`. Fixed by wrapping each call with `!!()` to coerce to boolean: `!!(await login(...))` and `!!(await register(...))`.

## Outcome

- ✅ Impact: Vercel build type error resolved; auth form now type-safe
- 🧪 Tests: none run
- 📁 Files: frontend/components/auth/form.tsx (lines 74, 76)
- 🔁 Next prompts: Redeploy to Vercel to confirm build passes
- 🧠 Reflection: Return type mismatch between context interface and usage variable type

## Evaluation notes (flywheel)

- Failure modes observed: TypeScript strict mode catches null-vs-boolean mismatch at build time
- Graders run and results (PASS/FAIL): none
- Prompt variant (if applicable): none
- Next experiment (smallest change to try): alternatively change the context return type to boolean if token is not needed downstream
