# Video Transcription Chat POC Manual

A production‑oriented proof‑of‑concept for video transcription, reporting, and AI‑powered chat.

Last updated: 2026-02-03

**What This Repo Contains**
- A FastAPI backend for video ingestion, transcription, reporting, and chat.
- A React frontend for video management, chat, and report viewing.
- An MCP server wrapper for agentic tool use (JSON‑RPC).
- Storage integration for Azure Blob, IBM COS (S3‑compatible), and S3‑compatible storage.
- Speech‑to‑Text integrations for Azure Speech and IBM Watson STT.
- LLM integrations for Azure OpenAI, OpenAI API, and Ollama (local).
- Cloudflare Tunnel integration for exposing local services via `cloudflared`.
- A demo UI for testing and demonstrations before deployment.

**Who This Manual Is For**
- Developers running the stack locally.
- Operators running services behind a tunnel.
- Anyone integrating via API or MCP.

---

## Capabilities

- Upload videos, ingest YouTube URLs, or process block‑storage URLs.
- Transcribe with Azure Speech or IBM Watson STT (per‑video selection).
- Capture word‑level timestamps and speaker labels when available.
- Chat over one or multiple videos with persona support.
- Generate summaries (low/medium/high detail).
- Extract key moments and transitions with timestamps.
- Generate screenshots for moments/transitions with adjustable image density (low/medium/high).
- Produce markdown + HTML reports and save to storage.
- Expose tools via MCP (optional) or call REST APIs directly.

**Table Of Contents**
- Quickstart
- URLs and Endpoints
- Authentication
- Providers
- Processing Pipeline
- Storage and Artifacts
- API Reference (Exhaustive)
- MCP Server Reference
- Project Docs Index

---

## Quickstart

**Backend**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8005
```

**Frontend**
```bash
cd Frontend
npm install
npm run dev
```

**Local URLs**
- Backend: `http://localhost:8005`
- Frontend: `http://localhost:8080`
- MCP Server: `http://localhost:8006/mcp`

---

## URLs and Endpoints

**Cloudflare Tunnel (if enabled)**
- Backend health: `https://backend.<your-domain>/health`
- MCP server (JSON‑RPC): `https://mcp.<your-domain>/mcp`

**Deployment Note (No Azure Containers)**
- This environment did not have access to Azure container hosting.
- We registered a domain, routed it through Cloudflare, and used `cloudflared` to expose the services running on a local machine.

**Local Dev**
- Backend API base: `http://localhost:8005`
- Frontend: `http://localhost:8080`
- MCP server (JSON‑RPC): `http://localhost:8006/mcp`

---

## Authentication

**Backend API**
- Optional Bearer auth is enforced by `S2T_AUTH_ENABLED=true`.
- Use `Authorization: Bearer <S2T_BEARER_TOKEN>` for all `/api/*` requests when enabled.

**MCP Server**
- Uses Bearer auth and expects POST JSON‑RPC.
- A GET on `/mcp` returns a simple health response.

---

## Providers

**Speech‑to‑Text**
- Azure Speech‑to‑Text.
- IBM Watson Speech‑to‑Text.
- watsonx Speech‑to‑Text is not integrated in this repo yet.

**LLM**
- Azure OpenAI.
- OpenAI API.
- Ollama (local).

**Storage**
- Azure Blob Storage.
- IBM COS (S3‑compatible).
- S3‑compatible storage.

---

## Processing Pipeline

**Ingest**
- Upload file, provide YouTube URL, or provide block‑storage URL.

**Audio Extraction**
- Current path is `video → WAV (16kHz mono PCM) → STT`.
- Optional single‑pass preprocessing: `highpass`, `lowpass`, `volume=1.0`, `aresample=16000`.
- ffmpeg threading is controlled by `AUDIO_FFMPEG_THREADS`.
- Long audio is chunked for transcription and metadata stitching.

**Transcription + Metadata**
- Word‑level timestamps and speaker labels are stored when available.
- Azure STT supports word timestamps and optional diarization via batch.
- IBM Watson STT supports timestamps and speaker labels; labels are remapped across chunks for continuity.
- Long audio is split into chunks for transcription, then merged with timestamp offsets for a single timeline.

**Moments and Transitions**
- A timecoded transcript is built from word timestamps (+ speaker labels when available).
- LLM extracts key moments or transition points using only available timestamps.
- Importance is LLM‑driven: the model is prompted to return the top moments with titles, summaries, and confidence scores, without inventing times.
- Screenshot selection uses the midpoint between `start_time` and `end_time`.

**Chat and Summaries**
- Multi‑video chat builds a combined transcript with per‑video separators.
- Summaries can be low/medium/high detail.

