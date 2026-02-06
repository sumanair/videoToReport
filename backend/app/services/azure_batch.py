import os
import re
import asyncio
import logging
from typing import List, Dict, Any, Optional
import aiohttp
from azure.storage.blob import BlobServiceClient, ContentSettings, generate_blob_sas, BlobSasPermissions
from datetime import datetime, timedelta
from app.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


def _parse_connection_string(conn_str: str) -> dict:
    parts = conn_str.split(";")
    data = {}
    for part in parts:
        if "=" in part:
            k, v = part.split("=", 1)
            data[k] = v
    return data


def _parse_iso_duration_to_seconds(value: str) -> float:
    # Supports PTnHnMnS, PTnS, PTn.MS
    if not value:
        return 0.0
    match = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?", value)
    if not match:
        return 0.0
    hours = float(match.group(1) or 0)
    minutes = float(match.group(2) or 0)
    seconds = float(match.group(3) or 0)
    return hours * 3600 + minutes * 60 + seconds


def upload_audio_for_batch(audio_path: str, blob_name: str) -> str:
    if not settings.azure_storage_connection_string or not settings.azure_storage_container_name:
        raise Exception("Azure Storage is not configured for batch diarization")

    blob_service = BlobServiceClient.from_connection_string(settings.azure_storage_connection_string)
    container_client = blob_service.get_container_client(settings.azure_storage_container_name)
    if not container_client.exists():
        container_client.create_container()

    blob_client = container_client.get_blob_client(blob_name)
    with open(audio_path, "rb") as data:
        blob_client.upload_blob(
            data,
            overwrite=True,
            content_settings=ContentSettings(content_type="audio/wav")
        )

    conn = _parse_connection_string(settings.azure_storage_connection_string)
    account_name = conn.get("AccountName")
    account_key = conn.get("AccountKey")
    if not account_name or not account_key:
        raise Exception("Azure Storage connection string missing AccountName/AccountKey")

    sas = generate_blob_sas(
        account_name=account_name,
        container_name=settings.azure_storage_container_name,
        blob_name=blob_name,
        account_key=account_key,
        permission=BlobSasPermissions(read=True),
        expiry=datetime.utcnow() + timedelta(hours=2),
    )

    return f"{blob_client.url}?{sas}"


async def create_batch_transcription_job(audio_url: str, display_name: str) -> str:
    if not settings.azure_speech_batch_endpoint:
        raise Exception("AZURE_SPEECH_BATCH_ENDPOINT is not configured")
    if not settings.azure_speech_key:
        raise Exception("AZURE_SPEECH_KEY is not configured")

    url = f"{settings.azure_speech_batch_endpoint.rstrip('/')}/transcriptions"
    payload = {
        "displayName": display_name,
        "locale": settings.azure_speech_batch_locale,
        "contentUrls": [audio_url],
        "properties": {
            "diarizationEnabled": True,
            "wordLevelTimestampsEnabled": True
        }
    }

    headers = {
        "Ocp-Apim-Subscription-Key": settings.azure_speech_key,
        "Content-Type": "application/json"
    }

    timeout = aiohttp.ClientTimeout(total=600)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(url, json=payload, headers=headers) as response:
            if response.status >= 400:
                text = await response.text()
                raise Exception(f"Azure batch create failed: HTTP {response.status} - {text}")
            data = await response.json()
            return data.get("self") or data.get("links", {}).get("self")


async def poll_batch_job(job_url: str) -> dict:
    headers = {"Ocp-Apim-Subscription-Key": settings.azure_speech_key}
    timeout = aiohttp.ClientTimeout(total=600)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        while True:
            async with session.get(job_url, headers=headers) as response:
                if response.status >= 400:
                    text = await response.text()
                    raise Exception(f"Azure batch status failed: HTTP {response.status} - {text}")
                data = await response.json()
                status = data.get("status")
                if status in {"Succeeded", "Failed"}:
                    return data
            await asyncio.sleep(settings.azure_speech_batch_poll_seconds)


async def fetch_batch_result(job_url: str) -> dict:
    headers = {"Ocp-Apim-Subscription-Key": settings.azure_speech_key}
    files_url = f"{job_url}/files"
    timeout = aiohttp.ClientTimeout(total=600)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.get(files_url, headers=headers) as response:
            if response.status >= 400:
                text = await response.text()
                raise Exception(f"Azure batch files failed: HTTP {response.status} - {text}")
            files = await response.json()

        values = files.get("values", [])
        content_url = None
        for f in values:
            if f.get("kind") == "Transcription":
                content_url = f.get("links", {}).get("contentUrl")
                break

        if not content_url:
            raise Exception("Azure batch result contentUrl not found")

        async with session.get(content_url) as response:
            if response.status >= 400:
                text = await response.text()
                raise Exception(f"Azure batch content failed: HTTP {response.status} - {text}")
            return await response.json()


def extract_speaker_labels(batch_json: dict) -> List[Dict[str, Any]]:
    labels: List[Dict[str, Any]] = []
    for phrase in batch_json.get("recognizedPhrases", []):
        speaker = phrase.get("speaker")
        offset = _parse_iso_duration_to_seconds(phrase.get("offset"))
        duration = _parse_iso_duration_to_seconds(phrase.get("duration"))
        if speaker is None:
            continue
        labels.append({
            "speaker": speaker,
            "from": offset,
            "to": offset + duration
        })
    return labels


async def get_speaker_labels_for_audio(audio_path: str, video_id: int) -> Optional[List[Dict[str, Any]]]:
    if not settings.azure_speech_batch_diarization_enabled:
        return None

    blob_name = f"batch-audio/audio_{video_id}.wav"
    audio_url = upload_audio_for_batch(audio_path, blob_name)
    job_url = await create_batch_transcription_job(audio_url, f"video-{video_id}-diarization")
    job = await poll_batch_job(job_url)
    if job.get("status") != "Succeeded":
        logger.warning(f"Azure batch diarization failed: {job.get('status')}")
        return None
    result = await fetch_batch_result(job_url)
    return extract_speaker_labels(result)
