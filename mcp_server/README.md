# MCP Server Wrapper (Python)

This MCP server wraps the existing REST API and exposes tools with rich descriptions + parameter schemas.

## Install

```bash
cd mcp_server
pip install -r requirements.txt
```

## Run

```bash
export S2T_BACKEND_URL="http://localhost:8005"
export S2T_AUTH_TYPE="bearer"   # or "header"
export S2T_BEARER_TOKEN="your_token"
export S2T_API_KEY="your_backend_key"
export S2T_API_KEY_HEADER="S2T-API-Key"
export MCP_TRANSPORT="streamable-http"
export MCP_HOST="0.0.0.0"
export MCP_PORT="8006"
export MCP_PATH="/mcp"
export MCP_JSON_RESPONSE="true"
export MCP_STATELESS_HTTP="true"
export MCP_FORCE_JSON_ACCEPT="true"

python server.py
```

## Create a Token (Bearer)

```bash
python - <<'PY'
import secrets
print(secrets.token_urlsafe(32))
PY
```

Set the same token in:
- backend `.env` (`S2T_BEARER_TOKEN`)
- MCP server env (`S2T_BEARER_TOKEN`)

## Local Test (before deploy)

```bash
export S2T_BACKEND_URL="http://localhost:8005"
export S2T_AUTH_TYPE="bearer"
export S2T_BEARER_TOKEN="your_token"
export MCP_TRANSPORT="streamable-http"
export MCP_HOST="0.0.0.0"
export MCP_PORT="8006"
export MCP_PATH="/mcp"
export MCP_JSON_RESPONSE="true"
export MCP_STATELESS_HTTP="true"
export MCP_FORCE_JSON_ACCEPT="true"
python server.py
```

Then call a tool from your MCP client (or ICA) and verify it hits the backend.

## Curl Test (MCP Server)

If you run the MCP server locally (default host/port), you can hit the MCP HTTP endpoint directly.
Note: MCP uses JSON-RPC over Streamable HTTP by default, so there is no `/tools` REST endpoint.
If you see `Missing session ID`, set `MCP_STATELESS_HTTP=true` and restart the MCP server.
If your client cannot send an `Accept` header, set `MCP_FORCE_JSON_ACCEPT=true` to default it to `application/json`.
If your client sends a GET probe to `/mcp`, the server will return a JSON health response.
ICA validation note: avoid tool names that start with a digit (e.g., `1_*`). Use `scribe_*` or similar.

Set variables:
```bash
export MCP_URL="http://localhost:8006"
export MCP_TOKEN="your_bearer_token"
export MCP_PATH="/mcp"
```

List tools:
```bash
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' \
  "$MCP_URL$MCP_PATH"
```

### Service tools

```bash
# health_check
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"scribe_health_check","arguments":{}}}' \
  "$MCP_URL$MCP_PATH"

# config_check
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"scribe_config_check","arguments":{}}}' \
  "$MCP_URL$MCP_PATH"
```

### Video tools

```bash
# list_videos
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"scribe_list_videos","arguments":{}}}' \
  "$MCP_URL$MCP_PATH"

# get_video
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"scribe_get_video","arguments":{"video_id":1}}}' \
  "$MCP_URL$MCP_PATH"

# upload_video
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":6,"method":"tools/call","params":{"name":"scribe_upload_video","arguments":{"file_path":"/path/to/video.mp4","transcription_provider":"azure"}}}' \
  "$MCP_URL$MCP_PATH"

# process_youtube
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"scribe_process_youtube","arguments":{"url":"https://youtu.be/VIDEO_ID","transcription_provider":"azure"}}}' \
  "$MCP_URL$MCP_PATH"

# process_block_storage
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":8,"method":"tools/call","params":{"name":"scribe_process_block_storage","arguments":{"url":"https://.../video.mp4","title":"Demo","transcription_provider":"azure"}}}' \
  "$MCP_URL$MCP_PATH"
```

### Transcript tools

```bash
# get_transcript
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":9,"method":"tools/call","params":{"name":"scribe_get_transcript","arguments":{"video_id":1}}}' \
  "$MCP_URL$MCP_PATH"

# get_transcript_from_storage
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":10,"method":"tools/call","params":{"name":"scribe_get_transcript_from_storage","arguments":{"video_id":1}}}' \
  "$MCP_URL$MCP_PATH"

# metadata_check
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":11,"method":"tools/call","params":{"name":"scribe_metadata_check","arguments":{"video_id":1}}}' \
  "$MCP_URL$MCP_PATH"
```

### Summary tools

