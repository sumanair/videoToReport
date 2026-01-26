import azure.cognitiveservices.speech as speechsdk
import os
import logging
import time
from app.config import get_settings
from app.services.audio import get_audio_duration, split_audio_into_chunks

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
    logger.info(f"Starting transcription for: {audio_path}")
    
    if not os.path.exists(audio_path):
        raise Exception(f"Audio file not found: {audio_path}")
    
    # Check Azure credentials
    if not settings.azure_speech_key or not settings.azure_speech_region:
        raise Exception("Azure Speech credentials not configured. Please set AZURE_SPEECH_KEY and AZURE_SPEECH_REGION in .env file")
    
    logger.info(f"Using Azure region: {settings.azure_speech_region}")
    
    # Check if audio file is too large and needs chunking
    try:
        duration = get_audio_duration(audio_path)
        logger.info(f"Audio duration: {duration} seconds")
        
        if duration > MAX_AUDIO_DURATION:
            logger.info(f"Audio file is longer than {MAX_AUDIO_DURATION}s, splitting into chunks")
            # Extract video_id from path for chunk naming
            import re
            match = re.search(r'audio_(\d+)', audio_path)
            video_id = int(match.group(1)) if match else 0
            
            chunk_paths = await split_audio_into_chunks(audio_path, video_id, MAX_AUDIO_DURATION)
            
            # Transcribe each chunk and combine results
            all_transcriptions = []
            for i, chunk_path in enumerate(chunk_paths):
                logger.info(f"Transcribing chunk {i+1}/{len(chunk_paths)}: {chunk_path}")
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
            logger.info(f"Total transcription length: {len(full_transcription)} characters")
            return full_transcription
    except Exception as e:
        logger.error(f"Error during transcription: {e}")
        raise

    return await transcribe_audio_chunk(audio_path)


async def transcribe_audio_chunk(audio_path: str) -> str:
    """
    Transcribe a single audio chunk using Azure Speech-to-Text.
    Uses continuous recognition with event handlers.
    """
    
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
    
    logger.info("Starting continuous recognition...")
    speech_recognizer.start_continuous_recognition()
    
    # Wait for completion
    timeout = 300  # 5 minute timeout
    elapsed = 0
    while not done and elapsed < timeout:
        time.sleep(0.5)
        elapsed += 0.5
    
    speech_recognizer.stop_continuous_recognition()
    
    if error_message:
        raise Exception(error_message)
    
    if not transcription_parts:
        logger.warning("No transcription segments collected")
        return "No speech detected in the audio."
    
    full_transcription = " ".join(transcription_parts)
    logger.info(f"Total transcription length: {len(full_transcription)} characters")
    return full_transcription
