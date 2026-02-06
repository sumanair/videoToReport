# Agentic Spec - ICA + ContextForge (MCP Tools)

This spec defines the agentic architecture, MCP tool surface, and orchestration flows for VideoReport-POC running on ICA with ContextForge.

## Goals

- Expose REST endpoints as MCP tools for ContextForge.
- Provide a “chatty” ICA experience with step-by-step progress.
- Keep tool usage modular so agents can be swapped or extended.
- Preserve current functionality (upload, transcription, summary, reports, personas).

## Non-Goals (v1)

- Fully autonomous long-running background agents without user confirmation.
- Multi-tenant RBAC or billing.
- Auto-provisioning of cloud resources.

## System Overview

```text
User -> ICA (Orchestrator Agent) -> MCP Tools (ContextForge) -> REST API -> Backend
```

The ICA orchestrator routes user intent to specialized sub-agents and tools, while keeping a conversational “status” thread.

## MCP Tools (REST -> Tool Mapping)

### Media Ingestion
- `scribe_list_videos` -> GET `/api/videos`
- `scribe_get_video` -> GET `/api/videos/{id}`
- `scribe_upload_video` -> POST `/api/videos/upload`
- `scribe_process_youtube` -> POST `/api/videos/youtube`
- `scribe_process_block_storage` -> POST `/api/videos/block-storage`
- `scribe_health_check` -> GET `/health`
- `scribe_config_check` -> GET `/config-check`

### Transcripts
- `scribe_get_transcript` -> GET `/api/videos/{id}/transcript`
- `scribe_get_transcript_from_storage` -> GET `/api/videos/{id}/transcript/storage`
- `scribe_metadata_check` -> GET `/api/videos/{id}/metadata-check`

### Summaries
- `scribe_generate_summary` -> POST `/api/summarize`
  - `detail`: "low" | "medium" | "high"
- `scribe_chat` -> POST `/api/chat`
- `scribe_generate_summary_stream` -> POST `/api/summarize/stream`
- `scribe_generate_summary_stream_raw` -> POST `/api/summarize/stream`
- `scribe_chat_stream` -> POST `/api/chat/stream`
- `scribe_chat_stream_raw` -> POST `/api/chat/stream`

### Moments + Screenshots
- `scribe_generate_moments` -> POST `/api/videos/{id}/moments`
- `scribe_generate_moment_screenshots` -> POST `/api/videos/{id}/moments/screenshots`

### Transitions + Screenshots
- `scribe_generate_transitions` -> POST `/api/videos/{id}/transitions`
- `scribe_generate_transition_screenshots` -> POST `/api/videos/{id}/transitions/screenshots`

### Reports
- `scribe_build_report` -> GET `/api/videos/{id}/report?source=transitions|moments`
- `scribe_save_report` -> POST `/api/videos/{id}/report/save`
- `scribe_get_saved_report` -> GET `/api/videos/{id}/report/saved`
- `scribe_download_report_html` -> GET `/api/videos/{id}/report/saved/html`

### Personas
- `scribe_list_personas` -> GET `/api/personas`
- `scribe_create_persona` -> POST `/api/personas`
- `scribe_get_persona` -> GET `/api/personas/{id}`
- `scribe_update_persona` -> PUT `/api/personas/{id}`
- `scribe_delete_persona` -> DELETE `/api/personas/{id}`

### Maintenance
- `scribe_delete_video` -> DELETE `/api/videos/{id}`
- `scribe_clear_all_videos` -> DELETE `/api/videos/clear/all`
- `scribe_seed_personas` -> POST `/api/personas/seed`
- `scribe_seed_persona_status` -> GET `/api/personas/seed/status`

## Agent Roles

1) Orchestrator Agent
- Routes user intent to sub-agents
- Manages confirmations and “chatty” status updates
- Coordinates tool calls and retries

2) Ingestion Agent
- Handles file, YouTube, and block-storage ingestion
- Returns video_id + status and cues next steps

3) Transcription Agent
- Ensures transcript exists, timestamps are present if needed
- Advises if provider change is required (IBM vs Azure)

4) Summary Agent
- Generates summaries at requested detail
- Applies persona prompt if specified

5) Moments/Transitions Agent
- Chooses between moments vs transitions based on user intent
- Selects density (low/medium/high)
- Generates screenshots

6) Report Agent
- Builds and saves report (markdown + HTML)
- Verifies that report is stored and downloadable

7) Persona Agent
- CRUD operations for personas
- Recommends persona + report settings from `persona_starters.md`

## Orchestration Flows

### Flow A: “Summarize this video”
1. Ingestion Agent (if video not present)
2. Transcription Agent (ensure completed)
3. Summary Agent (detail: short/standard/detailed)

### Flow B: “Generate a report with images”
1. Ingestion Agent (if needed)
2. Transcription Agent
3. Transitions Agent (density: low/medium/high)
4. Report Agent (build + save)

### Flow C: “Give me the full transcript + screenshots”
1. Transcription Agent
2. Transitions Agent (density requested)
3. Report Agent (prepend transcript)

### Flow D: “Use Executive persona and produce a brief report”
1. Persona Agent (select or create)
2. Summary Agent (detail: low)
3. Transitions Agent (density: low)
4. Report Agent (build + save)

## Chatty Status Guidelines

Each sub-agent should emit:
- Start: “Starting <step>...”
- Update: “<step> complete”
- Next: “Moving to <next step>...”

Example:
```
Uploading video… ✅
Transcribing audio… ✅
Analyzing transitions (medium)… ✅
Capturing screenshots… ✅
Building report… ✅
Saved report (HTML) ✅
```

## Default Behaviors

- If no persona specified, use “None”.
- If user asks for “report”, default to:
  - transitions
  - image density: medium
  - report text: standard summary
- If user asks for “full transcript”, text detail = full.
- If transcript missing, prompt user to select provider or confirm wait.

## Error Handling

- If provider errors occur, surface explicit reason and recommended fix:
  - Azure errors: invalid model parameters, quota, deployment mismatch
  - IBM errors: bucket missing, credentials invalid, network access
- Retry non-destructive requests once.
- If retries fail, stop and ask for next action.

## Security + Safety

- Do not surface secrets in chat.
- Avoid auto-seeding personas without user confirmation.
- Use least-privilege tokens for storage and speech services.

## MCP Tool Schema (Example)

```json
{
  "name": "scribe_generate_summary",
  "description": "Summarize transcripts for one or more videos",
  "input_schema": {
    "type": "object",
    "properties": {
      "video_ids": { "type": "array", "items": { "type": "integer" } },
      "detail": { "type": "string", "enum": ["low", "medium", "high"] },
      "persona_id": { "type": "integer" }
    },
    "required": ["video_ids"]
  }
}
```

## Implementation Notes

- ContextForge should map tool errors to actionable chat responses.
- Persist report HTML in backend for downloads and dashboard listing.
- Keep tools composable so future “Agentic Planner” can reorder steps.

## MCP Wrapper

Python MCP wrapper is located at:
- `mcp_server/server.py`

## Next Steps

- Add “tool manifest” file for ContextForge.
- Add agent routing policy (intent -> agent + tool plan).
- Add structured “status events” endpoint (optional).
