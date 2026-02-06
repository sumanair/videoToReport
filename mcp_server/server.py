import os
import json
from pathlib import Path
from typing import Optional, List, Dict, Any, Callable, Awaitable

import httpx
from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv

_env_path = Path(__file__).with_name(".env")
load_dotenv(_env_path)

BACKEND_URL = os.getenv("S2T_BACKEND_URL", "http://localhost:8005").rstrip("/")
API_KEY = os.getenv("S2T_API_KEY", "")
API_KEY_HEADER = os.getenv("S2T_API_KEY_HEADER", "S2T-API-Key")
BEARER_TOKEN = os.getenv("S2T_BEARER_TOKEN", "")
AUTH_TYPE = os.getenv("S2T_AUTH_TYPE", "").lower()  # "header" | "bearer" | ""
MCP_TRANSPORT = os.getenv("MCP_TRANSPORT", "streamable-http")
MCP_HOST = os.getenv("MCP_HOST", "0.0.0.0")
MCP_PORT = int(os.getenv("MCP_PORT", "8006"))
MCP_PATH = os.getenv("MCP_PATH", "/mcp")
MCP_JSON_RESPONSE = os.getenv("MCP_JSON_RESPONSE", "true").lower() == "true"
MCP_STATELESS_HTTP = os.getenv("MCP_STATELESS_HTTP", "true").lower() == "true"
MCP_FORCE_JSON_ACCEPT = os.getenv("MCP_FORCE_JSON_ACCEPT", "true").lower() == "true"


def _headers() -> Dict[str, str]:
    if AUTH_TYPE == "bearer" and BEARER_TOKEN:
        return {"Authorization": f"Bearer {BEARER_TOKEN}"}
    if AUTH_TYPE == "header" and API_KEY:
        return {API_KEY_HEADER: API_KEY}
    if BEARER_TOKEN:
        return {"Authorization": f"Bearer {BEARER_TOKEN}"}
    if API_KEY:
        return {API_KEY_HEADER: API_KEY}
    return {}


async def _get(path: str) -> Any:
    async with httpx.AsyncClient(timeout=300) as client:
        resp = await client.get(f"{BACKEND_URL}{path}", headers=_headers())
        resp.raise_for_status()
        return resp.json()


async def _post(path: str, json: Optional[dict] = None, files: Optional[dict] = None) -> Any:
    async with httpx.AsyncClient(timeout=300) as client:
        resp = await client.post(f"{BACKEND_URL}{path}", headers=_headers(), json=json, files=files)
        resp.raise_for_status()
        return resp.json()


async def _put(path: str, json: Optional[dict] = None) -> Any:
    async with httpx.AsyncClient(timeout=300) as client:
        resp = await client.put(f"{BACKEND_URL}{path}", headers=_headers(), json=json)
        resp.raise_for_status()
        return resp.json()


async def _delete(path: str) -> Any:
    async with httpx.AsyncClient(timeout=300) as client:
        resp = await client.delete(f"{BACKEND_URL}{path}", headers=_headers())
        resp.raise_for_status()
        return resp.json()

async def _post_sse(path: str, json_body: Optional[dict] = None) -> Any:
    """Post to an SSE endpoint and aggregate streamed content."""
    content_parts: List[str] = []
    error_text: Optional[str] = None
    async with httpx.AsyncClient(timeout=300) as client:
        async with client.stream("POST", f"{BACKEND_URL}{path}", headers=_headers(), json=json_body) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line.startswith("data:"):
                    continue
                payload = line[len("data:"):].strip()
                if not payload:
                    continue
                try:
                    data = json.loads(payload)
                except Exception:
                    continue
                if data.get("error"):
                    error_text = data.get("error")
                if data.get("content"):
                    content_parts.append(data["content"])
                if data.get("done"):
                    break
    if error_text:
        return {"error": error_text, "content": "".join(content_parts)}
    return {"content": "".join(content_parts)}


async def _post_sse_events(path: str, json_body: Optional[dict] = None) -> Any:
    """Post to an SSE endpoint and return raw event payloads."""
    events: List[Dict[str, Any]] = []
    async with httpx.AsyncClient(timeout=300) as client:
        async with client.stream("POST", f"{BACKEND_URL}{path}", headers=_headers(), json=json_body) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line.startswith("data:"):
                    continue
                payload = line[len("data:"):].strip()
                if not payload:
                    continue
                try:
                    data = json.loads(payload)
                except Exception:
                    data = {"raw": payload}
                events.append(data)
                if data.get("done"):
                    break
    return {"events": events}


