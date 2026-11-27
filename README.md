<div align="center">

# ✦ LifeCanvas Studio — Sunshine Edition

**Every day is an adventure. A universal multi-agent personal lifestyle workspace.**

Entertainment · Dining · Travel · Community · Culture · Wellness · Content · Actions

[Quick start](#quick-start) · [Experiences](#what-it-does) · [Architecture](#agent-architecture) · [Connectors](#connect-your-apps) · [Safety](#safety-and-security) · [API](#api-reference)

![LifeCanvas Studio home](docs/screenshots/01-today.png)

</div>

LifeCanvas brings the fragmented experience of choosing an outing, researching a city, finding a companion, creating a story and coordinating plans into one conversational workspace. A supervisor can dispatch several specialist workflows from the same request; the resulting evidence is shown with provenance, and actions are handled by an explicitly separate approval center. The application is independently implemented as a local personal-assistant prototype, not an official product of any connected provider. Demo mode is entirely local, uses illustrative data and never sends, books or charges anything.

## Sunshine visual edition (v0.4.0)

An independently designed daytime clubhouse theme with sunny primary colors, rounded playful controls, a cheerful illustrated landscape and bright glossy panels. The visual direction evokes classic animated morning adventures, without using official character artwork or logos. All 14 workspaces and backend integrations are retained.

- Sky blue (`#52b8f1`), sunshine yellow (`#ffd238`), cherry red (`#d82342`), meadow green (`#55b34e`), and cloud white (`#f1faff`).
- Original illustrated sunshine, balloons, hills and colorful adventure clubhouse SVG; redesigned category artwork, bold rounded headings, bright red primary actions and yellow active navigation.
- Responsive phone layouts, visible focus rings, and reduced-motion CSS support.
- Gallery includes discovery, community opt-in, draft editing, approval and cancellation, simulated receipts, agent inspection, and mobile views.

| Discovery | Orchestration | Multi-app approval |
|---|---|---|
| ![Sports](docs/screenshots/29-sports-discovery.png) | ![Agent results](docs/screenshots/11-orchestra-results.png) | ![Approval](docs/screenshots/17-batch-approval.png) |

[Explore the full screenshot gallery](docs/GALLERY.md).

## Highlights

| Capability | Implementation |
|---|---|
| Multi-agent orchestration | Recall → Sentinel → Planner → parallel specialist tasks → Critic → Composer → Remember |
| Native framework | Optional LangGraph supervisor and independently compiled specialist subgraphs; legacy native tool loop also retained |
| Durable execution | SQLite WAL run records, persisted stage events, explicit recovery of interrupted read-only requests |
| Exact approvals | Single-action review and multi-action selective approval; immutable payload digests and one-time execution claims |
| App ecosystem | 12 discovery providers (13 read operations), 14 approval-gated write adapters, and 26 provider handoffs |
| Memory | Working, conversation, past tasks, source references, skills and preferences, scoped to local session |
| Model selection | Offline templates or configured OpenAI, Groq, OpenRouter text drafting fallback |
| Transparency | Run inspector, coverage checks, provider status, per-branch timing, stored event stream, hash-chained stage/batch audit |
| Interface | Sunshine daytime clubhouse theme, 14 workspace views, responsive layout and 62 captured screenshots |

## Quick start

Use Python 3.11+ on a trusted computer. Python 3.12 is recommended for optional AI dependencies.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\Activate.ps1
pip install -e '.[test]'
python -m lifecanvas.main
```

Open **http://127.0.0.1:8765**. The app binds to loopback. No API keys are needed. Click **Orchestrator** and run the weekend orchestra scenario. Review the parallel branches in the Developer view, then open Action center and build a batch. In demo mode the receipts explicitly say `simulated`.

For uv: `uv sync --extra test`, then `uv run lifecanvas`. For the optional LangGraph supervisor and provider setup:

```bash
pip install -e '.[agent,test]'
cp .env.example .env
# Set LIFECANVAS_MODE=live only if you intend to use real provider APIs.
python -m lifecanvas.main
```

Select **Native LangGraph** in Orchestrator to run the optional graph, or keep **Offline** for a deterministic planner. Offline strategy is distinct from provider mode: live provider mode still makes read calls even with the offline planner. If you configure `LIFECANVAS_API_TOKEN`, use the header token dialog (question mark button); the token stays in tab session storage. This is local protection, not multi-user authentication. Never expose this server publicly.

## What it does

### Weekend orchestra — multiple goals, one request

> Find music concerts, cafes and friends with similar interests. Write a social caption.

The supervisor plans experiences, dining, community and creative tasks, fans them out with a bounded worker pool, records provider errors, then merges results. The creative branch produces an editable draft, not a published post. The action center accepts only user-entered action payloads; retrieved pages cannot construct an approved write. Read results are not promises of availability.

| Plan | Results |
|---|---|
| ![Orchestrator](docs/screenshots/10-orchestra.png) | ![Parallel specialists](docs/screenshots/11-orchestra-results.png) |

### Concerts, films, cricket and sports

Search Ticketmaster, Spotify, TMDB and YouTube, save evidence to My plans, open BookMyShow, District, Eventbrite or other providers to check inventory, time, seat selection and ticket prices. The application does not invent an event reservation or bypass checkout. Country support varies by provider. Search a city and change the country selector to match your destination.

| Experiences | Concierge |
|---|---|
| ![Experiences](docs/screenshots/02-experiences.png) | ![Concierge](docs/screenshots/08-concierge.png) |

### Dining and food discovery

Find restaurants and cafes with Google Places, use Tavily for research in the legacy dining flow, and inspect venue source links. Open Zomato, Swiggy, OpenTable or Maps for actual reservation or delivery. The assistant does not check live restaurant tables unless an authorized booking integration is added.

![Dining](docs/screenshots/03-dining.png)

### Circles — connect through interests

Create an opt-in adult profile with a display name, city, bio and interests. The matcher uses intersection-over-union (Jaccard) similarity, excludes the requesting profile, and never shares exact location or external contact data. A real local invitation requires both profiles to be discoverable in the same city. Accept or decline from the recipient session. Fictional demo people cannot receive real messages. This is not an integration with private social-network friend lists.

![Circles](docs/screenshots/04-circles.png)

### Culture, wellness and travel

Use Open Library to discover books, TMDB for weekly trending films, Art Institute of Chicago for artwork metadata, and a scoped Strava token to inspect your own recent activity summaries. Strava data is not sent to a model and is excluded from the knowledge memory layer. Travel uses Amadeus test-environment flight offers from explicit IATA codes and dates, weather discovery, and provider app handoffs. Test fares are not real inventory or a bookable quote.

| Culture | Travel | Fitness |
|---|---|---|
| ![Culture](docs/screenshots/12-culture.png) | ![Travel](docs/screenshots/14-travel.png) | ![Fitness](docs/screenshots/25-fitness.png) |

### Creator studio and personal plans

Research and edit posts for X, Bluesky, LinkedIn, Mastodon, Facebook Pages, Instagram, WordPress and Telegram. Instagram requires a public HTTPS image URL and a supported account; WordPress defaults to draft. Calendar events and private playlists have separate review forms. Existing saved plans remain browser-local. No caption, invitation or calendar entry goes outside the app without a user confirmation.

| Creator review | Blog receipt | Planner |
|---|---|---|
| ![Creator](docs/screenshots/05-studio-approval.png) | ![Blog](docs/screenshots/24-blog-receipt.png) | ![Planner](docs/screenshots/06-planner.png) |

### Multi-app action center

Combine an X draft, Gmail invitation, Google Tasks reminder, Slack message, Notion note, calendar event, playlist or WordPress draft. The form exposes the exact payload in editable JSON. Add up to ten actions. Review the immutable sheet, untick individual actions, and confirm. The server stores the selected decision before dispatch, executes each selected action at most once from its local ledger, and records individual results. There is no cross-service transaction or compensation; independent steps may succeed or fail separately. Account-level destinations configured in environment variables must be verified by the operator before enabling live writes.

| Build | Review | Receipts |
|---|---|---|
| ![Build](docs/screenshots/16-action-builder.png) | ![Review](docs/screenshots/17-batch-approval.png) | ![Receipts](docs/screenshots/18-batch-receipts.png) |

## Agent architecture

```mermaid
flowchart TD
 U[Goal] --> R[Recall]
 R --> S[Sentinel]
 S -->|blocked| B[Stop]
 S -->|allowed| P[Planner]
 P --> E[Experience subgraph] & D[Dining subgraph] & C[Culture subgraph] & F[Fitness subgraph] & T[Travel subgraph] & M[Community subgraph] & Q[Research subgraph] & W[Creative subgraph]
 E & D & C & F & T & M & Q & W --> K[Critic]
 K --> Y[Composer] --> N[Remember]
 K -. bounded missing-branch revision .-> P
 Y -. user creates explicit payload .-> A[Action center]
 A --> H{Review selection}
 H -->|approved| L[Atomic local claim] --> X[Provider] --> J[Receipt or reconcile]
 H -->|declined| Z[Cancelled]
 R & P & K & N --> DB[(SQLite run store and stage events)]
```

The default runtime is independent of model frameworks, and is used in the tested local flow. `supervisor.py` contains an optional native LangGraph implementation using `Send`, a reducer on results, and compiled specialist subgraphs. The original `graph.py` is a separate native single-route bounded tool-loop implementation used by the legacy chat. The optional framework paths have not been executed in the supplied environment because LangGraph is not installed. The critic checks structural branch coverage, warning counts and provenance labels; it is not a semantic judge or a claim of production quality. Model routing is for creative drafting only; the planner is deterministic and no LLM can invoke a write tool.

### Runtime stages and contracts

| Stage | Inputs | Output / invariant |
|---|---|---|
| Recall | session ID, goal | memory counts and previous goal; bounded follow-up expansion |
| Sentinel | normalized/redacted goal | blocks recognized instruction and credential extraction patterns |
| Planner | effective goal | unique task IDs, up to eight allowlisted branches |
| Specialist | goal, city, country, session | typed agent result, read-only tool list, cards, warnings, latency |
| Critic | planned and actual branches | structural coverage, warnings, demo labels; missing branch can be retried once offline |
| Composer | branch outcomes | plan summary and optional draft; never claims actions occurred |
| Remember | result and source references | session-scoped memory; no private activity records in knowledge layer |
| Action center | explicit payload | one-time approval, exact digest, nonce, selected action IDs |

### Specialist graph responsibilities

| Specialist | Allowed capability |
|---|---|
| Experiences | events, movies, music, provider handoffs |
| Dining | Google Places |
| Culture | books, trending movies, museum collection search |
| Fitness | own authorized Strava summaries |
| Travel | explicit IATA/date test flight search, weather, handoffs |
| Research | Wikipedia and Tavily |
| Community | consent-filtered local matching |
| Creative | editable draft, optional text-only model |

`lifecanvas/subgraphs/discovery.py` is the enforced allowlist. A tool call cannot choose a new arbitrary HTTP destination; connector endpoints are fixed or server-operator configured. External writes are unavailable to specialist agents. `Transport` forbids non-HTTPS provider endpoints and redirects; network failures are surfaced instead of fabricated as success.

## Reliability and memory

The SQLite database contains legacy messages/actions, run rows, stage events, memory records, action batches and the audit chain. Run stages commit atomically with their audit record. A stopped read-only process may be marked interrupted with `--recover-stopped-runs` **only after confirming the previous process is stopped**. In Developer view, resume an interrupted/failed read; it reruns the read-only goal from the beginning rather than replaying individual node checkpoints. Existing approvals persist across restart until their ten-minute expiry. An executing write is not automatically retried: inspect the provider and reconcile before a new request. This design prefers at-most-once local dispatch over claiming exactly-once external semantics.

| Memory layer | Implementation |
|---|---|
| Working | recent persisted run records |
| Conversation | goal and composed answer |
| Past tasks | completed goal and selected agents |
| Knowledge | provider references, explicitly not independently verified |
| Skills | reusable branch combinations |
| Preferences | last city selected |

Only local session-scoped memory is supported. Knowledge reference storage excludes private activity and community data. A restart retains the database, and a new browser session does not gain access to another session's rows. The six memory buckets are simple structured storage, not a vector memory engine. Delete the local database to clear all persisted data when the server is stopped; clear browser storage for saved plans and session ID.

![Memory](docs/screenshots/19-memory.png)

## Connect your apps

The registry shows `demo`, `configuration required`, `credentials present · unverified`, `public endpoint`, or `external app`. Credentials present does not mean authenticated; actual API calls require scopes and provider eligibility. See the detailed [integration guide](docs/INTEGRATIONS.md).

| Type | Providers |
|---|---|
| Discovery | Ticketmaster, Google Places, TMDB, Spotify, YouTube, Tavily, Open-Meteo, Open Library, Strava, Art Institute of Chicago, Wikipedia, Amadeus test |
| Approved writes | X, Bluesky, LinkedIn, Mastodon, Facebook Page, Instagram, WordPress, Telegram, Google Calendar, Spotify playlist, Gmail, Google Tasks, Slack, Notion |
| Handoffs | BookMyShow, District, Uber, Swiggy, Zomato, Maps, MakeMyTrip, Airbnb, WhatsApp, Instagram, Meetup, AllTrails, Strava, Goodreads, Letterboxd, Tripadvisor, Google Flights, Klook, GetYourGuide, OpenTable, Eventbrite, Discord, Pinterest, Reddit, Notion, Google Tasks |
| Model drafting | OpenAI, Groq, OpenRouter; deterministic fallback |

![Connector registry](docs/screenshots/22-connector-registry.png)

## Safety and security

- Local-only Host and Origin checks; optional API bearer token; CSP, clickjacking and MIME-sniff protections. The local session identifier is not authentication for an exposed shared server.
- Sentinel pattern screening and recursive redaction of known environment secrets and emails in new traces. Pattern matching cannot fully prevent prompt injection; no model is given a write connector.
- Exact-payload validation, one-time approvals, expiry, session ownership, compare-digest, atomic state claim, no automatic mutation retries.
- Local audit chain for studio stages and batches. A hash detects edits to records but cannot prove integrity against an attacker who controls the entire database; use an external signed audit sink for a deployed service.
- Opt-in city-level matching, adult affirmation and minimal public profile fields; no location surveillance, private social scraping or contact extraction.
- No payment, purchase or ticketing execution; no provider-managed booking is represented as a confirmed reservation. No cross-app transaction or spend policy is implemented because direct spending is excluded.

![Blocked instruction attempt](docs/screenshots/21-safety-block.png)

## Developer view

Open Developer view for a visual supervisor topology, run history, structural critic output, and persisted stage trace. Branch latency measures local duration, not a distributed tracing system. The `/events` endpoint emits stored events as SSE after they are recorded; it is not a real-time background streaming engine. The UI's model strategy selector changes draft routing; it does not change the planner's rules. No fabricated token counts, quality grades or production success rates are displayed.

| Graph and history | Inspector |
|---|---|
| ![Developer](docs/screenshots/20-developer.png) | ![Inspector](docs/screenshots/26-run-inspector.png) |

## API reference

All session-specific routes require `X-Session-ID` (UUID-like local identifier). When configured, all `/api/` endpoints also require bearer authentication.

| Method | Path | Contract |
|---|---|---|
| POST | `/api/studio/runs` | `query`, `city`, `country`, `engine`; executes read-only run synchronously |
| GET | `/api/studio/runs` | session's recent runs |
| GET | `/api/studio/runs/{id}` | complete persisted run plus events |
| GET | `/api/studio/runs/{id}/events` | stored stage events in SSE format |
| POST | `/api/studio/runs/{id}/resume` | explicit retry of eligible interrupted/failed read-only run |
| GET | `/api/studio/recovery` | queued/interrupted/failed run inventory |
| GET | `/api/studio/memory` | six memory buckets |
| GET | `/api/studio/audit` | hash verification and recent stage/batch records |
| GET | `/api/studio/graph` | Mermaid graph description |
| GET | `/api/studio/connectors` | capability and configuration registry (no credentials) |
| POST | `/api/studio/batches` | `actions: [{target,payload}]` |
| GET | `/api/studio/batches` | persisted review sheets and receipts |
| POST | `/api/studio/batches/{id}/decision` | `approved: [action_ids]`; unselected actions cancelled |
| POST | `/api/ask` | legacy concierge and native single-route engine |
| POST | `/api/actions` | single action proposal |
| POST | `/api/actions/{id}/approve` | digest and nonce |
| POST | `/api/actions/{id}/cancel` | cancel pending action |
| GET | `/api/history` | legacy conversation turns |
| GET | `/api/status` | mode and supported targets |
| POST | `/api/community/profile`, `/match`, `/invite` | opt-in profile, matches, invitations (prefix `/api/community`) |
| GET/POST | `/api/community/inbox[/{id}]` | list or decide invitations |

Example:

```bash
curl -s http://127.0.0.1:8765/api/studio/runs \
 -H 'Content-Type: application/json' \
 -H 'X-Session-ID: 9c3ec35f-3273-49d2-960d-2d9903a09312' \
 -d '{"query":"Find music concerts and restaurants and write a caption","city":"Delhi","country":"IN","engine":"offline"}'
```

## Configuration

| Variable | Default / behavior |
|---|---|
| `LIFECANVAS_MODE` | `demo`; set `live` for credentialed provider calls |
| `LIFECANVAS_DB` | `lifecanvas.sqlite3` |
| `LIFECANVAS_API_TOKEN` | unset; optional API token |
| `OPENAI_CHAT_MODEL` | `gpt-4o-mini` for legacy native agent |
| `OPENAI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY` | optional text drafting credentials |
| `GROQ_CHAT_MODEL`, `OPENROUTER_CHAT_MODEL` | optional model overrides |

See `.env.example` for every provider key. Do not commit credentials, local database files or personal exports. Server credentials are used by the trusted local operator, not shared with browser scripts.

## Development and validation

```bash
python -m pytest -q
python -m compileall -q lifecanvas
node --check lifecanvas/static/app.js
pip install playwright
# Chromium must be installed; optional CHROMIUM_PATH override
python analysis/browser_demo.py
```

Results in the supplied environment: **61 passed, 1 skipped**, 26 original browser workflow checks plus extended workflow captures passed, with zero reported desktop page errors. All 62 screenshots were captured from application HTML/CSS/JS with requests bridged to the real FastAPI TestClient (network isolation prevented local HTTP navigation in this environment). They use demo mode and synthetic data. Mocked HTTP contracts check selected connectors; live account requests and native LangGraph were not tested. See [evaluation report](analysis/REPORT.md) and [browser results](analysis/browser_results.json).

## Project structure

```text
lifecanvas/
  main.py               FastAPI + local HTTP protections
  assistant.py          legacy concierge
  graph.py              optional legacy native graph
  runtime.py            durable supervisor, planner, composer, memory
  supervisor.py         optional native parallel LangGraph supervisor
  security.py           sentinel patterns, redaction, audit hash chain
  store.py              legacy conversation and atomic action claims
  agents/               router and research helpers
  subgraphs/            discovery, creative, batch action workflow
  providers/            text-only model router
  tools/                discovery, lifestyle, community, actions, catalog, HTTP
  static/               responsive glass interface and SVG assets
analysis/               test results, browser capture, report
docs/                   integration guide, architecture, walkthrough, screenshots
tests/                  legacy and upgraded regression tests
```

## Screenshot gallery

See [the complete gallery](docs/GALLERY.md) with all 62 screenshots, including the mobile workspace and action center. The UI is original, with bundled SVG art, no remote images or third-party frontend assets.
