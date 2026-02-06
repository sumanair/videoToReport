import os
from typing import List, Dict, Any
import ffmpeg
from app.config import get_settings
from app.services.block_storage import upload_to_block_storage, delete_local_file

settings = get_settings()


def _ensure_screenshots_dir() -> str:
    screenshots_dir = os.path.join(settings.upload_dir, "screenshots")
    os.makedirs(screenshots_dir, exist_ok=True)
    return screenshots_dir


def extract_screenshot(video_path: str, timestamp: float, output_path: str) -> None:
    """Extract a single frame at the given timestamp (seconds)."""
    stream = ffmpeg.input(video_path, ss=timestamp)
    stream = ffmpeg.output(stream, output_path, vframes=1, format="image2", vcodec="mjpeg")
    ffmpeg.run(stream, overwrite_output=True, capture_stdout=True, capture_stderr=True)


async def generate_screenshots_for_moments(
    video_path: str,
    moments: List[Dict[str, Any]],
    video_id: int
) -> List[Dict[str, Any]]:
    """
    Generate screenshots for each moment. Uses midpoint of start/end.
    Adds `screenshot_path` to each moment (local path).
    """
    screenshots_dir = _ensure_screenshots_dir()
    updated = []

    for idx, moment in enumerate(moments):
        start = moment.get("start_time")
        end = moment.get("end_time")
        if start is None or end is None:
            updated.append(moment)
            continue

        ts = (float(start) + float(end)) / 2.0
        filename = f"video_{video_id}_moment_{idx+1}.jpg"
        output_path = os.path.join(screenshots_dir, filename)

        try:
            extract_screenshot(video_path, ts, output_path)
            moment = dict(moment)
            moment["screenshot_path"] = output_path
            if settings.blob_uploads_enabled:
                provider = settings.storage_provider
                destination_key = f"screenshots/video_{video_id}_moment_{idx+1}.jpg"
                url = await upload_to_block_storage(output_path, destination_key, provider=provider)
                moment["screenshot_url"] = url
                await delete_local_file(output_path)
        except Exception:
            # Best-effort; leave moment unchanged on failure
            pass

        updated.append(moment)

    return updated
