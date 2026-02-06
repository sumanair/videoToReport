from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache
import os


class Settings(BaseSettings):
    # OpenAI Provider Configuration
    openai_provider: str = "azure"  # Options: "azure", "openai", "ollama"
    
    # Azure OpenAI Configuration
    azure_openai_api_key: str = ""
    azure_openai_endpoint: str = ""
    azure_openai_deployment_name: str = ""
    azure_openai_api_version: str = "2024-02-15-preview"
    
    # OpenAI Configuration (for regular OpenAI API)
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"  # or gpt-3.5-turbo, gpt-4, etc.
    openai_organization: str = ""  # Optional

    # Ollama Configuration (for local models)
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"
    ollama_timeout_seconds: int = 600
    # Ollama override for key moments extraction
    ollama_moments_model: str = ""
    ollama_moments_timeout_seconds: int = 600
    ollama_moments_max_chars: int = 20000

    # Azure Speech Configuration
    azure_speech_key: str = ""
    azure_speech_region: str = ""
    azure_speech_batch_endpoint: str = ""
    azure_speech_batch_locale: str = "en-US"
    azure_speech_batch_poll_seconds: int = 10
    azure_speech_batch_diarization_enabled: bool = False

    # IBM Watson Speech-to-Text Configuration (Optional)
    ibm_watson_speech_api_key: str = ""
    ibm_watson_speech_url: str = ""

    # Default transcription provider
    transcription_provider_default: str = "azure"  # "azure" or "ibm"

    # Database Configuration
    database_url: str = "sqlite:///./videos.db"

    # Upload Configuration
    upload_dir: str = "./uploads"
    audio_preprocessing_enabled: bool = Field(False, env="AUDIO_PREPROCESSING_ENABLED")
    audio_ffmpeg_threads: int = Field(0, env="AUDIO_FFMPEG_THREADS")
    audio_ffprobe_enabled: bool = Field(True, env="AUDIO_FFPROBE_ENABLED")

    # Block Storage Configuration
    storage_provider: str = "azure"  # Options: "azure", "ibm", "s3"
    blob_uploads_enabled: bool = Field(True, env=["BLOB_UPLOADS_ENABLED", "COS_UPLOADS_ENABLED"])
    # Toggle storage uploads for direct file uploads
    local_cleanup_enabled: bool = Field(True, env="LOCAL_CLEANUP_ENABLED")
    # Delete local working files after successful uploads
    
    # Azure Blob Storage
    azure_storage_connection_string: str = ""
    azure_storage_container_name: str = ""
    azure_blob_sas_enabled: bool = Field(True, env="AZURE_BLOB_SAS_ENABLED")
    azure_blob_sas_ttl_hours: int = Field(24, env="AZURE_BLOB_SAS_TTL_HOURS")

    # API auth (optional)
    auth_enabled: bool = Field(False, env="S2T_AUTH_ENABLED")
    bearer_token: str = Field("", env="S2T_BEARER_TOKEN")
    
    # IBM Cloud Object Storage (S3-compatible)
    ibm_cos_endpoint: str = ""
    ibm_cos_access_key: str = ""
    ibm_cos_secret_key: str = ""
    ibm_cos_bucket_name: str = ""
    
    # Generic S3 Configuration
    s3_endpoint_url: str = ""  # Optional, for S3-compatible services
    s3_access_key: str = ""
    s3_secret_key: str = ""
    s3_bucket_name: str = ""
    s3_region: str = "us-east-1"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


def ensure_upload_dir():
    settings = get_settings()
    os.makedirs(settings.upload_dir, exist_ok=True)
    os.makedirs(os.path.join(settings.upload_dir, "videos"), exist_ok=True)
    os.makedirs(os.path.join(settings.upload_dir, "audio"), exist_ok=True)
