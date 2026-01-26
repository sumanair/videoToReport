# Video Transcription Chat API - Backend

FastAPI backend for video transcription and chat with Azure OpenAI.

## Features

- Video file upload and processing
- YouTube video URL processing
- Audio extraction using ffmpeg
- Speech-to-text transcription using Azure Real-Time Transcription
- Chat with video transcriptions using Azure OpenAI
- Multi-video support (chat with multiple videos at once)
- Custom AI personas for chat
- Video summarization

## Prerequisites

- Python 3.9+
- ffmpeg installed on your system
- Azure Speech Services account
- Azure OpenAI account

## Installation

1. Create and activate virtual environment:

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Create `.env` file with your credentials:

```env
# Azure OpenAI Configuration
AZURE_OPENAI_API_KEY=your_azure_openai_api_key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT_NAME=your_deployment_name
AZURE_OPENAI_API_VERSION=2024-02-15-preview

# Azure Speech Configuration
AZURE_SPEECH_KEY=your_azure_speech_key
AZURE_SPEECH_REGION=your_azure_region

# Database Configuration
DATABASE_URL=sqlite:///./videos.db

# Upload Configuration
UPLOAD_DIR=./uploads
```

4. Install ffmpeg:

- **macOS**: `brew install ffmpeg`
- **Ubuntu/Debian**: `sudo apt-get install ffmpeg`
- **Windows**: Download from https://ffmpeg.org/download.html

## Running the Server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

## API Documentation

Once running, access the interactive API documentation:

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## API Endpoints

### Videos

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/videos/upload` | Upload video file |
| POST | `/api/videos/youtube` | Process YouTube URL |
| GET | `/api/videos` | List all videos |
| GET | `/api/videos/{id}` | Get video details |
| DELETE | `/api/videos/{id}` | Delete video |

### Chat

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/chat` | Chat with videos |
| POST | `/api/summarize` | Summarize videos |

### Personas

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/personas` | List all personas |
| POST | `/api/personas` | Create persona |
| GET | `/api/personas/{id}` | Get persona |
| PUT | `/api/personas/{id}` | Update persona |
| DELETE | `/api/personas/{id}` | Delete persona |

## Request Examples

### Upload Video

```bash
curl -X POST "http://localhost:8000/api/videos/upload" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@video.mp4"
```

### Process YouTube URL

```bash
curl -X POST "http://localhost:8000/api/videos/youtube" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.youtube.com/watch?v=VIDEO_ID"}'
```

### Chat with Videos

```bash
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "video_ids": [1, 2],
    "message": "What are the main topics discussed?",
    "persona_id": 1,
    "conversation_history": []
  }'
```

### Create Persona

```bash
curl -X POST "http://localhost:8000/api/personas" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Technical Expert",
    "prompt_text": "You are a technical expert. Analyze the video content from a technical perspective and provide detailed technical insights."
  }'
```

### Summarize Videos

```bash
curl -X POST "http://localhost:8000/api/summarize" \
  -H "Content-Type: application/json" \
  -d '{"video_ids": [1, 2]}'
```

## Project Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app initialization
│   ├── config.py            # Configuration settings
│   ├── database.py          # SQLite database setup
│   ├── models.py            # Pydantic models
│   ├── services/
│   │   ├── audio.py         # Audio extraction (ffmpeg)
│   │   ├── youtube.py       # YouTube download (yt-dlp)
│   │   ├── transcription.py # Azure Speech-to-Text
│   │   └── openai_service.py # Azure OpenAI chat
│   ├── routers/
│   │   ├── videos.py        # Video endpoints
│   │   ├── chat.py          # Chat endpoints
│   │   └── personas.py      # Persona endpoints
│   └── schemas/
│       ├── video.py         # Video SQLAlchemy model
│       └── persona.py       # Persona SQLAlchemy model
├── uploads/                 # Video/audio storage
├── requirements.txt
└── README.md
```

## Environment Variables

| Variable | Description |
|----------|-------------|
| `AZURE_OPENAI_API_KEY` | Azure OpenAI API key |
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI endpoint URL |
| `AZURE_OPENAI_DEPLOYMENT_NAME` | Azure OpenAI model deployment name |
| `AZURE_OPENAI_API_VERSION` | Azure OpenAI API version |
| `AZURE_SPEECH_KEY` | Azure Speech Services key |
| `AZURE_SPEECH_REGION` | Azure Speech Services region |
| `DATABASE_URL` | SQLite database URL |
| `UPLOAD_DIR` | Directory for uploaded files |




