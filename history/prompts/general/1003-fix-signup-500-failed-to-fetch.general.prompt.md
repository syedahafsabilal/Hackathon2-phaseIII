---
name: Fix signup 500 and failed to fetch
description: Diagnosed and fixed 500 Internal Server Error on POST /api/auth/register caused by stale Neon.tech DB connections, and fixed frontend "Failed to fetch" caused by unsafe JSON error parsing.
type: general
stage: general
date: 2026-03-16
surface: agent
model: claude-sonnet-4-6
feature: none
branch: main
labels: ["bug-fix", "backend", "frontend", "database", "neon", "sqlalchemy", "error-handling"]
---

## Prompt

fix this error says failed to fetch when user sign up
INFO:     127.0.0.1:50935 - "POST /api/auth/register HTTP/1.1" 500 Internal Server Error
ERROR:    Exception in ASGI application
Traceback (most recent call last):
  File "C:\Users\Ali\AppData\Local\Programs\Python\Python314\Lib\site-packages\sqlalch...

## Response

### Root Cause 1 — Backend 500

Neon.tech serverless PostgreSQL idles/drops connections after inactivity. SQLAlchemy's connection pool handed out a dead connection on the first request after idle → asyncpg crash → unhandled exception → 500.

**Fix:** `backend/config/database.py`
```python
engine = create_async_engine(
    _db_url,
    echo=False,
    connect_args=_connect_args,
    pool_pre_ping=True,   # validate connections before use
    pool_recycle=300,     # recycle after 5 min (before Neon idle timeout)
)
```

### Root Cause 2 — Frontend "Failed to fetch"

`api.ts` called `res.json()` directly on the 500 response. If the body wasn't valid JSON or CORS headers were missing on the error response, this threw a `SyntaxError` which surfaced as the generic "Failed to fetch".

**Fix:** `frontend/lib/api.ts`
- Wrapped `fetch()` in try/catch for network-level errors
- Added `parseErrorResponse()` helper that safely parses JSON, handles FastAPI 422 validation arrays, and falls back to a descriptive string

## Files Modified

- `backend/config/database.py` — added `pool_pre_ping=True`, `pool_recycle=300`
- `frontend/lib/api.ts` — added `parseErrorResponse()` helper, wrapped fetch in try/catch for `register` and `login`

## Outcome

- Registration no longer returns 500 on first request after DB idle
- Frontend shows clear error messages instead of "Failed to fetch"
- 422 validation errors (e.g. "Password must contain at least one uppercase letter") now shown properly
