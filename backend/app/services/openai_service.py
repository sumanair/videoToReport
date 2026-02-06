from openai import AzureOpenAI, AsyncAzureOpenAI, OpenAI, AsyncOpenAI
from typing import List, Optional, AsyncGenerator, Union
import aiohttp
import json
from app.config import get_settings
from app.models import ChatMessage
import logging

logger = logging.getLogger(__name__)
settings = get_settings()


def get_openai_client() -> Union[AzureOpenAI, OpenAI]:
    """Get OpenAI client (sync) - Azure or regular OpenAI based on configuration."""
    if settings.openai_provider == "azure":
        return AzureOpenAI(
            api_key=settings.azure_openai_api_key,
            api_version=settings.azure_openai_api_version,
            azure_endpoint=settings.azure_openai_endpoint
        )
    elif settings.openai_provider == "openai":
        client_kwargs = {"api_key": settings.openai_api_key}
        if settings.openai_organization:
            client_kwargs["organization"] = settings.openai_organization
        return OpenAI(**client_kwargs)
    else:
        raise ValueError(f"Unsupported provider for OpenAI client: {settings.openai_provider}")


def get_async_openai_client() -> Union[AsyncAzureOpenAI, AsyncOpenAI]:
    """Get OpenAI async client for streaming - Azure or regular OpenAI based on configuration."""
    if settings.openai_provider == "azure":
        return AsyncAzureOpenAI(
            api_key=settings.azure_openai_api_key,
            api_version=settings.azure_openai_api_version,
            azure_endpoint=settings.azure_openai_endpoint
        )
    elif settings.openai_provider == "openai":
        client_kwargs = {"api_key": settings.openai_api_key}
        if settings.openai_organization:
            client_kwargs["organization"] = settings.openai_organization
        return AsyncOpenAI(**client_kwargs)
    else:
        raise ValueError(f"Unsupported provider for async OpenAI client: {settings.openai_provider}")


def get_model_name() -> str:
    """Get the appropriate model name based on the provider."""
    if settings.openai_provider == "azure":
        return settings.azure_openai_deployment_name
    elif settings.openai_provider == "openai":
        return settings.openai_model
    else:
        return settings.ollama_model


async def _ollama_chat(
    messages: list[dict],
    stream: bool,
    model_override: Optional[str] = None,
    timeout_seconds_override: Optional[int] = None,
    response_format: Optional[str] = None
) -> Union[str, AsyncGenerator[str, None]]:
    url = f"{settings.ollama_base_url.rstrip('/')}/api/chat"
    payload = {
        "model": model_override or settings.ollama_model,
        "messages": messages,
        "stream": stream
    }
    if response_format:
        payload["format"] = response_format

    async def _stream() -> AsyncGenerator[str, None]:
        timeout = aiohttp.ClientTimeout(total=timeout_seconds_override or settings.ollama_timeout_seconds)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(url, json=payload) as response:
                if response.status >= 400:
                    error_text = await response.text()
                    raise Exception(f"Ollama error: HTTP {response.status} - {error_text}")

                async for raw_line in response.content:
                    line = raw_line.decode("utf-8").strip()
                    if not line:
                        continue
                    data = json.loads(line)
                    if data.get("done"):
                        break
                    message = data.get("message") or {}
                    content = message.get("content")
                    if content:
                        yield content

    if stream:
        return _stream()

    timeout = aiohttp.ClientTimeout(total=timeout_seconds_override or settings.ollama_timeout_seconds)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(url, json=payload) as response:
            if response.status >= 400:
                error_text = await response.text()
                raise Exception(f"Ollama error: HTTP {response.status} - {error_text}")
            data = await response.json()
            message = data.get("message") or {}
            return message.get("content", "")


def build_combined_transcription(videos: List[dict]) -> str:
    """
    Combine transcriptions from multiple videos with clear separators.
    Each video dict should have 'title' and 'transcription_text'.
    """
    parts = []
    for i, video in enumerate(videos, 1):
        title = video.get('title') or video.get('filename') or f"Video {i}"
        transcription = video.get('transcription_text', 'No transcription available.')
        parts.append(f"[Video: {title}]\n{transcription}")
    
    return "\n\n".join(parts)