```bash
# generate_summary
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":12,"method":"tools/call","params":{"name":"scribe_generate_summary","arguments":{"video_ids":[1],"detail":"medium"}}}' \
  "$MCP_URL$MCP_PATH"

# generate_summary_stream
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":13,"method":"tools/call","params":{"name":"scribe_generate_summary_stream","arguments":{"video_ids":[1],"detail":"medium"}}}' \
  "$MCP_URL$MCP_PATH"

# generate_summary_stream_raw
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":14,"method":"tools/call","params":{"name":"scribe_generate_summary_stream_raw","arguments":{"video_ids":[1],"detail":"medium"}}}' \
  "$MCP_URL$MCP_PATH"

# chat
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":15,"method":"tools/call","params":{"name":"scribe_chat","arguments":{"video_ids":[1],"message":"What are the main topics discussed?","persona_id":1}}}' \
  "$MCP_URL$MCP_PATH"

# chat_stream
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":16,"method":"tools/call","params":{"name":"scribe_chat_stream","arguments":{"video_ids":[1],"message":"Summarize this in one paragraph.","persona_id":1}}}' \
  "$MCP_URL$MCP_PATH"

# chat_stream_raw
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":17,"method":"tools/call","params":{"name":"scribe_chat_stream_raw","arguments":{"video_ids":[1],"message":"Summarize this in one paragraph.","persona_id":1}}}' \
  "$MCP_URL$MCP_PATH"
```

### Moments + transitions

```bash
# generate_moments
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":18,"method":"tools/call","params":{"name":"scribe_generate_moments","arguments":{"video_id":1,"count":5}}}' \
  "$MCP_URL$MCP_PATH"

# generate_moment_screenshots
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":19,"method":"tools/call","params":{"name":"scribe_generate_moment_screenshots","arguments":{"video_id":1}}}' \
  "$MCP_URL$MCP_PATH"

# generate_transitions
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":20,"method":"tools/call","params":{"name":"scribe_generate_transitions","arguments":{"video_id":1,"density":"medium"}}}' \
  "$MCP_URL$MCP_PATH"

# generate_transition_screenshots
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":21,"method":"tools/call","params":{"name":"scribe_generate_transition_screenshots","arguments":{"video_id":1}}}' \
  "$MCP_URL$MCP_PATH"
```

### Report tools

```bash
# build_report
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":22,"method":"tools/call","params":{"name":"scribe_build_report","arguments":{"video_id":1,"source":"moments"}}}' \
  "$MCP_URL$MCP_PATH"

# save_report
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":23,"method":"tools/call","params":{"name":"scribe_save_report","arguments":{"video_id":1,"report_markdown":"# Report","report_html":"<h1>Report</h1>","density":"medium","source":"moments"}}}' \
  "$MCP_URL$MCP_PATH"

# get_saved_report
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":24,"method":"tools/call","params":{"name":"scribe_get_saved_report","arguments":{"video_id":1}}}' \
  "$MCP_URL$MCP_PATH"

# download_report_html
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":25,"method":"tools/call","params":{"name":"scribe_download_report_html","arguments":{"video_id":1}}}' \
  "$MCP_URL$MCP_PATH"
```

### Persona tools

```bash
# list_personas
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":26,"method":"tools/call","params":{"name":"scribe_list_personas","arguments":{}}}' \
  "$MCP_URL$MCP_PATH"

# create_persona
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":27,"method":"tools/call","params":{"name":"scribe_create_persona","arguments":{"name":"Executive Briefing","prompt_text":"Summarize for executives."}}}' \
  "$MCP_URL$MCP_PATH"

# get_persona
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":28,"method":"tools/call","params":{"name":"scribe_get_persona","arguments":{"persona_id":1}}}' \
  "$MCP_URL$MCP_PATH"

# update_persona
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":29,"method":"tools/call","params":{"name":"scribe_update_persona","arguments":{"persona_id":1,"prompt_text":"Updated prompt."}}}' \
  "$MCP_URL$MCP_PATH"

# delete_persona
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":30,"method":"tools/call","params":{"name":"scribe_delete_persona","arguments":{"persona_id":1}}}' \
  "$MCP_URL$MCP_PATH"

# seed_personas
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":31,"method":"tools/call","params":{"name":"scribe_seed_personas","arguments":{}}}' \
  "$MCP_URL$MCP_PATH"

# seed_persona_status
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":32,"method":"tools/call","params":{"name":"scribe_seed_persona_status","arguments":{}}}' \
  "$MCP_URL$MCP_PATH"
```

### Maintenance tools

```bash
# delete_video
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":33,"method":"tools/call","params":{"name":"scribe_delete_video","arguments":{"video_id":1}}}' \
  "$MCP_URL$MCP_PATH"

# clear_all_videos
curl -s -H "Authorization: Bearer $MCP_TOKEN" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":34,"method":"tools/call","params":{"name":"scribe_clear_all_videos","arguments":{}}}' \
  "$MCP_URL$MCP_PATH"
```

## Notes

- The MCP server is the only component that needs the backend API key.
- LLMs/ICA call the MCP server, not the backend directly.

## Tools

- `scribe_get_transcript` → `/api/videos/{id}/transcript`
- `scribe_get_transcript_from_storage` → `/api/videos/{id}/transcript/storage`