mcp = FastMCP(
    "VideoReport-s2t",
    host=MCP_HOST,
    port=MCP_PORT,
    streamable_http_path=MCP_PATH,
    json_response=MCP_JSON_RESPONSE,
    stateless_http=MCP_STATELESS_HTTP,
)


def _with_default_accept(app: Callable[[dict, Callable, Callable], Awaitable[None]]):
    async def _wrapped(scope, receive, send):
        if scope.get("type") == "http":
            headers = list(scope.get("headers") or [])
            accept_index = next((i for i, (k, _) in enumerate(headers) if k.lower() == b"accept"), None)
            accept_value = None
            if accept_index is not None:
                accept_value = headers[accept_index][1].decode("utf-8", errors="ignore").lower()
            needs_override = (
                accept_value is None
                or accept_value.strip() == "*/*"
                or ("application/json" not in accept_value and "text/event-stream" not in accept_value)
            )
            if needs_override:
                if accept_index is not None:
                    headers[accept_index] = (b"accept", b"application/json")
                else:
                    headers.append((b"accept", b"application/json"))
                scope = {**scope, "headers": headers}
        await app(scope, receive, send)
    return _wrapped


def _with_mcp_get_health(app: Callable[[dict, Callable, Callable], Awaitable[None]], path: str):
    async def _wrapped(scope, receive, send):
        if scope.get("type") == "http" and scope.get("method") == "GET":
            if scope.get("path") == path:
                from starlette.responses import JSONResponse
                response = JSONResponse(
                    {
                        "status": "ok",
                        "message": "MCP endpoint ready. Use POST /mcp with JSON-RPC.",
                    }
                )
                await response(scope, receive, send)
                return
        await app(scope, receive, send)
    return _wrapped


@mcp.tool(
    name="scribe_list_videos",
    description="Scribe - List all videos with status and metadata."
)
async def list_videos() -> dict:
    return await _get("/api/videos")


@mcp.tool(
    name="scribe_health_check",
    description="Scribe - Check backend health."
)
async def health_check() -> dict:
    return await _get("/health")


@mcp.tool(
    name="scribe_config_check",
    description="Scribe - Check backend configuration status."
)
async def config_check() -> dict:
    return await _get("/config-check")


@mcp.tool(
    name="scribe_get_video",
    description="Scribe - Get a single video by ID."
)
async def get_video(video_id: int) -> dict:
    return await _get(f"/api/videos/{video_id}")


@mcp.tool(
    name="scribe_upload_video",
    description="Scribe - Upload a video file for transcription. Provide a local file path and optional transcription provider."
)
async def upload_video(file_path: str, transcription_provider: Optional[str] = None) -> dict:
    data = {}
    if transcription_provider:
        data["transcription_provider"] = transcription_provider
    with open(file_path, "rb") as f:
        files = {"file": (os.path.basename(file_path), f, "application/octet-stream")}
        return await _post("/api/videos/upload", files=files, json=data if data else None)


@mcp.tool(
    name="scribe_process_youtube",
    description="Scribe - Process a YouTube URL for transcription."
)
async def process_youtube(url: str, transcription_provider: Optional[str] = None) -> dict:
    payload = {"url": url}
    if transcription_provider:
        payload["transcription_provider"] = transcription_provider
    return await _post("/api/videos/youtube", json=payload)


@mcp.tool(
    name="scribe_process_block_storage",
    description="Scribe - Process a video from block storage URL."
)
async def process_block_storage(url: str, title: Optional[str] = None, transcription_provider: Optional[str] = None) -> dict:
    payload = {"url": url}
    if title:
        payload["title"] = title
    if transcription_provider:
        payload["transcription_provider"] = transcription_provider
    return await _post("/api/videos/block-storage", json=payload)


@mcp.tool(
    name="scribe_get_transcript",
    description="Scribe - Get transcript text for a video."
)
async def get_transcript(video_id: int) -> dict:
    return await _get(f"/api/videos/{video_id}/transcript")