---

## Storage and Artifacts

**Local Development**
- Local files live under `UPLOAD_DIR` and are served at `/uploads`.
- Default structure: `uploads/videos`, `uploads/audio`, `uploads/screenshots`.

**Block Storage Workflow**
- Videos can remain in block storage; backend downloads for processing.
- Derived artifacts can be uploaded back to storage.

**Artifact Keys**
- `videos/` original videos.
- `audio/` extracted WAV audio.
- `transcriptions/` transcript text files.
- `screenshots/` key moment images.
- `reports/` saved report HTML.

---

## API Reference (Exhaustive)

**Base**
- `GET /` → API info and docs pointer.
- `GET /health` → health status.
- `GET /config-check` → basic configuration diagnostics.
- `GET /docs` → Swagger UI.
- `GET /redoc` → ReDoc UI.
- `GET /openapi.json` → OpenAPI spec.
- `GET /uploads/*` → static file access (dev only).

**Videos**
- `POST /api/videos/upload` → upload a local video file.
- `POST /api/videos/youtube` → process a YouTube URL.
- `POST /api/videos/block-storage` → process a block‑storage URL.
- `GET /api/videos` → list videos. Query params: `skip`, `limit`.
- `GET /api/videos/{id}` → get video details.
- `GET /api/videos/{id}/transcript` → get transcript from DB.
- `GET /api/videos/{id}/transcript/storage` → get transcript from storage.
- `GET /api/videos/{id}/metadata-check` → timestamps/speakers availability.
- `POST /api/videos/{id}/moments` → generate key moments.
- `POST /api/videos/{id}/moments/screenshots` → generate moment screenshots.
- `POST /api/videos/{id}/transitions` → generate transition points.
- `POST /api/videos/{id}/transitions/screenshots` → generate transition screenshots.
- `GET /api/videos/{id}/report` → generate report markdown + HTML. Query param: `source=moments|transitions`.
- `POST /api/videos/{id}/report/save` → save report markdown + HTML.
- `GET /api/videos/{id}/report/saved` → fetch saved report metadata + content.
- `GET /api/videos/{id}/report/saved/html` → fetch saved report HTML or redirect to storage.
- `DELETE /api/videos/{id}` → delete one video.
- `DELETE /api/videos/clear/all` → delete all videos.

**Chat**
- `POST /api/chat` → chat with one or more videos.
- `POST /api/chat/stream` → streaming chat (SSE).
- `POST /api/summarize` → summarize one or more videos.
- `POST /api/summarize/stream` → streaming summary (SSE).

**Personas**
- `GET /api/personas` → list personas.
- `POST /api/personas` → create persona.
- `GET /api/personas/{id}` → get persona.
- `PUT /api/personas/{id}` → update persona.
- `DELETE /api/personas/{id}` → delete persona.
- `POST /api/personas/seed` → seed default personas.
- `GET /api/personas/seed/status` → seed status.

---

## MCP Server Reference

**Endpoint**
- `POST /mcp` → JSON‑RPC tool calls.
- `GET /mcp` → health response.

**Transport**
- streamable‑http.

**Auth**
- Bearer token required if enabled.

## Security
- Never commit secrets. Put all API keys, connection strings, and tokens in `.env` (or a secret manager).
- Use placeholders in docs/scripts (e.g., `<your_api_key>`).
- Rotate any credentials that were ever committed.

**Tool Prefix**
- All tools use `scribe_*`.

**Optional**
- The MCP server is optional; the core product works with just the FastAPI backend + React frontend.
- ContextForge can call the REST API endpoints directly without MCP.

**Virtual Server Mapping Note**
- When mapping MCP endpoints in a virtual server, look for tools prefixed with `scribe_`.

**Tools**
- Full list: `mcp_server/TOOLS_INDEX.md`.
- Quick examples: `mcp_server/README.md`.

---

## Project Docs Index

- Full stack setup: `docs/FULL_STACK_SETUP.md`
- Backend setup: `backend/README.md`
- Frontend setup: `Frontend/SETUP.md`
- Provider guide: `backend/TRANSCRIPTION_PROVIDERS.md`
- IBM setup: `backend/IBM_SETUP.md`
- Enhancements: `backend/ENHANCEMENTS.md`
- Agentic app instructions: `docs/AGENTIC_APP_INSTRUCTIONS.md`
- MCP server: `mcp_server/README.md`
- MCP tools index: `mcp_server/TOOLS_INDEX.md`
- Provider overview: `docs/PROVIDER_OVERVIEW.md`
- Cloudflare tunnel: `docs/CLOUDFLARE_TUNNEL_SETUP.md`
