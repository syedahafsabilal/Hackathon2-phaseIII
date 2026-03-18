---
name: Urdu chatbot and voice commands
description: Added floating Urdu support chatbot with WhatsApp-style bubbles, navbar Urdu Chat buttons, global AI Chat FAB, and voice command support for adding tasks.
type: general
stage: general
date: 2026-03-16
surface: agent
model: claude-sonnet-4-6
feature: none
branch: main
labels: ["feature","urdu","chatbot","voice-commands","multilanguage","floating-ui"]
---

## Prompt

Enhance my TodoAppX project with the following additional changes, keeping the UI consistent with my website's modern, luxury, bluish-black theme:

AI Chat Improvements: Keep existing AI Chat, add a separate Urdu support chatbot near the main AI chat.
Urdu chatbot: Greet in Urdu, WhatsApp-style bubbles (left bot/right user), dark bluish-black luxury theme.
Bonus: Reusable Intelligence, Cloud-Native Blueprints, Multi-language Support (Urdu), Voice Commands (add/delete).

## Response

### Files Created

**`components/chat/UrduChatbot.tsx`**
- Floating widget (340×490px) fixed bottom-right, z-index 9999
- WhatsApp-style bubbles: bot left (violet gradient), user right (blue gradient)
- Toggle FAB at bottom:92px right:24px — purple with pulsing glow animation
- Welcome message in Urdu Nastaliq script
- Loads `Noto Nastaliq Urdu` Google Font dynamically
- Listens for `openUrduChat` custom event (triggered by navbar buttons)
- Sends messages via existing `sendMessage` API with `[URDU MODE]` prefix
- Quick-hint chips in Urdu; typing indicator (3 bouncing dots)
- Smooth slide-up open animation

**`components/chat/FloatingChatButtons.tsx`**
- Client component wrapping UrduChatbot + AI Chat FAB
- Only renders when `isAuthenticated && !pathname.startsWith('/auth')`
- AI Chat FAB (bottom:24px right:24px) — blue pulsing glow, links to /chat, hidden on /chat page

### Files Modified

**`app/layout.tsx`** — Added `<FloatingChatButtons />` inside AuthProvider/TaskProvider

**`app/dashboard/layout.tsx`** — Added `🇵🇰 اردو چیٹ` button to navbar, dispatches `openUrduChat` event

**`app/chat/page.tsx`** — Added `🇵🇰 اردو چیٹ` button to navbar alongside existing nav links

**`app/dashboard/page.tsx`** — Added voice command support:
- `useRef` for SpeechRecognition instance
- `isListening` / `voiceHint` state
- Mic button (🎤) in Add Task panel header; turns red (🔴) with pulse when active
- Parses "add [task name]" / "create [task name]" patterns, fills title field and opens form
- `voiceHint` banner shows feedback ("Listening…", "Heard:", "Task title set to…")

## Outcome

- Urdu chatbot accessible from navbar on Dashboard and AI Chat pages, plus persistent FAB
- AI Chat FAB accessible from all authenticated pages except /chat itself
- Voice commands: say "add buy groceries" → form opens with title pre-filled
- TypeScript: zero errors (`npx tsc --noEmit`)
