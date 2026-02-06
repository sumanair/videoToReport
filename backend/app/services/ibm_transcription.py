import os
import logging
from typing import Optional, Tuple, List
from ibm_watson import SpeechToTextV1
from ibm_cloud_sdk_core.authenticators import IAMAuthenticator
from app.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


async def transcribe_audio_watson(audio_path: str) -> str:
    """
    Transcribe audio file using IBM Watson Speech-to-Text.
    
    Args:
        audio_path: Path to audio file (WAV format recommended)
    
    Returns:
        str: Transcription text
    """
    logger.info(f"Starting IBM Watson transcription for: {audio_path}")
    
    if not os.path.exists(audio_path):
        raise Exception(f"Audio file not found: {audio_path}")
    
    # Check IBM Watson credentials
    if not settings.ibm_watson_speech_api_key or not settings.ibm_watson_speech_url:
        raise Exception("IBM Watson Speech credentials not configured. Please set IBM_WATSON_SPEECH_API_KEY and IBM_WATSON_SPEECH_URL in .env file")
    
    try:
        # Initialize IBM Watson Speech-to-Text
        authenticator = IAMAuthenticator(settings.ibm_watson_speech_api_key)
        speech_to_text = SpeechToTextV1(authenticator=authenticator)
        speech_to_text.set_service_url(settings.ibm_watson_speech_url)
        
        # Open and transcribe audio file
        with open(audio_path, 'rb') as audio_file:
            logger.info("Sending audio to IBM Watson Speech-to-Text...")
            
            # Recognize audio with appropriate settings
            response = speech_to_text.recognize(
                audio=audio_file,
                content_type='audio/wav',
                model='en-US_BroadbandModel',  # Use broadband model for 16kHz audio
                max_alternatives=1
            ).get_result()
        
        # Extract transcription from response
        transcription_parts = []
        
        if 'results' in response:
            for result in response['results']:
                if 'alternatives' in result and len(result['alternatives']) > 0:
                    transcript = result['alternatives'][0].get('transcript', '')
                    if transcript.strip():
                        transcription_parts.append(transcript.strip())
        
        if not transcription_parts:
            logger.warning("No transcription segments collected from IBM Watson")
            return "No speech detected in the audio."
        
        full_transcription = " ".join(transcription_parts)
        logger.info(f"IBM Watson transcription complete: {len(full_transcription)} characters")
        
        return full_transcription
        
    except Exception as e:
        logger.error(f"IBM Watson transcription error: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        raise Exception(f"IBM Watson Speech-to-Text error: {str(e)}")


async def transcribe_audio_watson_with_metadata(
    audio_path: str,
    chunk_duration: int = 300
) -> Tuple[str, Optional[List], Optional[List]]:
    """
    Transcribe audio and return timestamps + speaker labels when available.
    Returns (transcription_text, timestamps, speaker_labels).
    """
    from app.services.audio import get_audio_duration, split_audio_into_chunks_with_offsets

    logger.info(f"Starting IBM Watson transcription with metadata for: {audio_path}")

    duration = get_audio_duration(audio_path)
    if duration > chunk_duration:
        chunk_meta = await split_audio_into_chunks_with_offsets(audio_path, _extract_video_id(audio_path), chunk_duration)
        all_text = []
        all_timestamps: List = []
        all_speaker_labels: List = []
        speaker_map = {}
        next_global_speaker = 0
        last_global_speaker = None

        for chunk in chunk_meta:
            chunk_path = chunk["path"]
            offset = float(chunk["start_time"])
            chunk_text, chunk_timestamps, chunk_speakers = await _transcribe_audio_watson_metadata_raw(chunk_path)

            if chunk_text and chunk_text.strip():
                all_text.append(chunk_text.strip())

            if chunk_timestamps:
                for item in chunk_timestamps:
                    # item = [word, start, end]
                    if len(item) >= 3:
                        all_timestamps.append([item[0], item[1] + offset, item[2] + offset])

            if chunk_speakers:
                # Remap local speaker ids to global ids for continuity
                remapped_labels, speaker_map, next_global_speaker, last_global_speaker = _remap_speaker_labels(
                    chunk_speakers,
                    speaker_map,
                    next_global_speaker,
                    last_global_speaker
                )
                for label in remapped_labels:
                    label = dict(label)
                    if "from" in label:
                        label["from"] = label["from"] + offset
                    if "to" in label:
                        label["to"] = label["to"] + offset
                    all_speaker_labels.append(label)

        # Clean up chunk files
        for chunk in chunk_meta:
            try:
                if chunk["path"] != audio_path and os.path.exists(chunk["path"]):
                    os.remove(chunk["path"])
            except Exception as e:
                logger.warning(f"Could not delete chunk file {chunk['path']}: {e}")

        if not all_text:
            return "No speech detected in the audio.", None, all_speaker_labels or None

        full_transcription = " ".join(all_text)
        return full_transcription, all_timestamps or None, all_speaker_labels or None

    return await _transcribe_audio_watson_metadata_raw(audio_path)


def _extract_video_id(audio_path: str) -> int:
    import re
    match = re.search(r'audio_(\d+)', audio_path)
    return int(match.group(1)) if match else 0


async def _transcribe_audio_watson_metadata_raw(
    audio_path: str
) -> Tuple[str, Optional[List], Optional[List]]:
    if not os.path.exists(audio_path):
        raise Exception(f"Audio file not found: {audio_path}")

    if not settings.ibm_watson_speech_api_key or not settings.ibm_watson_speech_url:
        raise Exception("IBM Watson Speech credentials not configured. Please set IBM_WATSON_SPEECH_API_KEY and IBM_WATSON_SPEECH_URL in .env file")

    try:
        authenticator = IAMAuthenticator(settings.ibm_watson_speech_api_key)
        speech_to_text = SpeechToTextV1(authenticator=authenticator)
        speech_to_text.set_service_url(settings.ibm_watson_speech_url)

        with open(audio_path, 'rb') as audio_file:
            logger.info("Sending audio to IBM Watson Speech-to-Text (timestamps + speaker labels)...")
            response = speech_to_text.recognize(
                audio=audio_file,
                content_type='audio/wav',
                model='en-US_BroadbandModel',
                max_alternatives=1,
                timestamps=True,
                speaker_labels=True
            ).get_result()

        transcription_parts = []
        timestamps: List = []

        if 'results' in response:
            for result in response['results']:
                if 'alternatives' in result and len(result['alternatives']) > 0:
                    alt = result['alternatives'][0]
                    transcript = alt.get('transcript', '')
                    if transcript.strip():
                        transcription_parts.append(transcript.strip())
                    if alt.get('timestamps'):
                        timestamps.extend(alt.get('timestamps'))

        speaker_labels = response.get('speaker_labels')

        if not transcription_parts:
            logger.warning("No transcription segments collected from IBM Watson")
            return "No speech detected in the audio.", None, speaker_labels

        full_transcription = " ".join(transcription_parts)
        logger.info(f"IBM Watson transcription complete: {len(full_transcription)} characters")

        return full_transcription, timestamps or None, speaker_labels or None
    except Exception as e:
        logger.error(f"IBM Watson transcription error: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        raise Exception(f"IBM Watson Speech-to-Text error: {str(e)}")


def _remap_speaker_labels(
    chunk_speakers: List[dict],
    speaker_map: dict,
    next_global_speaker: int,
    last_global_speaker: Optional[int]
) -> Tuple[List[dict], dict, int, Optional[int]]:
    """
    Best-effort global speaker continuity across chunks.
    Maps local speaker ids to global ids using order of appearance and
    continuity from the previous chunk's last speaker.
    """
    local_order = []
    for label in chunk_speakers:
        speaker_id = label.get("speaker")
        if speaker_id is None:
            continue
        if speaker_id not in local_order:
            local_order.append(speaker_id)

    if not local_order:
        return chunk_speakers, speaker_map, next_global_speaker, last_global_speaker

    # Map earliest local speaker to the previous chunk's last global speaker
    if last_global_speaker is not None:
        first_local = local_order[0]
        if first_local not in speaker_map:
            speaker_map[first_local] = last_global_speaker

    # Assign remaining local speakers in order of first appearance
    for local_id in local_order:
        if local_id in speaker_map:
            continue
        speaker_map[local_id] = next_global_speaker
        next_global_speaker += 1

    remapped = []
    for label in chunk_speakers:
        local_id = label.get("speaker")
        if local_id is not None and local_id in speaker_map:
            label = dict(label)
            label["speaker"] = speaker_map[local_id]
        remapped.append(label)

    # Update last speaker as the final label's mapped speaker id
    last_label = remapped[-1]
    last_global = last_label.get("speaker")

    return remapped, speaker_map, next_global_speaker, last_global


async def transcribe_audio_watson_chunked(audio_path: str, chunk_duration: int = 300) -> str:
    """
    Transcribe large audio files by splitting into chunks.
    IBM Watson has file size limits, so this handles large files.
    
    Args:
        audio_path: Path to audio file
        chunk_duration: Duration of each chunk in seconds (default 5 minutes)
    
    Returns:
        str: Combined transcription text
    """
    from app.services.audio import get_audio_duration, split_audio_into_chunks
    
    logger.info(f"Starting chunked IBM Watson transcription for: {audio_path}")
    
    try:
        duration = get_audio_duration(audio_path)
        logger.info(f"Audio duration: {duration} seconds")
        
        if duration <= chunk_duration:
            # File is small enough, transcribe directly
            return await transcribe_audio_watson(audio_path)
        
        # Split into chunks
        logger.info(f"Audio file is longer than {chunk_duration}s, splitting into chunks")
        
        # Extract video_id from path for chunk naming
        import re
        match = re.search(r'audio_(\d+)', audio_path)
        video_id = int(match.group(1)) if match else 0
        
        chunk_paths = await split_audio_into_chunks(audio_path, video_id, chunk_duration)
        
        # Transcribe each chunk
        all_transcriptions = []
        for i, chunk_path in enumerate(chunk_paths):
            logger.info(f"Transcribing chunk {i+1}/{len(chunk_paths)}: {chunk_path}")
            chunk_transcription = await transcribe_audio_watson(chunk_path)
            if chunk_transcription and chunk_transcription.strip():
                all_transcriptions.append(chunk_transcription)
        
        # Clean up chunk files
        for chunk_path in chunk_paths:
            try:
                if chunk_path != audio_path and os.path.exists(chunk_path):
                    os.remove(chunk_path)
            except Exception as e:
                logger.warning(f"Could not delete chunk file {chunk_path}: {e}")
        
        if not all_transcriptions:
            return "No speech detected in the audio."
        
        full_transcription = " ".join(all_transcriptions)
        logger.info(f"Total IBM Watson transcription length: {len(full_transcription)} characters")
        return full_transcription
        
    except Exception as e:
        logger.error(f"Error during chunked IBM Watson transcription: {e}")
        raise
