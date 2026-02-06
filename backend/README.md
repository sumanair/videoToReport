# Video Transcription Chat API - Backend

FastAPI backend for video transcription and AI-powered chat with video content.

## Features

- **Video file upload and processing**
- **YouTube video URL processing**
- **Block storage video processing** (Azure Blob Storage, IBM Cloud Object Storage, S3)
- **Audio extraction** using ffmpeg
- **Multiple transcription providers**:
  - Azure Speech-to-Text
  - IBM Watson Speech-to-Text
- **Flexible AI chat providers**:
  - Azure OpenAI
  - OpenAI API
  - Ollama (local)
- **Multi-video support** (chat with multiple videos at once)
- **Custom AI personas** for chat
- **Video summarization**
- **Transition-aware reports** (density + screenshots)
- **Automatic file cleanup** (for block storage workflow)

## Quick Start (5 Minutes)

### Prerequisites
- Python 3.9+
- ffmpeg installed
- OpenAI API key OR Azure OpenAI credentials OR Ollama
- Speech provider credentials (Azure Speech or IBM Watson)

### Step-by-Step Setup

**1. Navigate to backend directory:**
```bash
cd backend
```

**2. Create and activate virtual environment:**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

**3. Install dependencies:**
```bash
pip install -r requirements.txt
```

**4. Install ffmpeg (if not already installed):**
- **macOS**: `brew install ffmpeg`
- **Ubuntu/Debian**: `sudo apt-get install ffmpeg`
- **Windows**: Download from https://ffmpeg.org/download.html

**5. Configure your LLM provider:**

Set one of the LLM providers in `.env`:

```bash
# Azure OpenAI
OPENAI_PROVIDER=azure
AZURE_OPENAI_API_KEY=your_key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT_NAME=your_deployment

# or OpenAI
OPENAI_PROVIDER=openai
OPENAI_API_KEY=your_openai_api_key_here

# or Ollama (local)
OPENAI_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b
```

**6. Start the server:**
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8005
```

**7. Test the API:**

Open your browser to http://localhost:8005/docs to see the interactive API documentation.

### What's Included

✅ **IBM Watson + Azure Speech** - Both providers supported  
✅ **IBM COS + Azure Blob + S3** - Block storage supported  
✅ **LLM providers** - Azure OpenAI / OpenAI / Ollama  
✅ **Database** - SQLite configured  
✅ **File uploads** - Temporary storage configured  

## Detailed Configuration

### AI Chat Provider Options

You can use Azure OpenAI, OpenAI API, or local Ollama. Set your provider via `OPENAI_PROVIDER`.

**Option 1: OpenAI API**
```env
OPENAI_PROVIDER=openai
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4o
```

**Option 2: Azure OpenAI**
```env
OPENAI_PROVIDER=azure
AZURE_OPENAI_API_KEY=your_azure_openai_api_key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT_NAME=your_deployment_name
AZURE_OPENAI_API_VERSION=2024-02-15-preview
```

**Option 3: Ollama (Local Models)**
```env
OPENAI_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b
OLLAMA_TIMEOUT_SECONDS=600
# Optional: use a smaller model for key moments extraction
OLLAMA_MOMENTS_MODEL=granite3.3:2b
OLLAMA_MOMENTS_TIMEOUT_SECONDS=600
OLLAMA_MOMENTS_MAX_CHARS=20000
```

### Optional: Skip Storage Uploads (Local-only)

```env
BLOB_UPLOADS_ENABLED=false
```

### Optional: Local Cleanup After Uploads

```env
LOCAL_CLEANUP_ENABLED=true
```

### Transcription Provider Options

**Option 1: IBM Watson Speech-to-Text (Already Configured)**
```env
IBM_WATSON_SPEECH_API_KEY=<your_api_key>
IBM_WATSON_SPEECH_URL=https://api.<region>.speech-to-text.watson.cloud.ibm.com/instances/<instance_id>
```

**Option 2: Azure Speech-to-Text**
```env
AZURE_SPEECH_KEY=your_azure_speech_key
AZURE_SPEECH_REGION=your_azure_region
```

**Azure Batch Diarization (optional)**
```env
AZURE_SPEECH_BATCH_ENDPOINT=https://eastus.api.cognitive.microsoft.com/speechtotext/v3.1
AZURE_SPEECH_BATCH_LOCALE=en-US
AZURE_SPEECH_BATCH_POLL_SECONDS=10
AZURE_SPEECH_BATCH_DIARIZATION_ENABLED=true
```

**Default Provider (optional)**
```env
TRANSCRIPTION_PROVIDER_DEFAULT=azure  # or "ibm"
```

### Block Storage Configuration (Provider-based)

Storage uploads are routed by `STORAGE_PROVIDER`:
```env
STORAGE_PROVIDER=ibm
IBM_COS_ENDPOINT=https://s3.us.cloud-object-storage.appdomain.cloud
IBM_COS_ACCESS_KEY=<your_access_key>
IBM_COS_SECRET_KEY=<your_secret_key>
IBM_COS_BUCKET_NAME=<your_bucket>
```

### Azure Blob SAS Links (Private Storage Accounts)

If public access is disabled, return time‑limited SAS URLs:
```env
AZURE_BLOB_SAS_ENABLED=true
AZURE_BLOB_SAS_TTL_HOURS=24
```

### Audio Extraction Performance

```env
AUDIO_PREPROCESSING_ENABLED=false
AUDIO_FFMPEG_THREADS=0
AUDIO_FFPROBE_ENABLED=true
```

## Running the Server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8005
```

