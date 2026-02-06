# MCP Tools Index

Quick reference for the VideoReport MCP server tool surface.

## Service

- `scribe_health_check` → GET `/health`
- `scribe_config_check` → GET `/config-check`

## Media ingestion

- `scribe_list_videos` → GET `/api/videos`
- `scribe_get_video` → GET `/api/videos/{id}`
- `scribe_upload_video` → POST `/api/videos/upload`
- `scribe_process_youtube` → POST `/api/videos/youtube`
- `scribe_process_block_storage` → POST `/api/videos/block-storage`

## Transcripts

- `scribe_get_transcript` → GET `/api/videos/{id}/transcript`
- `scribe_get_transcript_from_storage` → GET `/api/videos/{id}/transcript/storage`
- `scribe_metadata_check` → GET `/api/videos/{id}/metadata-check`

## Summaries + chat

- `scribe_generate_summary` → POST `/api/summarize`
- `scribe_generate_summary_stream` → POST `/api/summarize/stream` (aggregated)
- `scribe_generate_summary_stream_raw` → POST `/api/summarize/stream` (raw SSE events)
- `scribe_chat` → POST `/api/chat`
- `scribe_chat_stream` → POST `/api/chat/stream` (aggregated)
- `scribe_chat_stream_raw` → POST `/api/chat/stream` (raw SSE events)

## Moments + transitions

- `scribe_generate_moments` → POST `/api/videos/{id}/moments`
- `scribe_generate_moment_screenshots` → POST `/api/videos/{id}/moments/screenshots`
- `scribe_generate_transitions` → POST `/api/videos/{id}/transitions`
- `scribe_generate_transition_screenshots` → POST `/api/videos/{id}/transitions/screenshots`

## Reports

- `scribe_build_report` → GET `/api/videos/{id}/report?source=...`
- `scribe_save_report` → POST `/api/videos/{id}/report/save`
- `scribe_get_saved_report` → GET `/api/videos/{id}/report/saved`
- `scribe_download_report_html` → GET `/api/videos/{id}/report/saved/html`

## Personas

- `scribe_list_personas` → GET `/api/personas`
- `scribe_get_persona` → GET `/api/personas/{id}`
- `scribe_create_persona` → POST `/api/personas`
- `scribe_update_persona` → PUT `/api/personas/{id}`
- `scribe_delete_persona` → DELETE `/api/personas/{id}`
- `scribe_seed_personas` → POST `/api/personas/seed`
- `scribe_seed_persona_status` → GET `/api/personas/seed/status`

## Maintenance

- `scribe_delete_video` → DELETE `/api/videos/{id}`
- `scribe_clear_all_videos` → DELETE `/api/videos/clear/all`
