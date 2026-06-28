# CrewAI Policy RAG Chat UI

> Companion UI to [`policy_rag_chat_flow`](../../crews/chat_flow/), the CrewAI flow this app drives via AMP.

A thin Flask + Server-Sent-Events (SSE) chat UI for a CrewAI AMP flow that answers questions over synthetic e-commerce policy PDFs. The interface uses the CrewAI design system, Spanish copy, vanilla JS streaming, and tool-activity details.

## How it works

```
Browser --POST message--> Flask --POST /kickoff (+webhooks block)--> CrewAI AMP
Browser <--SSE---------- Flask <--realtime event batches---------- AMP (/api/webhook/<channel_id>)
```

- Each channel is an independent conversation. The latest AMP execution id is stored per channel as `last_state_id`.
- The next message sends that id as `restoreFromStateId`, so the deployed flow resumes conversation state.
- The kickoff body registers a per-channel realtime webhook at `{PUBLIC_BASE_URL}/api/webhook/<channel_id>`.
- Subscribed events: `flow_started`, `flow_finished`, `llm_stream_chunk`, `tool_usage_started`, `tool_usage_finished`.
- A watchdog polls `GET {DEPLOYMENT_URL}/status/{kickoff_id}` if realtime webhooks go quiet, then finalizes from the authoritative result.

## Requirements

- Python >= 3.13
- `uv`
- A deployed `PolicyRagChatFlow` on CrewAI AMP
- A public URL for local webhook testing, such as ngrok

## Setup

Deploy the flow first:

```bash
cd crews/chat_flow
crewai deploy create
crewai deploy push
```

Configure the UI with:

| Key | Purpose |
| --- | --- |
| `DEPLOYMENT_URL` | CrewAI AMP deployment base URL |
| `DEPLOYMENT_KEY` | AMP bearer token used to call `/kickoff` |
| `WEBHOOK_TOKEN` | Shared secret AMP sends back to this UI |
| `PUBLIC_BASE_URL` | Public URL AMP can reach for local webhook delivery |
| `NGROK_DOMAIN` | Optional reserved ngrok domain used by local startup scripts |
| `PORT` | Local Flask port, default `5005` |

Run Flask only:

```bash
uv sync --project frontend
uv run --project frontend python ui_policy_chat/app.py
```

Without a public tunnel, AMP cannot deliver webhook events, so streaming responses will not appear.

## Deploy to Heroku

The UI is self-contained in `frontend/`. Deploy only that subtree:

```bash
heroku buildpacks:set heroku/python -a <your-ui-app>
heroku config:set -a <your-ui-app> \
  DEPLOYMENT_URL=... DEPLOYMENT_KEY=... WEBHOOK_TOKEN=...
git subtree push --prefix frontend heroku main
```

Keep `web` at one dyno. SSE subscribers, watchdog state, and in-flight responses live in-process, and the `Procfile` pins a single threaded worker.

## Project layout

```
app.py                 Flask server: page, channel API, kickoff, SSE, webhooks
db/__init__.py         SQLite layer
templates/index.html   Spanish CrewAI chat shell
static/css/style.css   CrewAI-branded app styles
static/js/app.js       SSE handling, streaming renderer, tool activity
static/img/            CrewAI logo assets and UI icons
```