The API will be available at `http://localhost:8005`

## API Documentation

Once running, access the interactive API documentation:

- Swagger UI: http://localhost:8005/docs
- ReDoc: http://localhost:8005/redoc

## API Endpoints

### Videos

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/videos/upload` | Upload video file |
| POST | `/api/videos/youtube` | Process YouTube URL |
| POST | `/api/videos/block-storage` | **NEW**: Process video from block storage URL |
| GET | `/api/videos` | List all videos |
| GET | `/api/videos/{id}` | Get video details |
| GET | `/api/videos/{id}/transcript` | Get transcript text |
| POST | `/api/videos/{id}/moments` | Generate key moments with timestamps |
| POST | `/api/videos/{id}/moments/screenshots` | Generate local screenshots for key moments |
| POST | `/api/videos/{id}/transitions` | Generate transitional points (density aware) |
| POST | `/api/videos/{id}/transitions/screenshots` | Generate screenshots for transition points |
| GET | `/api/videos/{id}/report` | Generate markdown report (moments + screenshots) |
| POST | `/api/videos/{id}/report/save` | Save report (markdown + HTML) |
| GET | `/api/videos/{id}/report/saved` | Get saved report metadata |
| GET | `/api/videos/{id}/report/saved/html` | Download saved report HTML |
| DELETE | `/api/videos/{id}` | Delete video |
| DELETE | `/api/videos/clear/all` | Delete all videos (local files + DB) |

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
| POST | `/api/personas/seed` | Seed starter personas |
| GET | `/api/personas/seed/status` | Starter persona status |
| GET | `/api/personas/{id}` | Get persona |
| PUT | `/api/personas/{id}` | Update persona |
| DELETE | `/api/personas/{id}` | Delete persona |

## Request Examples

### Upload Video

```bash
curl -X POST "http://localhost:8005/api/videos/upload" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@video.mp4"
```

### Process YouTube URL

```bash
curl -X POST "http://localhost:8005/api/videos/youtube" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.youtube.com/watch?v=VIDEO_ID"}'
```

### Chat with Videos

```bash
curl -X POST "http://localhost:8005/api/chat" \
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
curl -X POST "http://localhost:8005/api/personas" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Technical Expert",
    "prompt_text": "You are a technical expert. Analyze the video content from a technical perspective and provide detailed technical insights."
  }'
```

### Summarize Videos

```bash
curl -X POST "http://localhost:8005/api/summarize" \
  -H "Content-Type: application/json" \
  -d '{"video_ids": [1, 2], "detail": "medium"}'
```

### Process Block Storage Video (NEW)

```bash
curl -X POST "http://localhost:8005/api/videos/block-storage" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://your-storage.blob.core.windows.net/videos/meeting.mp4",
    "title": "Team Meeting",
    "transcription_provider": "ibm"
  }'
