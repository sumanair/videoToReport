import azure.cognitiveservices.speech as speechsdk
import os
import logging
import time
import asyncio
import json
from app.config import get_settings
from app.services.audio import get_audio_duration, split_audio_into_chunks, split_audio_into_chunks_with_offsets

settings = get_settings()
logger = logging.getLogger(__name__)

# Maximum audio duration in seconds before chunking
MAX_AUDIO_DURATION = 300


async def transcribe_audio(audio_path: str) -> str:
    """
    Transcribe audio file using Azure Speech-to-Text.
    Uses continuous recognition for longer audio files.
    For large files, splits into chunks and processes them separately.
    """
    logger.info(f"[AZURE] Starting transcription for: {audio_path}")
    
    if not os.path.exists(audio_path):
        raise Exception(f"Audio file not found: {audio_path}")
    
    # Check Azure credentials
    if not settings.azure_speech_key or not settings.azure_speech_region:
        raise Exception("Azure Speech credentials not configured. Please set AZURE_SPEECH_KEY and AZURE_SPEECH_REGION in .env file")
    
    logger.info(f"[AZURE] Using region: {settings.azure_speech_region}")
    
    # Check if audio file is too large and needs chunking
    try:
        duration = get_audio_duration(audio_path)
        logger.info(f"[AZURE] Audio duration: {duration} seconds")
        
        if duration > MAX_AUDIO_DURATION:
            logger.info(f"[AZURE] Audio file is longer than {MAX_AUDIO_DURATION}s, splitting into chunks")
            # Extract video_id from path for chunk naming
            import re
            match = re.search(r'audio_(\d+)', audio_path)
            video_id = int(match.group(1)) if match else 0
            
            chunk_paths = await split_audio_into_chunks(audio_path, video_id, MAX_AUDIO_DURATION)
            
            # Transcribe each chunk and combine results
            all_transcriptions = []
            for i, chunk_path in enumerate(chunk_paths):
                logger.info(f"[AZURE] Transcribing chunk {i+1}/{len(chunk_paths)}: {chunk_path}")
                chunk_transcription = await transcribe_audio_chunk(chunk_path)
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
            logger.info(f"[AZURE] Total transcription length: {len(full_transcription)} characters")
            return full_transcription
    except Exception as e:
        logger.error(f"[AZURE] Error during transcription: {e}")
        raise

    return await transcribe_audio_chunk(audio_path)


async def transcribe_audio_chunk(audio_path: str) -> str:
    """
    Transcribe a single audio chunk using Azure Speech-to-Text.
    Uses continuous recognition with event handlers.
    """
    
    logger.info(f"[AZURE] transcribe_audio_chunk: {audio_path}")
    speech_config = speechsdk.SpeechConfig(
        subscription=settings.azure_speech_key,
        region=settings.azure_speech_region
    )
    speech_config.speech_recognition_language = "en-US"
    
    audio_config = speechsdk.AudioConfig(filename=audio_path)
    speech_recognizer = speechsdk.SpeechRecognizer(
        speech_config=speech_config,
        audio_config=audio_config
    )
    
    transcription_parts = []
    done = False
    error_message = None
    
    def handle_result(evt):
        nonlocal transcription_parts
        if evt.result.reason == speechsdk.ResultReason.RecognizedSpeech:
            text = evt.result.text
            if text and text.strip():
                logger.info(f"Recognized: {text[:100]}...")
                transcription_parts.append(text)
        elif evt.result.reason == speechsdk.ResultReason.NoMatch:
            logger.warning("No speech could be recognized")
    
    def handle_canceled(evt):
        nonlocal done, error_message
        done = True
        if evt.reason == speechsdk.CancellationReason.Error:
            error_message = f"Transcription error: {evt.error_details}"
            logger.error(error_message)
    
    def handle_session_stopped(evt):
        nonlocal done
        done = True
        logger.info("Session stopped")
    
    speech_recognizer.recognized.connect(handle_result)
    speech_recognizer.canceled.connect(handle_canceled)
    speech_recognizer.session_stopped.connect(handle_session_stopped)
    
    logger.info("[AZURE] Starting continuous recognition...")
    speech_recognizer.start_continuous_recognition()
    
    # Wait for completion
    timeout = 300  # 5 minute timeout
    elapsed = 0
    while not done and elapsed < timeout:
        await asyncio.sleep(0.5)
        elapsed += 0.5
    
    speech_recognizer.stop_continuous_recognition()
    logger.info(f"[AZURE] stop_continuous_recognition() after {elapsed}s")
    
    if error_message:
        raise Exception(error_message)
    
    if not transcription_parts:
        logger.warning("No transcription segments collected")
        return "No speech detected in the audio."
    
    full_transcription = " ".join(transcription_parts)
    logger.info(f"[AZURE] Total transcription length: {len(full_transcription)} characters")
    return full_transcription


