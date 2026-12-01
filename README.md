# Darius — talk once, reach a thousand

**Spawn conversational agents that interview people at scale and pour their answers into a
living, queryable spreadsheet — then talk back.**

A monolithic FastAPI PWA: one process serves the API, the SPA frontend and the PWA shell.
No build step, no Node, no queues — `uvicorn main:app` and you're live.

> Full product digest + flow definitions: [`docs/DESIGN.md`](docs/DESIGN.md)

---

## Quick start

```bash
bash run.sh          # installs deps + serves on http://localhost:8000
# Windows
run.bat
# or
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

First run creates `darius.db` (SQLite). Sign up, spawn an agent, share the `/c/{slug}` link.

## AI — AgentRouter by default, Gemini optional

The workspace administrator picks the provider with `DARIUS_AI_PROVIDER`:

- **`agentrouter`** (recommended) — every interview, extraction, query, and reply runs on the
  managed AgentRouter key. Users need no key and see the provider as admin-managed.
- **`gemini`** — Google AI Studio, using a per-user key first and the server key as fallback.
- **`auto`** — AgentRouter when a key is configured, otherwise Gemini.

```env
DARIUS_AI_PROVIDER=agentrouter
DARIUS_AGENTROUTER_KEY=sk-…            # managed by the administrator
DARIUS_AGENTROUTER_MODEL=gpt-6.2-sol   # or gpt-6.2-astra
DARIUS_AGENTROUTER_REASONING=low       # Sol only; Astra rejects the hint
```

AgentRouter speaks the OpenAI **Responses API** (`/v1/responses`), not chat completions, and the
gateway only answers clients that identify as a coding tool — Darius sends a
`codex_cli_rs` User-Agent. The GPT-6.2 models reject `temperature`, so Darius never sends it.
`gpt-6.2-sol` is the default for speed; `gpt-6.2-astra` is available for heavier drafts.
**Test connection** in Settings pings the active provider and reports the exact model and source.
If AgentRouter is unreachable, AI features pause with a clear message — nothing is faked.

To use Gemini instead, set `DARIUS_AI_PROVIDER=gemini` and provide
`DARIUS_SERVER_AI_KEY` (Google AI Studio). Users can still add their own key in Settings.

## Deploy to Railway

The repo is Railway-ready: `railway.json` (Nixpacks + `uvicorn` on `$PORT`) sits at the repo
root, next to `requirements.txt`.

1. Push the project to GitHub. In Railway: **New Project → Deploy from GitHub repo** and leave
   **Root Directory** at the repository root.
2. Add variables (Railway → your service → Variables):
   - `DARIUS_AI_PROVIDER` — `agentrouter` (recommended) or `gemini`
   - `DARIUS_AGENTROUTER_KEY` — your AgentRouter key (required for AgentRouter)
   - `DARIUS_AGENTROUTER_MODEL` — optional, defaults to `gpt-6.2-sol`
   - `DARIUS_SERVER_AI_KEY` — Google AI Studio key (required only for Gemini mode)
   - `DARIUS_DEFAULT_MODEL` — optional Gemini model, defaults to `gemini-3.5-flash`
3. **Attach a volume** (Railway → service → Volumes, mount path `/data`) and set
   `DARIUS_DB=/data/darius.db`. Without it, SQLite resets on every redeploy.
4. Deploy. Generate a domain (Settings → Networking) — the PWA is served from the same origin.

Note: AgentRouter is called server-side, so respondents never see a provider key. If you switch
to Gemini, deploy in a supported region (Railway's US/EU regions are fine) — the API is
geo-restricted, and the app surfaces Google's reason in the UI instead of guessing.

## What's inside (feature → where)

| Feature | Where |
|---|---|
| Spawn agent + shareable link | Dashboard → spawn → Setup tab ("share the net") |
| Schema drafting from a plain-language brief | Setup → "re-draft with AI" / at creation |
| Mandatory name capture (people, not guest numbers) | Schema (first required field) → Records + Inbox |
| Semi-structured interviews (one question at a time, adaptive) | Public chat `/c/{slug}` |
| Downloadable chat pass (reopens the exact thread, any device) | Public chat → first-visit gate / "Save chat pass" |
| Chat → structured records (live extraction) | Records tab |
| Intelligent spreadsheet: computed qualitative columns | Setup (logic editor) + Records ("re-grade") |
| Natural-language query = semantic zoom (all → segment → person) | Records query bar |
| Hand-edited cells (operator fixes a value) | double-click any cell / booth drawer |
| Operator override — step into any booth | Records → booth → / Inbox → name-tag |
| Merged unified stream (each respondent still 1:1) | Inbox tab |
| Broadcast to a filtered slice, "only send to / leave out" | Compose modal (recipient checklist) |
| Raw vs AI-refined sends | Compose mode: raw / refined |
| Delegated mass replies from one instruction | Compose mode: delegate |
| Two-way closure — replies land in the person's own thread | automatic; completed chats reopen |
| AI disclosure by default (trust + NDPA-friendly) | Setup toggle; shown as a chip in public chat |
| Bring-your-own Gemini key / server key | Settings (only when the admin selects Gemini mode) |
| Admin-managed AgentRouter provider | `DARIUS_AI_PROVIDER` + Settings → provider health |
| PWA (installable, offline shell, API always networked) | manifest + sw.js + icons |

## Architecture

```
darius/
├── main.py            # FastAPI: every route + SPA/PWA static serving
├── ai.py              # provider dispatch (AgentRouter + Gemini) for every AI call
├── db.py              # SQLite schema + helpers (WAL)
├── auth.py            # PBKDF2 + bearer tokens
├── config.py          # .env loading
├── docs/DESIGN.md     # feature digest + flows
└── static/            # SPA (vanilla ES modules) + styles + manifest + sw + icons
    ├── js/app.js        # router, login, dashboard, settings
    ├── js/landing.js    # public landing page — story, product art, CTAs
    ├── js/workspace.js  # setup / records / inbox / broadcasts
    ├── js/chat.js       # public 1:1 chat + downloadable chat pass
    ├── js/icons.js      # inline icon set + octopus logo
    ├── js/ui.js         # shared avatars, sheets, empty states
    └── css/styles.css   # scrapbook / neo-editorial aesthetic