```

## Project Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app initialization
│   ├── config.py                  # Configuration settings
│   ├── database.py                # SQLite database setup
│   ├── models.py                  # Pydantic models
│   ├── services/
│   │   ├── audio.py               # Audio extraction (ffmpeg)
│   │   ├── youtube.py             # YouTube download (yt-dlp)
│   │   ├── transcription.py       # Azure Speech-to-Text
│   │   ├── ibm_transcription.py   # NEW: IBM Watson Speech-to-Text
│   │   ├── transcription_router.py # NEW: Provider routing
│   │   ├── block_storage.py       # NEW: Block storage operations
│   │   └── openai_service.py      # Azure OpenAI chat
│   ├── routers/
│   │   ├── videos.py              # Video endpoints
│   │   ├── chat.py                # Chat endpoints
│   │   └── personas.py            # Persona endpoints
│   └── schemas/
│       ├── video.py               # Video SQLAlchemy model
│       └── persona.py             # Persona SQLAlchemy model
├── uploads/                       # Temporary file storage
├── requirements.txt
├── .env.example                   # Environment variable template
├── README.md
├── ENHANCEMENTS.md                # NEW: Enhancement documentation
├── BLOCK_STORAGE_INTEGRATION.md  # NEW: Block storage guide
└── TRANSCRIPTION_PROVIDERS.md    # NEW: Provider selection guide
```

## Environment Variables Reference

### Required Configuration

| Variable | Description |
|----------|-------------|
| `OPENAI_PROVIDER` | AI provider: "azure", "openai", or "ollama" |
| `OPENAI_API_KEY` | OpenAI API key (if using OpenAI) |
| `OPENAI_MODEL` | OpenAI model name (if using OpenAI) |
| `DATABASE_URL` | Database URL |
| `UPLOAD_DIR` | Directory for temporary files |

### Transcription Providers (at least one required)

| Variable | Description |
|----------|-------------|
| `IBM_WATSON_SPEECH_API_KEY` | IBM Watson Speech-to-Text API key |
| `IBM_WATSON_SPEECH_URL` | IBM Watson Speech-to-Text service URL |
| `AZURE_SPEECH_KEY` | Azure Speech Services key |
| `AZURE_SPEECH_REGION` | Azure Speech Services region |

### Block Storage

| Variable | Description |
|----------|-------------|
| `STORAGE_PROVIDER` | Storage provider: "azure", "ibm", or "s3" |
| `IBM_COS_ENDPOINT` | IBM Cloud Object Storage endpoint |
| `IBM_COS_ACCESS_KEY` | IBM COS HMAC access key |
| `IBM_COS_SECRET_KEY` | IBM COS HMAC secret key |
| `IBM_COS_BUCKET_NAME` | IBM COS bucket name |

### Optional: Azure OpenAI

| Variable | Description |
|----------|-------------|
| `AZURE_OPENAI_API_KEY` | Azure OpenAI API key |
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI endpoint URL |
| `AZURE_OPENAI_DEPLOYMENT_NAME` | Azure OpenAI model deployment name |
| `AZURE_OPENAI_API_VERSION` | Azure OpenAI API version |

### Optional: Azure Services

| Variable | Description |
|----------|-------------|
| `AZURE_STORAGE_CONNECTION_STRING` | Azure Blob Storage connection string |
| `AZURE_STORAGE_CONTAINER_NAME` | Azure Blob Storage container name |

### Optional: Generic S3

| Variable | Description |
|----------|-------------|
| `S3_ENDPOINT_URL` | S3 endpoint (optional, for S3-compatible services) |
| `S3_ACCESS_KEY` | S3 access key |
| `S3_SECRET_KEY` | S3 secret key |
| `S3_BUCKET_NAME` | S3 bucket name |
| `S3_REGION` | S3 region |

## New Features

### Block Storage Integration
Process videos hosted in Azure Blob Storage, IBM Cloud Object Storage, or S3-compatible storage. Perfect for IBM App Studio integration where videos are stored externally.

See [BLOCK_STORAGE_INTEGRATION.md](BLOCK_STORAGE_INTEGRATION.md) for detailed guide.

### Multiple Transcription Providers
Choose between Azure Speech-to-Text or IBM Watson Speech-to-Text on a per-video basis. Users can select their preferred provider when submitting videos.

See [TRANSCRIPTION_PROVIDERS.md](TRANSCRIPTION_PROVIDERS.md) for provider comparison and usage guide.

### IBM Integration Overview
See [IBM_SETUP.md](IBM_SETUP.md) for a combined Watson + COS + Secrets Manager guide.

### Persona Starters
See [persona_starters.md](persona_starters.md) for ready-to-use persona prompts and suggested report settings.

Seed starter personas into the database:
```bash
python backend/scripts/seed_personas.py
```

### Reports (Moments + Transitions)
Generate reports with screenshots and density controls, and save HTML for download.

### Complete Enhancement Documentation
See [ENHANCEMENTS.md](ENHANCEMENTS.md) for comprehensive documentation of all new features, API changes, and integration guides.
