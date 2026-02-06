import ffmpeg
import os
from app.config import get_settings

settings = get_settings()


async def extract_audio(video_path: str, video_id: int) -> str:
    """
    Extract audio from video file using ffmpeg.
    Returns path to the extracted audio file (WAV format for Azure Speech).
    """
    import logging
    logger = logging.getLogger(__name__)
    
    audio_dir = os.path.join(settings.upload_dir, "audio")
    os.makedirs(audio_dir, exist_ok=True)
    
    audio_filename = f"audio_{video_id}.wav"
    audio_path = os.path.join(audio_dir, audio_filename)
    
    try:
        logger.info(f"Extracting audio from {video_path}")
        threads = settings.audio_ffmpeg_threads
        if settings.audio_preprocessing_enabled:
            logger.info("Audio preprocessing enabled (single-pass)")
            filter_chain = 'highpass=f=80,lowpass=f=8000,volume=1.0,aresample=16000'
            stream = ffmpeg.input(video_path)
            stream = ffmpeg.output(
                stream,
                audio_path,
                format='wav',
                acodec='pcm_s16le',
                ac=1,  # Mono
                ar='16000',  # 16kHz
                af=filter_chain,
                threads=threads
            )
            ffmpeg.run(stream, overwrite_output=True, capture_stdout=True, capture_stderr=True)
        else:
            logger.info("Audio preprocessing disabled (fast path)")
            stream = ffmpeg.input(video_path)
            stream = ffmpeg.output(
                stream,
                audio_path,
                format='wav',
                acodec='pcm_s16le',
                ac=1,  # Mono
                ar='16000',  # 16kHz
                threads=threads
            )
            ffmpeg.run(stream, overwrite_output=True, capture_stdout=True, capture_stderr=True)
        
        # Verify the audio file was created and get its info
        if not os.path.exists(audio_path):
            raise Exception("Audio file was not created")
        
        file_size = os.path.getsize(audio_path)
        logger.info(f"Audio extracted successfully: {audio_path} ({file_size} bytes)")
        
        # Verify audio format using ffprobe - must match Azure Speech SDK requirements
        if settings.audio_ffprobe_enabled:
            try:
                probe = ffmpeg.probe(audio_path)
                audio_stream = next((stream for stream in probe['streams'] if stream['codec_type'] == 'audio'), None)
                if audio_stream:
                    codec = audio_stream.get('codec_name', '')
                    sample_rate = audio_stream.get('sample_rate', '')
                    channels = audio_stream.get('channels', '')
                    duration = audio_stream.get('duration', 'unknown')
                    
                    logger.info(f"Audio format verified: codec={codec}, "
                              f"sample_rate={sample_rate}, "
                              f"channels={channels}, "
                              f"duration={duration}s")
                    
                    # Validate format matches Azure Speech SDK requirements
                    if codec != 'pcm_s16le':
                        logger.warning(f"Audio codec is {codec}, expected pcm_s16le for Azure Speech")
                    if str(sample_rate) != '16000':
                        logger.warning(f"Sample rate is {sample_rate}, expected 16000 for Azure Speech")
                    if str(channels) != '1':
                        logger.warning(f"Channels is {channels}, expected 1 (mono) for Azure Speech")
                    
                    # Check format container
                    format_name = probe.get('format', {}).get('format_name', '')
                    if 'wav' not in format_name.lower():
                        logger.warning(f"Container format is {format_name}, expected WAV")
                else:
                    logger.warning("Could not find audio stream in probe result")
            except Exception as probe_error:
                logger.warning(f"Could not probe audio file: {probe_error}")
        
        return audio_path
    except ffmpeg.Error as e:
        error_msg = e.stderr.decode() if e.stderr else str(e)
        logger.error(f"FFmpeg error: {error_msg}")
        raise Exception(f"Failed to extract audio: {error_msg}")


def get_audio_duration(audio_path: str) -> float:
    """Get the duration of an audio file in seconds."""
    try:
        probe = ffmpeg.probe(audio_path)
        duration = float(probe['format']['duration'])
        return duration
    except Exception as e:
        raise Exception(f"Failed to get audio duration: {str(e)}")


def verify_audio_has_content(audio_path: str) -> bool:
    """
    Verify that audio file has actual content (not just silence).
    Returns True if audio appears to have content.
    """
    import logging
    logger = logging.getLogger(__name__)
    
    try:
        # Use ffmpeg to detect silence and get audio stats
        # This will help identify if the audio is mostly silent
        probe = ffmpeg.probe(audio_path)
        audio_stream = next((stream for stream in probe['streams'] if stream['codec_type'] == 'audio'), None)
        
        if audio_stream:
            # Check if we can get bitrate (silent files often have very low bitrate)
            bitrate = audio_stream.get('bit_rate')
            if bitrate:
                bitrate_kbps = int(bitrate) / 1000
                logger.info(f"Audio bitrate: {bitrate_kbps:.1f} kbps")
                # Very low bitrate might indicate mostly silence
                if bitrate_kbps < 10:
                    logger.warning(f"Audio bitrate is very low ({bitrate_kbps:.1f} kbps), may be mostly silence")
                    return False
        
        # Basic file size check - very small files might be empty
        file_size = os.path.getsize(audio_path)
        duration = get_audio_duration(audio_path)
        if duration > 0:
            # Rough estimate: 16kHz mono 16-bit = 32000 bytes/second
            expected_min_size = duration * 32000
            if file_size < expected_min_size * 0.1:  # Less than 10% of expected
                logger.warning(f"Audio file size ({file_size} bytes) seems too small for duration ({duration}s)")
                return False
        
        return True
    except Exception as e:
        logger.warning(f"Could not verify audio content: {e}")
        return True  # Assume it's valid if we can't verify


