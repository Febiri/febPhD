# HANDOFF — Zotero Audio Mentor

## Session Goal
Fix Zotero engine persistence (papers vanished after a while), verify all backend
engines, and polish UI/UX to `DESIGN_SPEC.md` (human-crafted, zero AI-slop).

## Completed

### Persistence root cause + fix
- Root cause 1: on Vercel serverless the DB path resolves to ephemeral `/tmp/zotero_audio.db`,
  wiped per cold start. `data/seed_papers.json` re-seeds 4 demo papers, so users only ever saw
  "cache/temporary" papers after a while.
- Root cause 2: `database.py` silently fell back to a shared stale temp DB (split-brain, data loss).
- `backend/config.py`: rewrote DB resolution. Added `REMOTE_DB_URL` (postgres only), `STORAGE_MODE`,
  `IS_PERSISTENT`, `DATABASE_FILE`. Explicit postgres vs sqlite branches for serverless/local.
- `backend/database.py`: added module-level `STORAGE_INFO`; rewrote `_create_safe_engine` with 4
  tiers (Postgres -> configured SQLite -> process-unique temp via `tempfile.mkstemp` (never reuse a
  stale shared temp) -> in-memory); added `_is_temp_path`; durable flag computed from path.
- `backend/main.py`: imports `STORAGE_INFO, SessionLocal`; added `_storage_payload()` and
  `GET /api/storage-status`; `/api/settings` includes `storage`; `POST /api/sync` re-reads from a
  fresh session and returns `total_papers`, `durable_storage`, `storage`, `storage_warning`;
  `/api/health` now includes storage; duplicate health route renamed to `/api/health/detailed`.
- `backend/twin_agent.py`: `GitHubConnectorService.get_status` error branches return
  `username`, `authenticated`, `message` (stable contract).
- `tests/test_pdf_engines.py`: GitHub section validates contract and SKIPs live repo count when
  unauthenticated.
- Verified live Zotero sync: library `22566505`, 9 top-level papers synced (25 items incl
  attachments), 15 papers persisted after re-read. Local `STORAGE_INFO` = local-sqlite, durable.

### Frontend
- `frontend/home.html` (previous pass): solid single-row header (h-18 = 72px), single-line brand,
  mobile drawer, eyebrow instead of pill, solid brand headline, backdrop-blur removed. Passes gates
  at 1440x900 and 390x844.
- `frontend/index.html` (`/app`) this pass:
  - Replaced crowded header (6 right-side controls, voice `<select>` in navbar, emoji flags) with a
    clean single row: brand + 5 nav links (Corner, Conferences, Digital Twin, Radar, Reviewer) +
    exactly 2 actions (Sync Zotero secondary, Upload PDF primary) + one icon overflow menu.
  - Overflow `<details>` menu holds Speaking Voice select, Load Demo Papers, Keyboard Shortcuts,
    API & Voice Settings (all original IDs/handlers preserved: `quick-voice-select`,
    `btn-load-samples`, `triggerZoteroSync`, etc.). Added `.menu-summary` CSS to hide marker.
  - Fixed broken image: removed empty `src=""` on `#lightbox-img` (was requesting `/app`).
  - Fixed mobile page overflow: stats strip now `flex-wrap` (was leaking 437px at 390); dividers/gaps
    simplified. Verified 384 <= 390.
  - De-AI'd controls: replaced emoji icons (books/headphone/clock/flash, mode + filter tabs, resume
    button) with inline SVG or plain text; cleaned JS-generated badge text (Full Paper / Summary).

## Audit Results (Pass 2 — clean)
- `/app` @ 1440x900: headerHeight 65, headerOverflow false, pageOverflow false, navLinks 5,
  controls >44px: none, header emojis: none, brokenImages: none, rawMarkupHits: none.
- `/app` @ 390x844: headerHeight 65, headerOverflow false, pageOverflow false (scrollWidth 384).
  Overflow menu opens, panel in view (112–368 of 390), voice select has 10 options.
- Console: 0 errors (1 benign warning). Upload modal opens; form/submit present.
- `tests/test_pdf_engines.py`: all 10 suites PASS (GitHub live read SKIP without token).

## Remaining (next session)
1. UI polish + emoji removal on other pages (emoji counts): `agent.html` ~79, `reviewer.html` ~43,
   `conferences.html` ~29, `radar.html` ~25, `grants.html` ~21, `lab_connector.html` ~20. Apply the
   same header contract (single row 64–80px, <=5–6 nowrap nav links, <=2 right actions, no emoji in
   controls) and run the DOM gate at 1440x900 + 390x844 for each.
2. True cloud persistence not enabled: Supabase `papers` table exists but anon key gets
   `401 permission denied`. Needs `SUPABASE_DB_URL` (with DB password) to activate durable Postgres
   on serverless. Placeholder only in `.env`.
3. GitHub live repo read needs `GITHUB_TOKEN` (currently empty -> 403 rate limit; degrades to SKIP).
4. Optional cleanup: stray `backend/zotero_audio.db` (empty), `zotero_audio.db-shm/-wal` should be
   gitignored; `.playwright-mcp/` and `audit-*.png` artifacts are untracked.

## Environment
- Dev server: `http://127.0.0.1:8000` (uvicorn), log `C:\Users\febir\AppData\Local\Temp\opencode\uvicorn.log`.
- Canonical local DB: `zotero_audio.db` (15 papers). `DATABASE_URL=sqlite:///./zotero_audio.db`.
- Run engine tests: `python tests\test_pdf_engines.py`.