async def transcribe_audio_with_metadata(audio_path: str) -> tuple[str, list | None, list | None]:
    """
    Transcribe audio with word-level timestamps and speaker labels (if available).
    Returns (transcription_text, timestamps, speaker_labels).
    """
    logger.info(f"[AZURE] Starting transcription with metadata for: {audio_path}")

    if not os.path.exists(audio_path):
        raise Exception(f"Audio file not found: {audio_path}")

    if not settings.azure_speech_key or not settings.azure_speech_region:
        raise Exception("Azure Speech credentials not configured. Please set AZURE_SPEECH_KEY and AZURE_SPEECH_REGION in .env file")

    duration = get_audio_duration(audio_path)
    if duration > MAX_AUDIO_DURATION:
        logger.info(f"[AZURE] Metadata path: chunked (duration={duration}s)")
        chunk_meta = await split_audio_into_chunks_with_offsets(audio_path, _extract_video_id(audio_path), MAX_AUDIO_DURATION)
        all_text = []
        all_timestamps = []
        all_speaker_labels = []

        for chunk in chunk_meta:
            logger.info(f"[AZURE] Metadata chunk: {chunk['path']} offset={chunk['start_time']}")
            chunk_text, chunk_timestamps, chunk_speakers = await transcribe_audio_chunk_with_metadata(chunk["path"])
            offset = float(chunk["start_time"])

            if chunk_text and chunk_text.strip():
                all_text.append(chunk_text.strip())

            if chunk_timestamps:
                for item in chunk_timestamps:
                    if len(item) >= 3:
                        all_timestamps.append([item[0], item[1] + offset, item[2] + offset])

            if chunk_speakers:
                for label in chunk_speakers:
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
        logger.info(f"[AZURE] Metadata merged: words={len(all_timestamps)} speakers={len(all_speaker_labels)}")

        if settings.azure_speech_batch_diarization_enabled:
            try:
                from app.services.azure_batch import get_speaker_labels_for_audio
                batch_labels = await get_speaker_labels_for_audio(audio_path, _extract_video_id(audio_path))
                if batch_labels:
                    all_speaker_labels = batch_labels
            except Exception as e:
                logger.warning(f"[AZURE] Batch diarization failed (chunked): {e}")

        return full_transcription, all_timestamps or None, all_speaker_labels or None

    # Fast path for short audio
    if duration <= 60:
        logger.info("[AZURE] Metadata path: fast (recognize_once)")
        text, timestamps, speaker_labels = await transcribe_audio_chunk_with_metadata_once(audio_path)
        if settings.azure_speech_batch_diarization_enabled:
            try:
                from app.services.azure_batch import get_speaker_labels_for_audio
                batch_labels = await get_speaker_labels_for_audio(audio_path, _extract_video_id(audio_path))
                if batch_labels:
                    speaker_labels = batch_labels
            except Exception as e:
                logger.warning(f"[AZURE] Batch diarization failed (fast): {e}")
        return text, timestamps, speaker_labels

    logger.info("[AZURE] Metadata path: continuous")
    text, timestamps, speaker_labels = await transcribe_audio_chunk_with_metadata(audio_path)
    if settings.azure_speech_batch_diarization_enabled:
        try:
            from app.services.azure_batch import get_speaker_labels_for_audio
            batch_labels = await get_speaker_labels_for_audio(audio_path, _extract_video_id(audio_path))
            if batch_labels:
                speaker_labels = batch_labels
        except Exception as e:
            logger.warning(f"[AZURE] Batch diarization failed (continuous): {e}")
    return text, timestamps, speaker_labels


def _extract_video_id(audio_path: str) -> int:
    import re
    match = re.search(r'audio_(\d+)', audio_path)
    return int(match.group(1)) if match else 0