async def split_audio_into_chunks(audio_path: str, video_id: int, chunk_duration: int = 300) -> list[str]:
    """
    Split a large audio file into smaller chunks.
    chunk_duration: duration of each chunk in seconds (default 300 = 5 minutes)
    Returns list of paths to chunk files.
    """
    import logging
    logger = logging.getLogger(__name__)
    
    duration = get_audio_duration(audio_path)
    logger.info(f"Audio duration: {duration} seconds, splitting into {chunk_duration}s chunks")
    
    if duration <= chunk_duration:
        # File is small enough, return as-is
        return [audio_path]
    
    audio_dir = os.path.join(settings.upload_dir, "audio")
    chunk_paths = []
    num_chunks = int(duration / chunk_duration) + (1 if duration % chunk_duration > 0 else 0)
    
    logger.info(f"Splitting audio into {num_chunks} chunks")
    
    for i in range(num_chunks):
        start_time = i * chunk_duration
        chunk_filename = f"audio_{video_id}_chunk_{i}.wav"
        chunk_path = os.path.join(audio_dir, chunk_filename)
        
        try:
            # Extract chunk using ffmpeg with preprocessing
            # Apply same preprocessing filters as main audio extraction
            stream = ffmpeg.input(audio_path, ss=start_time, t=chunk_duration)
            stream = ffmpeg.output(
                stream,
                chunk_path,
                format='wav',
                acodec='pcm_s16le',
                ac=1,
                ar='16000',
                af='highpass=f=80,lowpass=f=8000,compand=attacks=0.3:decays=0.8:points=-90/-90|-60/-60|-40/-30|-30/-20|0/0,volume=1.0,aresample=16000'  # Comprehensive audio preprocessing
            )
            ffmpeg.run(stream, overwrite_output=True, capture_stdout=True, capture_stderr=True)
            
            if os.path.exists(chunk_path):
                # Verify chunk format
                try:
                    chunk_size = os.path.getsize(chunk_path)
                    logger.info(f"Created chunk {i+1}/{num_chunks}: {chunk_path} ({chunk_size} bytes)")
                    
                    # Quick validation - verify it's a valid WAV file
                    if chunk_size < 44:  # WAV header is at least 44 bytes
                        logger.warning(f"Chunk {i+1} is too small to be a valid WAV file")
                    else:
                        # Check WAV header
                        with open(chunk_path, 'rb') as f:
                            header = f.read(12)
                            if header[:4] != b'RIFF' or header[8:12] != b'WAVE':
                                logger.warning(f"Chunk {i+1} does not have valid WAV header")
                except Exception as e:
                    logger.warning(f"Could not validate chunk {i+1}: {e}")
                
                chunk_paths.append(chunk_path)
            else:
                logger.warning(f"Chunk {i+1} was not created")
        except ffmpeg.Error as e:
            error_msg = e.stderr.decode() if e.stderr else str(e)
            logger.error(f"Failed to create chunk {i+1}: {error_msg}")
            # Continue with other chunks
    
    if not chunk_paths:
        raise Exception("Failed to create any audio chunks")
    
    logger.info(f"Successfully created {len(chunk_paths)} audio chunks")
    return chunk_paths


async def split_audio_into_chunks_with_offsets(
    audio_path: str,
    video_id: int,
    chunk_duration: int = 300
) -> list[dict]:
    """
    Split a large audio file into smaller chunks with start-time offsets.
    Returns list of dicts: { path: str, start_time: float }.
    """
    import logging
    logger = logging.getLogger(__name__)

    duration = get_audio_duration(audio_path)
    logger.info(f"Audio duration: {duration} seconds, splitting into {chunk_duration}s chunks with offsets")

    if duration <= chunk_duration:
        return [{"path": audio_path, "start_time": 0.0}]

    audio_dir = os.path.join(settings.upload_dir, "audio")
    chunk_meta = []
    num_chunks = int(duration / chunk_duration) + (1 if duration % chunk_duration > 0 else 0)

    logger.info(f"Splitting audio into {num_chunks} chunks")

    for i in range(num_chunks):
        start_time = i * chunk_duration
        chunk_filename = f"audio_{video_id}_chunk_{i}.wav"
        chunk_path = os.path.join(audio_dir, chunk_filename)

        try:
            stream = ffmpeg.input(audio_path, ss=start_time, t=chunk_duration)
            stream = ffmpeg.output(
                stream,
                chunk_path,
                format='wav',
                acodec='pcm_s16le',
                ac=1,
                ar='16000',
                af='highpass=f=80,lowpass=f=8000,compand=attacks=0.3:decays=0.8:points=-90/-90|-60/-60|-40/-30|-30/-20|0/0,volume=1.0,aresample=16000'
            )
            ffmpeg.run(stream, overwrite_output=True, capture_stdout=True, capture_stderr=True)

            if os.path.exists(chunk_path):
                chunk_size = os.path.getsize(chunk_path)
                logger.info(f"Created chunk {i+1}/{num_chunks}: {chunk_path} ({chunk_size} bytes)")
                chunk_meta.append({"path": chunk_path, "start_time": float(start_time)})
            else:
                logger.warning(f"Chunk {i+1} was not created")
        except ffmpeg.Error as e:
            error_msg = e.stderr.decode() if e.stderr else str(e)
            logger.error(f"Failed to create chunk {i+1}: {error_msg}")

    if not chunk_meta:
        raise Exception("Failed to create any audio chunks")

    logger.info(f"Successfully created {len(chunk_meta)} audio chunks with offsets")
    return chunk_meta

