# Video Transcription Chat POC

A proof-of-concept application for video transcription and AI-powered chat.

## Overview

This application allows you to:
- Upload video files or provide YouTube URLs
- Automatically transcribe video audio using Azure Real-Time Transcription
- Chat with video transcriptions using Azure OpenAI
- Select multiple videos to chat with simultaneously
- Create custom AI personas to customize chat behavior
- Generate summaries of video content

## Architecture

- **Backend**: FastAPI (Python) - REST API for video processing, transcription, and chat
- **Frontend**: React (Lovable) - User interface for video management and chat
- **Database**: SQLite - Stores video metadata and personas
- **Azure Services**:
  - Azure Speech-to-Text for transcription
  - Azure OpenAI for chat and summarization

## Getting Started

### Backend Setup

See [backend/README.md](backend/README.md) for detailed setup instructions.

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
# Copy env.example to .env and fill in your Azure credentials
cp env.example .env
# Edit .env with your Azure credentials
uvicorn app.main:app --reload --host 0.0.0.0 --port 8005
```

### Frontend Setup

```bash
cd Frontend
npm install
npm run dev
```

The frontend will run on `http://localhost:5173` (or similar) and connects to the backend API at `http://localhost:8005`.

## API Endpoints

### Videos
- `POST /api/videos/upload` - Upload video file
- `POST /api/videos/youtube` - Process YouTube URL
- `GET /api/videos` - List all videos
- `GET /api/videos/{id}` - Get video details
- `DELETE /api/videos/{id}` - Delete video

### Chat
- `POST /api/chat` - Chat with videos (supports multiple videos and personas)
- `POST /api/summarize` - Summarize videos

### Personas
- `GET /api/personas` - List personas
- `POST /api/personas` - Create persona
- `PUT /api/personas/{id}` - Update persona
- `DELETE /api/personas/{id}` - Delete persona

## Requirements

- Python 3.9+
- ffmpeg
- Azure Speech Services account
- Azure OpenAI account