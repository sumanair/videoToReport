"""
Transcription Router Service
Routes transcription requests to the appropriate provider (Azure or IBM Watson)
"""
import logging
from typing import Literal

logger = logging.getLogger(__name__)

TranscriptionProvider = Literal["azure", "ibm"]


async def transcribe_audio_with_provider(
    audio_path: str,
    provider: str = "azure"
) -> str:
    """
    Transcribe audio using the specified provider.
    
    Args:
        audio_path: Path to audio file
        provider: "azure" or "ibm"
    
    Returns:
        str: Transcription text
    """
    provider = provider.lower()
    
    if provider == "azure":
        logger.info(f"Using Azure Speech-to-Text for transcription")
        from app.services.transcription import transcribe_audio
        return await transcribe_audio(audio_path)
    
    elif provider == "ibm":
        logger.info(f"Using IBM Watson Speech-to-Text for transcription")
        from app.services.ibm_transcription import transcribe_audio_watson_chunked
        return await transcribe_audio_watson_chunked(audio_path)
    
    else:
        logger.error(f"Unknown transcription provider: {provider}")
        raise ValueError(f"Unknown transcription provider: {provider}. Must be 'azure' or 'ibm'")


async def transcribe_audio_with_provider_metadata(
    audio_path: str,
    provider: str = "azure"
) -> tuple[str, list | None, list | None]:
    """
    Transcribe audio with metadata (timestamps + speaker labels when available).
    Returns (text, timestamps, speaker_labels).
    """
    provider = provider.lower()

    if provider == "azure":
        logger.info("Using Azure Speech-to-Text for transcription with metadata")
        from app.services.transcription import transcribe_audio_with_metadata
        return await transcribe_audio_with_metadata(audio_path)

    if provider == "ibm":
        logger.info("Using IBM Watson Speech-to-Text for transcription with metadata")
        from app.services.ibm_transcription import transcribe_audio_watson_with_metadata
        return await transcribe_audio_watson_with_metadata(audio_path)

    logger.error(f"Unknown transcription provider: {provider}")
    raise ValueError(f"Unknown transcription provider: {provider}. Must be 'azure' or 'ibm'")


def validate_transcription_provider(provider: str) -> bool:
    """
    Validate if the provider is supported.
    
    Args:
        provider: Provider name
    
    Returns:
        bool: True if valid
    """
    return provider.lower() in ["azure", "ibm"]


def get_available_providers() -> list[str]:
    """
    Get list of available transcription providers.
    
    Returns:
        list: Available provider names
    """
    from app.config import get_settings
    settings = get_settings()
    
    providers = []
    
    # Check Azure
    if settings.azure_speech_key and settings.azure_speech_region:
        providers.append("azure")
    
    # Check IBM Watson
    if settings.ibm_watson_speech_api_key and settings.ibm_watson_speech_url:
        providers.append("ibm")
    
    return providers
