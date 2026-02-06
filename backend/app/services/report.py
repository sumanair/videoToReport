import os
import base64
import urllib.request
from typing import List, Dict, Any
from app.config import get_settings

settings = get_settings()


def _to_uploads_url(path: str) -> str:
    """
    Convert a local uploads path to a relative URL.
    """
    uploads_dir = os.path.abspath(settings.upload_dir)
    abs_path = os.path.abspath(path)
    if not abs_path.startswith(uploads_dir):
        return path
    rel = os.path.relpath(abs_path, uploads_dir).replace("\\", "/")
    return f"/uploads/{rel}"


def build_markdown_report(
    title: str,
    moments: List[Dict[str, Any]]
) -> str:
    """
    Build a markdown report with summary paragraphs interspersed with screenshots.
    """
    lines = [f"# {title}", ""]

    if not moments:
        lines.append("_No key moments available._")
        return "\n".join(lines)

    for idx, moment in enumerate(moments, 1):
        moment_title = moment.get("title") or f"Moment {idx}"
        summary = moment.get("summary") or ""
        start = moment.get("start_time")
        end = moment.get("end_time")

        lines.append(f"## {moment_title}")
        if start is not None and end is not None:
            lines.append(f"_Time: {float(start):.2f}s – {float(end):.2f}s_")
        if summary:
            lines.append("")
            lines.append(summary)
        else:
            lines.append("")
            lines.append("_No summary available._")

        screenshot_path = moment.get("screenshot_path")
        screenshot_url = moment.get("screenshot_url")
        if screenshot_url or screenshot_path:
            url = screenshot_url or _to_uploads_url(screenshot_path)
            lines.append("")
            lines.append(f"![{moment_title}]({url})")

        lines.append("")

    return "\n".join(lines)


def _read_image_data_uri(path_or_url: str) -> str | None:
    if not path_or_url:
        return None
    ext = os.path.splitext(path_or_url)[1].lower()
    mime = "image/jpeg" if ext in {".jpg", ".jpeg"} else "image/png"

    try:
        if path_or_url.startswith("http://") or path_or_url.startswith("https://"):
            with urllib.request.urlopen(path_or_url, timeout=10) as resp:
                data = resp.read()
        else:
            if not os.path.exists(path_or_url):
                return None
            with open(path_or_url, "rb") as f:
                data = f.read()
        encoded = base64.b64encode(data).decode("utf-8")
        return f"data:{mime};base64,{encoded}"
    except Exception:
        return None


def build_html_report(
    title: str,
    moments: List[Dict[str, Any]]
) -> str:
    """
    Build a self-contained HTML report with base64-embedded images.
    """
    parts = [
        "<!doctype html>",
        "<html><head><meta charset='utf-8'>",
        f"<title>{title}</title>",
        "<style>",
        "body{font-family:system-ui, -apple-system, sans-serif; margin:40px; color:#111;}",
        "h1{font-size:28px; margin-bottom:16px;}",
        "h2{font-size:20px; margin-top:24px;}",
        "p{line-height:1.5;}",
        ".time{color:#666; font-size:12px; margin-top:-8px;}",
        "img{max-width:100%; border:1px solid #e5e7eb; border-radius:8px; margin-top:12px;}",
        "</style></head><body>",
        f"<h1>{title}</h1>",
    ]

    if not moments:
        parts.append("<p><em>No key moments available.</em></p>")
    else:
        for idx, moment in enumerate(moments, 1):
            moment_title = moment.get("title") or f"Moment {idx}"
            summary = moment.get("summary") or "No summary available."
            start = moment.get("start_time")
            end = moment.get("end_time")

            parts.append(f"<h2>{moment_title}</h2>")
            if start is not None and end is not None:
                parts.append(f"<div class='time'>Time: {float(start):.2f}s – {float(end):.2f}s</div>")
            parts.append(f"<p>{summary}</p>")

            screenshot_path = moment.get("screenshot_path")
            screenshot_url = moment.get("screenshot_url")
            data_uri = _read_image_data_uri(screenshot_url or screenshot_path) if (screenshot_url or screenshot_path) else None
            if data_uri:
                parts.append(f"<img src='{data_uri}' alt='{moment_title}' />")

    parts.append("</body></html>")
    return "\n".join(parts)
