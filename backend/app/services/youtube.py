import yt_dlp
import os
import logging
import time
from app.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


async def download_youtube_video(url: str, video_id: int, max_retries: int = 3) -> dict:
    """
    Download video from YouTube URL.
    Returns dict with file_path and title.
    """
    logger.info(f"Starting YouTube download for video_id={video_id}, url={url}")
    
    video_dir = os.path.join(settings.upload_dir, "videos")
    os.makedirs(video_dir, exist_ok=True)
    
    output_template = os.path.join(video_dir, f"youtube_{video_id}.%(ext)s")
    
    ydl_opts = {
        'format': 'bestaudio/best',  # Get best audio quality
        'outtmpl': output_template,
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'wav',
            'preferredquality': '192',
        }],
        'postprocessor_args': [
            '-ar', '16000',  # 16kHz sample rate for Azure Speech
            '-ac', '1',      # Mono channel
        ],
        'quiet': False,  # Show output for debugging
        'no_warnings': False,
        'verbose': True,
        'retries': 5,
        'fragment_retries': 5,
        'socket_timeout': 30,
        'http_chunk_size': 10485760,  # 10MB chunks
    }
    
    last_error = None
    for attempt in range(max_retries):
        try:
            logger.info(f"Download attempt {attempt + 1}/{max_retries}")
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                logger.info("Extracting video info...")
                info = ydl.extract_info(url, download=True)
                title = info.get('title', 'Unknown Title')
                duration = info.get('duration', 0)
                
                logger.info(f"Download complete: title='{title}', duration={duration}s")
                
                # The output file will be wav due to postprocessor
                audio_path = os.path.join(video_dir, f"youtube_{video_id}.wav")
                
                # Verify file exists
                if not os.path.exists(audio_path):
                    raise Exception(f"Audio file not created at {audio_path}")
                
                file_size = os.path.getsize(audio_path)
                logger.info(f"Audio file created: {audio_path}, size={file_size} bytes")
                
                return {
                    'audio_path': audio_path,
                    'title': title,
                    'duration': duration,
                    'uploader': info.get('uploader', 'Unknown'),
                }
                
        except Exception as e:
            last_error = e
            logger.error(f"Attempt {attempt + 1} failed: {str(e)}")
            if attempt < max_retries - 1:
                wait_time = (attempt + 1) * 5  # Exponential backoff
                logger.info(f"Waiting {wait_time}s before retry...")
                time.sleep(wait_time)
    
    logger.error(f"All {max_retries} download attempts failed")
    raise Exception(f"Failed to download YouTube video: {str(last_error)}")


def validate_youtube_url(url: str) -> bool:
    """Validate if the URL is a valid YouTube URL."""
    youtube_patterns = [
        'youtube.com/watch',
        'youtu.be/',
        'youtube.com/shorts/',
        'youtube.com/v/',
        'youtube.com/embed/',
    ]
    return any(pattern in url for pattern in youtube_patterns)


