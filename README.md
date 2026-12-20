# Darius — talk once, reach a thousand

**Darius is the outward-facing agent for DM-led businesses.** Every agent you have met talks to
you; Darius talks to your customers. It interviews them, turns the conversation into a living
record, and helps you close with a Flutterwave payment link.

It turns a shared link into a semi-structured interview, pours every answer into a living,
queryable spreadsheet, and keeps the conversation open until the booking is closed.

A monolithic FastAPI PWA: one process serves the API, the SPA frontend and the PWA shell.
No build step, no Node, no queues — `uvicorn main:app` and you're live.

> Full product digest + flow definitions: [`docs/DESIGN.md`](docs/DESIGN.md)
> Category research and pitch language: [`docs/POSITIONING.md`](docs/POSITIONING.md)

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

First run creates `darius.db` (SQLite). Sign up, spawn an agent (or start from the photographer,
event-planner, or makeup-artist template), and share the `/c/{slug}` link.

## The three-minute demo

One vertical, one complete loop — the photographer:

1. **Landing → login.** The line to open with: “Every agent you have met talks to you. Darius
   talks to your customers.”
2. **Create agent → Photographer template.** Show the brief turning into a schema, persona, and
   opening line. Set the deposit link to a Flutterwave payment page in Setup.
3. **Open `/c/{slug}` on a phone.** Paste a real-shaped DM: “Hi, I’m Bidemi. I need a family
   portrait for my mum’s 60th. This Sunday, six people, Lekki. Budget 150k. WhatsApp 0803 999
   8877.” The agent asks one thing at a time and the record fills live.
4. **Records → ask “who has a budget over 100k?”** Show the segment highlight, open Bidemi’s
   booth, and send the deposit link from the lead card. The same thread shows the Flutterwave
   message.
5. **Close.** “The conversation was the form. The record is the database. The deposit link is
   the close.”

### Seeded sample workspace

For a dashboard that is alive before the first live interview:

```bash
.\.venv\Scripts\python.exe scripts\seed_sample.py
```

This creates **Sample — Ada Studio**, a live `/c/sample-ada-studio` link, four labelled
leads, a brand colour and tagline, and seven owner-knowledge facts (pricing, packages,
services, availability, policies, turnaround, portfolio). The payment link is intentionally
empty — paste your own Flutterwave page in Setup, or seed it directly with
`--payment-link https://flutterwave.com/pay/...`. Rebuild with `--reset`; the script refuses
to touch a non-sample agent that happens to use the same slug.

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

If a demo machine's clock is behind a freshly rotated provider certificate, AgentRouter can
report "certificate is not yet valid." Set `DARIUS_SSL_ALLOW_CLOCK_SKEW=1` on that machine: it
still verifies the certificate chain and signature, but skips the date window. Do not enable it
in production. The real fix is to sync the machine clock.

To use Gemini instead, set `DARIUS_AI_PROVIDER=gemini` and provide
`DARIUS_SERVER_AI_KEY` (Google AI Studio). Users can still add their own key in Settings.

## Verification

`tests/lagos_dm_set.json` holds fifty real-shaped Lagos DM messages across photography, events,
and beauty: naira shorthand, Pidgin, relative dates, and casual phone numbers. The benchmark
runs those conversations through the same interview prompt and checks the extracted record:

```bash
.\.venv\Scripts\python.exe tests\eval_lagos_dms.py
.\.venv\Scripts\python.exe tests\eval_lagos_dms.py --only photo-family-pidgin --verbose
```

The current set passes **10/10 conversations** on hard checks (name, budget, phone, guest/face
count). Dates are reported as warnings because “this weekend” or “next month” can resolve
differently by run date. On a demo machine with a skewed clock, add `--insecure` for the
benchmark process only; the app keeps normal certificate verification.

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
   - `DARIUS_UPLOADS` — optional upload folder; defaults to `uploads/` beside the database
     (inside the `/data` volume when `DARIUS_DB=/data/darius.db`)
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
| Vertical starter templates (photographer / event planner / makeup artist) | Create-agent modal → template picker |
| Per-agent Flutterwave deposit link | Setup → "Deposit link" |
| One-tap deposit send with naira amount preview | Mobile lead card → "Send deposit link" |
| Mobile lead cards (table becomes cards below 760 px) | Records tab |
| Schema drafting from a plain-language brief | Setup → "re-draft with AI" / at creation |
| Mandatory name capture (people, not guest numbers) | Schema (first required field) → Records + Inbox |
| Semi-structured interviews (one question at a time, adaptive) | Public chat `/c/{slug}` |
| Owner knowledge base — grounded answers with source chips | Setup → "Owner knowledge"; chips in public chat + Inbox/booth |
| Brand colour + tagline on the public chat | Setup → "Public brand" |
| Photos in chat — attach, vision reply, lightbox | Public chat composer; thumbnails in Inbox + booth |
| Chat v2 — typing, retries, idempotent sends, jump-to-latest | `static/js/chat.js` + `styles.css` |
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
- `GET/POST /api/agents/{id}/knowledge` — `PUT/DELETE /api/knowledge/{id}` — owner knowledge
- Public: `GET /api/public/agents/{slug}` — `POST /api/public/agents/{slug}/join` —
  `POST /api/public/upload` — `POST /api/public/message` — `GET /api/public/thread/{session_token}`
  — `GET /media/{token}` (uploaded images)

Interactive docs at `/docs` (FastAPI auto).

## Notes

- SQLite in WAL mode; fine for a small team. On Railway use a volume (`DARIUS_DB=/data/darius.db`);
  swap `db.py` for Postgres later if you outgrow it.
- The interviewer keeps a scratchpad note per conversation (fields already asked) — no repeats.
  Required fields are a minimum, not an ending: the interview closes only when the schema is
  covered or the person signals they are done, so capturing a name does not end the chat.
- Nigerian mobile numbers are normalized whether typed as `0803 123 4567`, `0706-555-0192`, or
  `+234 806 444 5566`; a deterministic fallback rescues a number the model misses.
- The Flutterwave integration is a per-agent payment-link hand-off, not a native API integration.
  Nothing in the product claims otherwise.
- Owner knowledge is retrieved deterministically (lexical + intent scoring in
  `ai.select_knowledge`) — no embedding store or extra model call. Replies store only the facts
  the model says it used in `messages.meta_json`; with no matching fact the prompt tells the
  agent to promise a team follow-up instead of inventing prices or policies.
- Chat images are capped at 6 MB, sniffed by magic bytes (JPEG/PNG/WebP), stored under
  `DARIUS_UPLOADS` (default `uploads/` next to `darius.db`), and served from unguessable
  `/media/{token}` URLs. No multipart dependency is required.
- Query operates over up to 400 records per call; batch your thinking or add embeddings later.
- Built as an entry for the **AI in Nigeria × Flutterwave AI Startup Challenge** — the
  freelancer/merchant use case (bio link → interview → qualified lead → Flutterwave payment link
  in the same thread) is the headline demo.
