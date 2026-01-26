from pydantic_settings import BaseSettings
from functools import lru_cache
import os


class Settings(BaseSettings):
    # Azure OpenAI Configuration
    azure_openai_api_key: str = ""
    azure_openai_endpoint: str = ""
    azure_openai_deployment_name: str = ""
    azure_openai_api_version: str = "2024-02-15-preview"

    # Azure Speech Configuration
    azure_speech_key: str = ""
    azure_speech_region: str = ""

    # Database Configuration
    database_url: str = "sqlite:///./videos.db"

    # Upload Configuration
    upload_dir: str = "./uploads"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


def ensure_upload_dir():
    settings = get_settings()
    os.makedirs(settings.upload_dir, exist_ok=True)
    os.makedirs(os.path.join(settings.upload_dir, "videos"), exist_ok=True)
    os.makedirs(os.path.join(settings.upload_dir, "audio"), exist_ok=True)