def build_system_message(
    combined_transcription: str,
    persona_prompt: Optional[str] = None
) -> str:
    """Build the system message with optional persona prompt."""
    base_message = f"""You are analyzing the following video transcriptions:

{combined_transcription}

Answer questions based on the content of these video transcriptions. Be helpful, accurate, and cite specific parts of the transcriptions when relevant.

IMPORTANT: Format your responses using Markdown. Use:
- **Bold** for emphasis
- Bullet points (- or *) for lists
- Numbered lists (1., 2., etc.) for ordered items
- Headers (##) for main sections
- Line breaks between paragraphs

Make your responses well-structured and easy to read."""
    
    if persona_prompt:
        return f"""{persona_prompt}

{base_message}"""
    
    return base_message


async def chat_with_videos(
    videos: List[dict],
    message: str,
    conversation_history: List[ChatMessage] = None,
    persona_prompt: Optional[str] = None
) -> str:
    """
    Chat with video transcriptions using Azure OpenAI.
    """
    if settings.openai_provider == "ollama":
        client = None
    else:
        client = get_openai_client()
    
    # Build combined transcription
    combined_transcription = build_combined_transcription(videos)
    
    # Build system message
    system_message = build_system_message(combined_transcription, persona_prompt)
    
    # Build messages array
    messages = [{"role": "system", "content": system_message}]
    
    # Add conversation history
    if conversation_history:
        for msg in conversation_history:
            messages.append({"role": msg.role, "content": msg.content})
    
    # Add current user message
    messages.append({"role": "user", "content": message})
    
    try:
        if settings.openai_provider == "ollama":
            return await _ollama_chat(messages, stream=False)

        response = client.chat.completions.create(
            model=get_model_name(),
            messages=messages,
            temperature=0.7,
            max_tokens=2000
        )
        
        return response.choices[0].message.content
    except Exception as e:
        provider_name = "Azure OpenAI" if settings.openai_provider == "azure" else ("OpenAI" if settings.openai_provider == "openai" else "Ollama")
        raise Exception(f"{provider_name} error: {str(e)}")


async def summarize_videos(
    videos: List[dict],
    persona_prompt: Optional[str] = None,
    detail: str | None = None
) -> str:
    """
    Generate a summary of video transcriptions using Azure OpenAI.
    """
    if settings.openai_provider == "ollama":
        client = None
    else:
        client = get_openai_client()
    
    # Build combined transcription
    combined_transcription = build_combined_transcription(videos)
    
    # Build summarization prompt
    detail = (detail or "medium").lower()
    if detail == "low":
        user_instruction = "Provide a very short summary (2-3 sentences)."
    elif detail == "high":
        user_instruction = "Provide a detailed summary with multiple sections and bullets."
    else:
        user_instruction = "Provide a clear, concise, and comprehensive summary."

    system_message = """You are an expert at summarizing video content. 
Provide a clear, concise, and comprehensive summary of the video transcriptions provided.

IMPORTANT: Format your responses using Markdown. Use:
- **Bold** for emphasis
- Bullet points (- or *) for lists
- Numbered lists (1., 2., etc.) for ordered items
- Headers (##) for main sections
- Line breaks between paragraphs

Make your responses well-structured and easy to read."""
    
    if persona_prompt:
        system_message = f"{persona_prompt}\n\n{system_message}"
    
    user_message = f"""Please summarize the following video transcription(s):

{combined_transcription}

Provide:
1. A brief overview (2-3 sentences)
2. Key points discussed
3. Main takeaways or conclusions

{user_instruction}

Format your response using Markdown with proper headers, bullet points, and structure."""
    
    try:
        if settings.openai_provider == "ollama":
            return await _ollama_chat(
                [
                    {"role": "system", "content": system_message},
                    {"role": "user", "content": user_message}
                ],
                stream=False
            )

        response = client.chat.completions.create(
            model=get_model_name(),
            messages=[
                {"role": "system", "content": system_message},
                {"role": "user", "content": user_message}
            ],
            temperature=0.5,
            max_tokens=1500
        )
        
        return response.choices[0].message.content
    except Exception as e:
        provider_name = "Azure OpenAI" if settings.openai_provider == "azure" else ("OpenAI" if settings.openai_provider == "openai" else "Ollama")
        raise Exception(f"{provider_name} error: {str(e)}")


