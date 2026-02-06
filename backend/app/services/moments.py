import json
from typing import List, Optional, Dict, Any


def _speaker_for_time(speaker_labels: List[dict], t: float) -> Optional[int]:
    for label in speaker_labels:
        if label.get("from") is None or label.get("to") is None:
            continue
        if label["from"] <= t <= label["to"]:
            return label.get("speaker")
    return None


def build_timecoded_transcript(
    timestamps: List[list],
    speaker_labels: Optional[List[dict]] = None,
    window_seconds: int = 12
) -> str:
    """
    Build a timecoded transcript grouped into windows.
    Each line: [start-end] (speaker X) text...
    """
    if not timestamps:
        return ""

    # Ensure sorted by start time
    timestamps = sorted(timestamps, key=lambda x: x[1] if len(x) > 1 else 0)
    speaker_labels = speaker_labels or []

    segments: List[Dict[str, Any]] = []
    current = None

    for item in timestamps:
        if len(item) < 3:
            continue
        word, start, end = item[0], float(item[1]), float(item[2])
        if current is None:
            current = {"start": start, "end": end, "words": [word]}
            continue

        if start - current["start"] <= window_seconds:
            current["end"] = end
            current["words"].append(word)
        else:
            segments.append(current)
            current = {"start": start, "end": end, "words": [word]}

    if current:
        segments.append(current)

    lines = []
    for seg in segments:
        speaker = _speaker_for_time(speaker_labels, seg["start"])
        speaker_text = f"(speaker {speaker}) " if speaker is not None else ""
        text = " ".join(seg["words"])
        lines.append(f"[{seg['start']:.2f}-{seg['end']:.2f}] {speaker_text}{text}")

    return "\n".join(lines)


def parse_json_safe(text: str) -> Optional[object]:
    try:
        return json.loads(text)
    except Exception:
        return None