@mcp.tool(
    name="scribe_get_transcript_from_storage",
    description="Scribe - Get transcript text for a video from block storage."
)
async def get_transcript_from_storage(video_id: int) -> dict:
    return await _get(f"/api/videos/{video_id}/transcript/storage")


@mcp.tool(
    name="scribe_metadata_check",
    description="Scribe - Check transcript metadata availability (timestamps/speakers)."
)
async def metadata_check(video_id: int) -> dict:
    return await _get(f"/api/videos/{video_id}/metadata-check")


@mcp.tool(
    name="scribe_generate_summary",
    description="Scribe - Generate a summary for one or more videos. detail: low|medium|high."
)
async def generate_summary(video_ids: List[int], detail: Optional[str] = None) -> dict:
    payload: Dict[str, Any] = {"video_ids": video_ids}
    if detail:
        payload["detail"] = detail
    return await _post("/api/summarize", json=payload)


@mcp.tool(
    name="scribe_generate_summary_stream",
    description="Scribe - Stream summary generation (aggregates SSE to a single response)."
)
async def generate_summary_stream(video_ids: List[int], detail: Optional[str] = None) -> dict:
    payload: Dict[str, Any] = {"video_ids": video_ids}
    if detail:
        payload["detail"] = detail
    return await _post_sse("/api/summarize/stream", json_body=payload)


@mcp.tool(
    name="scribe_generate_summary_stream_raw",
    description="Scribe - Stream summary generation and return raw SSE events."
)
async def generate_summary_stream_raw(video_ids: List[int], detail: Optional[str] = None) -> dict:
    payload: Dict[str, Any] = {"video_ids": video_ids}
    if detail:
        payload["detail"] = detail
    return await _post_sse_events("/api/summarize/stream", json_body=payload)


@mcp.tool(
    name="scribe_chat",
    description="Scribe - Chat with one or more videos. Provide message, video_ids, optional persona_id and conversation_history."
)
async def chat(
    video_ids: List[int],
    message: str,
    persona_id: Optional[int] = None,
    conversation_history: Optional[List[Dict[str, Any]]] = None,
) -> dict:
    payload: Dict[str, Any] = {"video_ids": video_ids, "message": message}
    if persona_id is not None:
        payload["persona_id"] = persona_id
    if conversation_history is not None:
        payload["conversation_history"] = conversation_history
    return await _post("/api/chat", json=payload)


@mcp.tool(
    name="scribe_chat_stream",
    description="Scribe - Stream chat with one or more videos (aggregates SSE to a single response)."
)
async def chat_stream(
    video_ids: List[int],
    message: str,
    persona_id: Optional[int] = None,
    conversation_history: Optional[List[Dict[str, Any]]] = None,
) -> dict:
    payload: Dict[str, Any] = {"video_ids": video_ids, "message": message}
    if persona_id is not None:
        payload["persona_id"] = persona_id
    if conversation_history is not None:
        payload["conversation_history"] = conversation_history
    return await _post_sse("/api/chat/stream", json_body=payload)


@mcp.tool(
    name="scribe_chat_stream_raw",
    description="Scribe - Stream chat and return raw SSE events."
)
async def chat_stream_raw(
    video_ids: List[int],
    message: str,
    persona_id: Optional[int] = None,
    conversation_history: Optional[List[Dict[str, Any]]] = None,
) -> dict:
    payload: Dict[str, Any] = {"video_ids": video_ids, "message": message}
    if persona_id is not None:
        payload["persona_id"] = persona_id
    if conversation_history is not None:
        payload["conversation_history"] = conversation_history
    return await _post_sse_events("/api/chat/stream", json_body=payload)


@mcp.tool(
    name="scribe_generate_moments",
    description="Scribe - Generate key moments with timestamps for a video."
)
async def generate_moments(video_id: int, count: Optional[int] = None) -> dict:
    payload: Dict[str, Any] = {}
    if count:
        payload["count"] = count
    return await _post(f"/api/videos/{video_id}/moments", json=payload or None)


@mcp.tool(
    name="scribe_generate_moment_screenshots",
    description="Scribe - Generate screenshots for existing key moments."
)
async def generate_moment_screenshots(video_id: int) -> dict:
    return await _post(f"/api/videos/{video_id}/moments/screenshots")