async def chat_with_videos_stream(
    videos: List[dict],
    message: str,
    conversation_history: List[ChatMessage] = None,
    persona_prompt: Optional[str] = None
) -> AsyncGenerator[str, None]:
    """
    Stream chat with video transcriptions using Azure OpenAI.
    Yields chunks of the response as they are generated.
    """
    if settings.openai_provider == "ollama":
        client = None
    else:
        client = get_async_openai_client()
    
    # Build combined transcription
    combined_transcription = build_combined_transcription(videos)
    
    # Build system message
    system_message = build_system_message(combined_transcription, persona_prompt)
    
    # Build messages array
    messages = [{"role": "system", "content": system_message}]
    
    # Add conversation history
    if conversation_history:
        for msg in conversation_history:
            messages.append({"role": msg.role, "content": msg.content})
    
    # Add current user message
    messages.append({"role": "user", "content": message})
    
    try:
        if settings.openai_provider == "ollama":
            stream = await _ollama_chat(messages, stream=True)
            async for chunk in stream:
                yield chunk
            return

        logger.info("Starting streaming chat response...")
        response = await client.chat.completions.create(
            model=get_model_name(),
            messages=messages,
            temperature=0.7,
            max_tokens=2000,
            stream=True
        )
        
        chunk_count = 0
        total_length = 0
        async for chunk in response:
            if chunk.choices and len(chunk.choices) > 0:
                delta = chunk.choices[0].delta
                if delta.content:
                    chunk_count += 1
                    total_length += len(delta.content)
                    if chunk_count % 10 == 0:  # Log every 10 chunks
                        logger.info(f"Streaming progress: {chunk_count} chunks, {total_length} chars")
                    yield delta.content
        
        logger.info(f"Streaming chat complete: {chunk_count} chunks, {total_length} total chars")
                    
    except Exception as e:
        logger.error(f"Streaming error: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        provider_name = "Azure OpenAI" if settings.openai_provider == "azure" else ("OpenAI" if settings.openai_provider == "openai" else "Ollama")
        raise Exception(f"{provider_name} error: {str(e)}")


async def summarize_videos_stream(
    videos: List[dict],
    persona_prompt: Optional[str] = None
) -> AsyncGenerator[str, None]:
    """
    Stream summary generation of video transcriptions using Azure OpenAI.
    Yields chunks of the response as they are generated.
    """
    if settings.openai_provider == "ollama":
        client = None
    else:
        client = get_async_openai_client()
    
    # Build combined transcription
    combined_transcription = build_combined_transcription(videos)
    
    # Build summarization prompt
    system_message = """You are an expert at summarizing video content. 
Provide a clear, concise, and comprehensive summary of the video transcriptions provided.

IMPORTANT: Format your responses using Markdown. Use:
- **Bold** for emphasis
- Bullet points (- or *) for lists
- Numbered lists (1., 2., etc.) for ordered items
- Headers (##) for main sections
- Line breaks between paragraphs

Make your responses well-structured and easy to read."""
    
    if persona_prompt:
        system_message = f"{persona_prompt}\n\n{system_message}"
    
    user_message = f"""Please summarize the following video transcription(s):

{combined_transcription}

Provide:
1. A brief overview (2-3 sentences)
2. Key points discussed
3. Main takeaways or conclusions

Be concise but thorough. Format your response using Markdown with proper headers, bullet points, and structure."""
    
    try:
        if settings.openai_provider == "ollama":
            stream = await _ollama_chat(
                [
                    {"role": "system", "content": system_message},
                    {"role": "user", "content": user_message}
                ],
                stream=True
            )
            async for chunk in stream:
                yield chunk
            return

        logger.info("Starting streaming summary response...")
        response = await client.chat.completions.create(
            model=get_model_name(),
            messages=[
                {"role": "system", "content": system_message},
                {"role": "user", "content": user_message}
            ],
            temperature=0.5,
            max_tokens=1500,
            stream=True
        )
        
        chunk_count = 0
        total_length = 0
        async for chunk in response:
            if chunk.choices and len(chunk.choices) > 0:
                delta = chunk.choices[0].delta
                if delta.content:
                    chunk_count += 1
                    total_length += len(delta.content)
                    if chunk_count % 10 == 0:  # Log every 10 chunks
                        logger.info(f"Streaming summary progress: {chunk_count} chunks, {total_length} chars")
                    yield delta.content
        
        logger.info(f"Streaming summary complete: {chunk_count} chunks, {total_length} total chars")
                    
    except Exception as e:
        logger.error(f"Streaming error: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        provider_name = "Azure OpenAI" if settings.openai_provider == "azure" else ("OpenAI" if settings.openai_provider == "openai" else "Ollama")
        raise Exception(f"{provider_name} error: {str(e)}")


def _parse_json_loose(text: str) -> object:
    """
    Parse JSON from a string that may include extra text.
    """
    if not text:
        return []
    try:
        return json.loads(text)
    except Exception:
        pass

    # Try to find first JSON array or object
    start = text.find("[")
    end = text.rfind("]")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(text[start:end + 1])
        except Exception:
            pass

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(text[start:end + 1])
        except Exception:
            pass

    return []


async def extract_key_moments_from_timecoded_transcript(
    timecoded_transcript: str,
    count: int = 5
) -> list[dict]:
    """
    Use the configured LLM to extract key moments with timestamps.
    Expects timecoded transcript lines in the form:
    [start-end] (speaker X) text...
    """
    system_message = """You extract key moments from timecoded transcripts.
Return ONLY valid JSON: an array of objects with fields:
- title (short label)
- summary (1-2 sentences)
- start_time (number, seconds)
- end_time (number, seconds)
- confidence (0-1)

Use ONLY timestamps present in the transcript. Do not invent times."""

    # Safety: limit input size for local models to avoid timeouts
    max_chars = settings.ollama_moments_max_chars
    if len(timecoded_transcript) > max_chars:
        timecoded_transcript = timecoded_transcript[:max_chars]

    user_message = f"""From the following timecoded transcript, return the top {count} key moments.

Transcript:
{timecoded_transcript}
"""

    messages = [
        {"role": "system", "content": system_message},
        {"role": "user", "content": user_message},
    ]

    try:
        if settings.openai_provider == "ollama":
            response_text = await _ollama_chat(
                messages,
                stream=False,
                model_override=settings.ollama_moments_model or None,
                timeout_seconds_override=settings.ollama_moments_timeout_seconds,
                response_format="json"
            )
            moments = _parse_json_loose(response_text)
            return moments if isinstance(moments, list) else []

        client = get_openai_client()
        response = client.chat.completions.create(
            model=get_model_name(),
            messages=messages,
            temperature=0.2,
            max_tokens=1200
        )
        content = response.choices[0].message.content
        moments = _parse_json_loose(content)
        return moments if isinstance(moments, list) else []
    except Exception as e:
        provider_name = "Azure OpenAI" if settings.openai_provider == "azure" else ("OpenAI" if settings.openai_provider == "openai" else "Ollama")
        raise Exception(f"{provider_name} error: {str(e)}")


async def extract_transition_points_from_timecoded_transcript(
    timecoded_transcript: str,
    density: str = "medium",
    count: int | None = None
) -> list[dict]:
    """
    Use the configured LLM to extract transitional points with timestamps.
    density: low | medium | high
    """
    density = (density or "medium").lower()
    if count is None:
        count = 5 if density == "low" else 10 if density == "medium" else 20

    summary_hint = "Write brief summaries." if density == "low" else "Write concise summaries." if density == "medium" else "Write more detailed summaries."
    system_message = f"""You identify transitional points in a timecoded transcript.
Return ONLY valid JSON: an array of objects with fields:
- title (short label)
- summary (1-2 sentences)
- start_time (number, seconds)
- end_time (number, seconds)
- confidence (0-1)

A "transition" means topic/segment shift, speaker change of significance, or phase change.
Use ONLY timestamps present in the transcript. Do not invent times.
{summary_hint}
"""

    max_chars = settings.ollama_moments_max_chars
    if len(timecoded_transcript) > max_chars:
        timecoded_transcript = timecoded_transcript[:max_chars]

    user_message = f"""From the following timecoded transcript, return the top {count} transitional points.

Transcript:
{timecoded_transcript}
"""

    messages = [
        {"role": "system", "content": system_message},
        {"role": "user", "content": user_message},
    ]

    try:
        if settings.openai_provider == "ollama":
            response_text = await _ollama_chat(
                messages,
                stream=False,
                model_override=settings.ollama_moments_model or None,
                timeout_seconds_override=settings.ollama_moments_timeout_seconds,
                response_format="json"
            )
            moments = _parse_json_loose(response_text)
            return moments if isinstance(moments, list) else []

        client = get_openai_client()
        response = client.chat.completions.create(
            model=get_model_name(),
            messages=messages,
            max_tokens=1200
        )
        content = response.choices[0].message.content
        moments = _parse_json_loose(content)
        return moments if isinstance(moments, list) else []
    except Exception as e:
        provider_name = "Azure OpenAI" if settings.openai_provider == "azure" else ("OpenAI" if settings.openai_provider == "openai" else "Ollama")
        raise Exception(f"{provider_name} error: {str(e)}")