async def transcribe_audio_chunk_with_metadata(audio_path: str) -> tuple[str, list | None, list | None]:
    """
    Transcribe a single audio chunk using Azure Speech-to-Text and collect metadata.
    """
    logger.info(f"[AZURE] transcribe_audio_chunk_with_metadata: {audio_path}")
    speech_config = speechsdk.SpeechConfig(
        subscription=settings.azure_speech_key,
        region=settings.azure_speech_region
    )
    speech_config.speech_recognition_language = "en-US"
    speech_config.output_format = speechsdk.OutputFormat.Detailed
    speech_config.set_property(
        speechsdk.PropertyId.SpeechServiceResponse_RequestWordLevelTimestamps,
        "true"
    )
    try:
        speech_config.set_property(
            speechsdk.PropertyId.SpeechServiceResponse_RequestSpeakerDiarization,
            "true"
        )
    except Exception as e:
        logger.warning(f"[AZURE] Speaker diarization not supported by SDK: {e}")

    audio_config = speechsdk.AudioConfig(filename=audio_path)
    speech_recognizer = speechsdk.SpeechRecognizer(
        speech_config=speech_config,
        audio_config=audio_config
    )

    transcription_parts = []
    timestamps = []
    speaker_labels = []
    done = False
    error_message = None

    def handle_result(evt):
        nonlocal transcription_parts, timestamps, speaker_labels
        if evt.result.reason == speechsdk.ResultReason.RecognizedSpeech:
            text = evt.result.text
            if text and text.strip():
                transcription_parts.append(text)

            # Parse detailed JSON for word timestamps + speaker
            try:
                data = json.loads(evt.result.json)
                nbest = data.get("NBest", [])
                if nbest:
                    words = nbest[0].get("Words", [])
                    for w in words:
                        word = w.get("Word")
                        offset = w.get("Offset", 0)
                        duration = w.get("Duration", 0)
                        start = float(offset) / 10_000_000
                        end = float(offset + duration) / 10_000_000
                        if word:
                            timestamps.append([word, start, end])

                    # Speaker diarization (if provided)
                    for w in words:
                        speaker = w.get("SpeakerId")
                        if speaker is None:
                            continue
                        offset = w.get("Offset", 0)
                        duration = w.get("Duration", 0)
                        start = float(offset) / 10_000_000
                        end = float(offset + duration) / 10_000_000
                        speaker_labels.append({
                            "speaker": speaker,
                            "from": start,
                            "to": end
                        })
            except Exception as e:
                logger.warning(f"[AZURE] Failed to parse word metadata: {e}")
        elif evt.result.reason == speechsdk.ResultReason.NoMatch:
            logger.warning("No speech could be recognized")

    def handle_canceled(evt):
        nonlocal done, error_message
        done = True
        if evt.reason == speechsdk.CancellationReason.Error:
            error_message = f"Transcription error: {evt.error_details}"
            logger.error(error_message)

    def handle_session_stopped(evt):
        nonlocal done
        done = True

    speech_recognizer.recognized.connect(handle_result)
    speech_recognizer.canceled.connect(handle_canceled)
    speech_recognizer.session_stopped.connect(handle_session_stopped)

    logger.info("[AZURE] start_continuous_recognition()")
    speech_recognizer.start_continuous_recognition()
    timeout = 300
    elapsed = 0
    while not done and elapsed < timeout:
        await asyncio.sleep(0.5)
        elapsed += 0.5

    speech_recognizer.stop_continuous_recognition()
    logger.info(f"[AZURE] stop_continuous_recognition() after {elapsed}s")

    if error_message:
        raise Exception(error_message)

    if not transcription_parts:
        return "No speech detected in the audio.", None, None

    full_transcription = " ".join(transcription_parts)
    logger.info(f"[AZURE] Metadata chunk done: words={len(timestamps)} speakers={len(speaker_labels)}")
    # If speaker_labels is empty, return None for clarity
    return full_transcription, timestamps or None, speaker_labels or None


async def transcribe_audio_chunk_with_metadata_once(audio_path: str) -> tuple[str, list | None, list | None]:
    """
    Faster path for short audio using recognize_once.
    """
    logger.info(f"[AZURE] transcribe_audio_chunk_with_metadata_once: {audio_path}")
    speech_config = speechsdk.SpeechConfig(
        subscription=settings.azure_speech_key,
        region=settings.azure_speech_region
    )
    speech_config.speech_recognition_language = "en-US"
    speech_config.output_format = speechsdk.OutputFormat.Detailed
    speech_config.set_property(
        speechsdk.PropertyId.SpeechServiceResponse_RequestWordLevelTimestamps,
        "true"
    )
    try:
        speech_config.set_property(
            speechsdk.PropertyId.SpeechServiceResponse_RequestSpeakerDiarization,
            "true"
        )
    except Exception as e:
        logger.warning(f"[AZURE] Speaker diarization not supported by SDK: {e}")

    audio_config = speechsdk.AudioConfig(filename=audio_path)
    speech_recognizer = speechsdk.SpeechRecognizer(
        speech_config=speech_config,
        audio_config=audio_config
    )

    logger.info("[AZURE] recognize_once_async()")
    result = speech_recognizer.recognize_once_async().get()

    if result.reason == speechsdk.ResultReason.Canceled:
        raise Exception(result.cancellation_details.error_details)

    if result.reason != speechsdk.ResultReason.RecognizedSpeech:
        return "No speech detected in the audio.", None, None

    transcription = result.text or ""
    timestamps = []
    speaker_labels = []

    try:
        data = json.loads(result.json)
        nbest = data.get("NBest", [])
        if nbest:
            words = nbest[0].get("Words", [])
            for w in words:
                word = w.get("Word")
                offset = w.get("Offset", 0)
                duration = w.get("Duration", 0)
                start = float(offset) / 10_000_000
                end = float(offset + duration) / 10_000_000
                if word:
                    timestamps.append([word, start, end])

            for w in words:
                speaker = w.get("SpeakerId")
                if speaker is None:
                    continue
                offset = w.get("Offset", 0)
                duration = w.get("Duration", 0)
                start = float(offset) / 10_000_000
                end = float(offset + duration) / 10_000_000
                speaker_labels.append({
                    "speaker": speaker,
                    "from": start,
                    "to": end
                })
    except Exception as e:
        logger.warning(f"[AZURE] Failed to parse recognize_once metadata: {e}")

    logger.info(f"[AZURE] recognize_once words={len(timestamps)} speakers={len(speaker_labels)}")
    return transcription, timestamps or None, speaker_labels or None