@mcp.tool(
    name="scribe_generate_transitions",
    description="Scribe - Generate transition points for a video. density: low|medium|high."
)
async def generate_transitions(video_id: int, density: Optional[str] = None, count: Optional[int] = None) -> dict:
    payload: Dict[str, Any] = {}
    if density:
        payload["density"] = density
    if count:
        payload["count"] = count
    return await _post(f"/api/videos/{video_id}/transitions", json=payload or None)


@mcp.tool(
    name="scribe_generate_transition_screenshots",
    description="Scribe - Generate screenshots for transition points."
)
async def generate_transition_screenshots(video_id: int) -> dict:
    return await _post(f"/api/videos/{video_id}/transitions/screenshots")


@mcp.tool(
    name="scribe_build_report",
    description="Scribe - Build a report for a video. source: moments|transitions."
)
async def build_report(video_id: int, source: str = "moments") -> dict:
    return await _get(f"/api/videos/{video_id}/report?source={source}")


@mcp.tool(
    name="scribe_save_report",
    description="Scribe - Save a report (markdown + HTML) for a video."
)
async def save_report(video_id: int, report_markdown: str, report_html: str, density: str, source: str) -> dict:
    payload = {
        "report_markdown": report_markdown,
        "report_html": report_html,
        "density": density,
        "source": source
    }
    return await _post(f"/api/videos/{video_id}/report/save", json=payload)


@mcp.tool(
    name="scribe_get_saved_report",
    description="Scribe - Get a saved report for a video."
)
async def get_saved_report(video_id: int) -> dict:
    return await _get(f"/api/videos/{video_id}/report/saved")


@mcp.tool(
    name="scribe_download_report_html",
    description="Scribe - Get saved report HTML (may redirect to blob)."
)
async def download_report_html(video_id: int) -> dict:
    return await _get(f"/api/videos/{video_id}/report/saved/html")


@mcp.tool(
    name="scribe_delete_video",
    description="Scribe - Delete a video by ID."
)
async def delete_video(video_id: int) -> dict:
    return await _delete(f"/api/videos/{video_id}")


@mcp.tool(
    name="scribe_clear_all_videos",
    description="Scribe - Delete all videos and associated files."
)
async def clear_all_videos() -> dict:
    return await _delete("/api/videos/clear/all")


@mcp.tool(
    name="scribe_list_personas",
    description="Scribe - List all personas."
)
async def list_personas() -> dict:
    return await _get("/api/personas")


@mcp.tool(
    name="scribe_create_persona",
    description="Scribe - Create a new persona."
)
async def create_persona(name: str, prompt_text: str) -> dict:
    return await _post("/api/personas", json={"name": name, "prompt_text": prompt_text})


@mcp.tool(
    name="scribe_get_persona",
    description="Scribe - Get a persona by ID."
)
async def get_persona(persona_id: int) -> dict:
    return await _get(f"/api/personas/{persona_id}")


@mcp.tool(
    name="scribe_update_persona",
    description="Scribe - Update an existing persona."
)
async def update_persona(persona_id: int, name: Optional[str] = None, prompt_text: Optional[str] = None) -> dict:
    payload: Dict[str, Any] = {}
    if name is not None:
        payload["name"] = name
    if prompt_text is not None:
        payload["prompt_text"] = prompt_text
    return await _put(f"/api/personas/{persona_id}", json=payload)


@mcp.tool(
    name="scribe_delete_persona",
    description="Scribe - Delete a persona."
)
async def delete_persona(persona_id: int) -> dict:
    return await _delete(f"/api/personas/{persona_id}")


@mcp.tool(
    name="scribe_seed_personas",
    description="Scribe - Seed starter personas."
)
async def seed_personas() -> dict:
    return await _post("/api/personas/seed")


@mcp.tool(
    name="scribe_seed_persona_status",
    description="Scribe - Check how many starter personas are missing."
)
async def seed_persona_status() -> dict:
    return await _get("/api/personas/seed/status")


if __name__ == "__main__":
    if MCP_TRANSPORT == "streamable-http":
        import uvicorn

        app = mcp.streamable_http_app()
        app = _with_mcp_get_health(app, MCP_PATH)
        if MCP_FORCE_JSON_ACCEPT:
            app = _with_default_accept(app)
        uvicorn.run(app, host=MCP_HOST, port=MCP_PORT, log_level="info")
    else:
        mcp.run(transport=MCP_TRANSPORT)