```

**One record = one conversation = one respondent.** Operator messages are delivered into the
respondent's own 1:1 thread; respondents never see each other. Completed conversations reopen
whenever the operator sends something, so the loop closes both ways.

## Routes

| Path | What |
|---|---|
| `/` | Public landing page; signed-in visitors see an "Open workspace" action |
| `/login` | Sign in — `/login?mode=signup` opens the create-account tab |
| `/dashboard` | Auth-protected workspace: agents, records, inbox, compose |
| `/agent/{id}` | Workspace deep link for one agent |
| `/settings` | Provider and account settings |
| `/c/{slug}` | Public respondent chat |

## API surface (all JSON, bearer-token auth except `/api/public/*`)

- `POST /api/auth/signup · login · logout` — `GET /api/auth/me`
- `GET/PUT /api/settings` — `POST /api/settings/test`
- `GET/POST /api/agents` — `GET/PUT/DELETE /api/agents/{id}` — `POST /api/agents/{id}/generate-schema`
- `GET /api/agents/{id}/records` — `PUT /api/records/{id}` — `POST /api/agents/{id}/recompute`
- `POST /api/agents/{id}/query` — the semantic zoom
- `GET /api/agents/{id}/stream` — merged inbox — `GET/POST /api/conversations/{id}[/reply|/status]`
- `POST /api/agents/{id}/compose` — raw / refined / delegate — `GET /api/agents/{id}/broadcasts`
- Public: `GET /api/public/agents/{slug}` — `POST /api/public/agents/{slug}/join` —
  `POST /api/public/message` — `GET /api/public/thread/{session_token}`

Interactive docs at `/docs` (FastAPI auto).

## Notes

- SQLite in WAL mode; fine for a small team. On Railway use a volume (`DARIUS_DB=/data/darius.db`);
  swap `db.py` for Postgres later if you outgrow it.
- The interviewer keeps a scratchpad note per conversation (fields already asked) — no repeats.
- Query operates over up to 400 records per call; batch your thinking or add embeddings later.
- Built as an entry for the **AI in Nigeria × Flutterwave AI Startup Challenge** — the
  freelancer/merchant use case (bio link → interview → qualified lead → Flutterwave payment link
  in the same thread) is the headline demo.
