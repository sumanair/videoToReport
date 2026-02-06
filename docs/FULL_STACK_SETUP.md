# Full Stack Setup Guide - VideoReport Video Transcription POC

Complete guide to run backend + frontend with current features.

## 🚀 Quick Start (10 Minutes)

### Prerequisites
- Python 3.9+
- Node.js 18+
- ffmpeg installed
- LLM provider credentials (Azure OpenAI, OpenAI, or Ollama)

### Step 1: Backend Setup (5 minutes)

```bash
# Navigate to backend
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install ffmpeg (if not installed)
# macOS: brew install ffmpeg
# Ubuntu: sudo apt-get install ffmpeg
# Windows: Download from https://ffmpeg.org/download.html

# Add your LLM provider config to .env (choose one)
# OpenAI:
# OPENAI_PROVIDER=openai
# OPENAI_API_KEY=your_actual_key_here
#
# Azure OpenAI:
# OPENAI_PROVIDER=azure
# AZURE_OPENAI_API_KEY=...
# AZURE_OPENAI_ENDPOINT=...
# AZURE_OPENAI_DEPLOYMENT_NAME=...
# AZURE_OPENAI_API_VERSION=2024-02-15-preview
#
# Ollama (local):
# OPENAI_PROVIDER=ollama
# OLLAMA_BASE_URL=http://localhost:11434
# OLLAMA_MODEL=llama3.1:8b

# Start backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8005
```

Backend will be running at: http://localhost:8005

### Step 2: Frontend Setup (5 minutes)

Open a new terminal:

```bash
# Navigate to frontend
cd Frontend

# Install dependencies
npm install

# Start frontend
npm run dev
```

Frontend will be running at: http://localhost:8080

### Step 3: Test It Out

1. Open http://localhost:8080 in your browser
2. Upload a video or paste a YouTube URL
3. Wait for transcription to complete
4. Select the video and start chatting!

## ✨ What's Included

### Backend Enhancements

1. **LLM Provider Support (Azure, OpenAI, Ollama)**
   - Switch between Azure OpenAI, OpenAI, or Ollama
   - Set via `OPENAI_PROVIDER` in `backend/.env`

2. **Multiple Transcription Providers**
   - IBM Watson Speech-to-Text
   - Azure Speech-to-Text
   - User-selectable per video

3. **Block Storage Integration**
   - Download videos from IBM COS, Azure Blob, or S3
   - Process and transcribe
   - Upload results back to storage
   - Automatic cleanup

4. **Provider Routing**
   - Intelligent routing between transcription providers
   - Per-request provider selection
   - Fallback support

### Frontend Enhancements

1. **Transcription Provider Selector**
   - Choose IBM Watson or Azure Speech per video
   - Available in all upload methods
   - Defaults to IBM Watson

2. **Block Storage URL Input**
   - New input component for block storage URLs
   - Supports Azure Blob Storage, IBM COS, S3
   - Optional title field
   - Provider selection

3. **Enhanced Video Upload**
   - Provider selector added
   - Progress tracking
   - Better error handling

4. **Enhanced YouTube Input**
   - Provider selector added
   - URL validation
   - Success/error feedback

## 📋 Configuration Status

### ✅ Included

**Backend (`backend/.env`):**
- ✅ IBM Watson + Azure Speech support
- ✅ IBM COS + Azure Blob + S3 support
- ✅ Azure OpenAI / OpenAI / Ollama support
- ✅ Database (SQLite)
- ✅ File uploads

**Frontend (`Frontend/.env`):**
- ✅ Backend API URL (http://localhost:8005)
- ✅ Optional `VITE_BLOB_UPLOADS_ENABLED=false` for local-only

### ⚠️ Needs Your Input

**Backend:**
- LLM provider config (Azure OpenAI, OpenAI, or Ollama)

**Optional:**
- Azure OpenAI credentials (if using Azure)
- Azure Speech credentials (if using Azure transcription)

## 🎯 Features Available

### Video Processing
- ✅ File upload (drag & drop or browse)
- ✅ YouTube URL processing
- ✅ Block storage URL processing (NEW)
- ✅ Real-time status tracking
- ✅ Provider selection (NEW)

### Transcription
- ✅ IBM Watson Speech-to-Text
- ✅ Azure Speech-to-Text
- ✅ Automatic audio extraction
- ✅ Progress tracking
- ✅ Timestamps + speaker labels (IBM Watson)

### Alignment & Key Moments
- ✅ Generate timestamped key moments via LLM
- ✅ Uses word timestamps + speaker labels
- ✅ Generate local screenshots from key moments
- ✅ Generate markdown report with summaries + screenshots
- ✅ Save reports (markdown + HTML)
- ✅ Report density + text detail controls

### Chat & AI
- ✅ Azure OpenAI / OpenAI / Ollama
- ✅ Multi-video chat
- ✅ Streaming responses
- ✅ Custom personas
- ✅ Markdown formatting

### Storage
- ✅ IBM Cloud Object Storage
- ✅ Azure Blob Storage
- ✅ S3-compatible storage
- ✅ Automatic file cleanup
- ✅ COS uploads can be disabled (local-only)

## ⚙️ Local-only Mode (Skip Block Storage)

Set in `backend/.env`:
```
BLOB_UPLOADS_ENABLED=false
LOCAL_CLEANUP_ENABLED=true
```

Set in `Frontend/.env` (to hide “Saved to storage” step):
```
VITE_BLOB_UPLOADS_ENABLED=false
```

## 📁 Project Structure

```
VideoReport-POC/
├── backend/                    # FastAPI backend
│   ├── app/
│   │   ├── services/
│   │   │   ├── openai_service.py      # Dual provider support
│   │   │   ├── ibm_transcription.py   # IBM Watson
│   │   │   ├── transcription_router.py # Provider routing
│   │   │   └── block_storage.py       # Storage integration
│   │   ├── routers/
│   │   │   └── videos.py              # Video endpoints
│   │   └── config.py                  # Configuration
│   ├── .env                           # ✅ Configured
│   └── requirements.txt
│
├── Frontend/                   # React frontend
│   ├── src/
│   │   ├── components/
│   │   │   ├── VideoUpload.tsx        # Enhanced with provider
│   │   │   ├── YouTubeInput.tsx       # Enhanced with provider
│   │   │   └── BlockStorageInput.tsx  # NEW component
│   │   ├── lib/
│   │   │   └── api.ts                 # Complete API client
│   │   └── pages/
│   ├── .env                           # ✅ Configured
│   └── package.json
│
├── docs/FULL_STACK_SETUP.md      # This file
├── backend/README.md              # Backend guide
├── Frontend/SETUP.md              # Frontend guide
├── backend/ENHANCEMENTS.md        # Feature documentation
├── backend/IBM_SETUP.md           # IBM combined guide
├── backend/IBM_WATSON_SETUP.md    # IBM Watson guide
├── backend/IBM_COS_SETUP.md       # IBM COS guide
└── backend/BLOCK_STORAGE_INTEGRATION.md
```

## 🔧 API Endpoints

### Video Processing
```bash
# Upload video file
POST /api/videos/upload
Body: multipart/form-data
  - file: video file
  - transcription_provider: "ibm" | "azure"

# Process YouTube URL
POST /api/videos/youtube
Body: {
  "url": "https://youtube.com/watch?v=...",
  "transcription_provider": "ibm"
}

# Process block storage URL (NEW)
POST /api/videos/block-storage
Body: {
  "url": "https://storage.example.com/video.mp4",
  "title": "Optional Title",
  "transcription_provider": "ibm"
}

# List videos
GET /api/videos

# Get video details
GET /api/videos/{id}

# Delete video
DELETE /api/videos/{id}
```

### Chat
```bash
# Chat with videos
POST /api/chat
Body: {
  "video_ids": [1, 2],
  "message": "What are the key points?",
  "persona_id": 1
}

# Stream chat response
POST /api/chat/stream
Body: (same as above)

# Summarize videos
POST /api/summarize
Body: {
  "video_ids": [1, 2],
  "persona_id": 1,
  "detail": "medium"
}
```

### Personas
```bash
# List personas
GET /api/personas

# Create persona
POST /api/personas
Body: {
  "name": "Technical Expert",
  "prompt_text": "You are a technical expert..."
}

# Update persona
PUT /api/personas/{id}

# Delete persona
DELETE /api/personas/{id}
```

## 🧪 Testing

### Test Video Upload
1. Go to http://localhost:8080
2. Drag a video file to the upload area
3. Select transcription provider (IBM Watson or Azure)
4. Wait for processing
5. Chat with the video

### Test YouTube
1. Paste a YouTube URL
2. Select provider
3. Click "Add"
4. Wait for processing

### Test Block Storage
1. Upload a video to your IBM COS bucket: `<your_bucket>`
2. Get the public URL
3. Paste URL in block storage input
4. Add optional title
5. Select provider
6. Click "Process"

### Test Chat
1. Select one or more videos
2. Type a question
3. Get streaming AI response
4. Continue conversation

## 🐛 Troubleshooting

### Backend won't start
```bash
# Check Python version
python --version  # Should be 3.9+

# Reinstall dependencies
pip install -r requirements.txt

# Check .env file exists
ls backend/.env

# Check OpenAI key is set
grep OPENAI_API_KEY backend/.env
```

### Frontend won't start
```bash
# Check Node version
node --version  # Should be 18+

# Clear and reinstall
rm -rf node_modules package-lock.json
npm install

# Check .env file
cat Frontend/.env
```

### Videos not processing
1. Check backend logs for errors
2. Verify ffmpeg is installed: `ffmpeg -version`
3. Check IBM Watson credentials in backend/.env
4. Verify video format is supported

### Can't connect to backend
1. Verify backend is running: http://localhost:8005/docs
2. Check frontend .env: `VITE_API_BASE_URL=http://localhost:8005`
3. Check browser console for CORS errors
4. Restart both backend and frontend

### Chat not working
1. Verify OpenAI API key is set in backend/.env
2. Check backend logs for API errors
3. Verify video has completed transcription
4. Check browser console for errors

## 📚 Additional Documentation

- **Backend Details**: `backend/README.md`
- **Frontend Details**: `Frontend/SETUP.md`
- **All Enhancements**: `backend/ENHANCEMENTS.md`
- **IBM Watson Setup**: `backend/IBM_WATSON_SETUP.md`
- **IBM COS Setup**: `backend/IBM_COS_SETUP.md`
- **Block Storage Guide**: `backend/BLOCK_STORAGE_INTEGRATION.md`
- **Provider Comparison**: `backend/TRANSCRIPTION_PROVIDERS.md`

## 🎉 You're All Set!

Both backend and frontend are configured and ready to use. Just add your OpenAI API key and you're good to go!

**Next Steps:**
1. Add OpenAI API key to `backend/.env`
2. Start backend: `uvicorn app.main:app --reload --host 0.0.0.0 --port 8005`
3. Start frontend: `npm run dev`
4. Open http://localhost:8080
5. Upload a video and start chatting!

**For IBM App Studio Integration:**
- Use the backend API endpoints directly
- Videos can be hosted in IBM COS
- Use the `/api/videos/block-storage` endpoint
- All transcription and chat features available via API

## ☁️ Deployment Note (PoC)

For a cost‑effective public demo with internet‑accessible endpoints, use **Azure Container Apps (ACA)** instead of Kubernetes/AKS. ACA provides HTTPS ingress, scale‑to‑zero, and low idle cost while keeping setup minimal.

### Azure Container Apps (ACA) - Minimal Commands

For a monorepo, deploy **two Container Apps** (backend + MCP) from different folders. No codebase split required.

1) Build/push images:
```bash
RG=VideoReport-poc-rg
LOCATION=eastus
ACR=<your-acr-name>

az acr login -n $ACR
az acr build -t VideoReport-backend:latest -r $ACR ./backend
az acr build -t VideoReport-mcp:latest -r $ACR ./mcp_server
```

2) Create ACA environment (once):
```bash
ACA_ENV=VideoReport-poc-env
az containerapp env create -n $ACA_ENV -g $RG -l $LOCATION
```

3) Deploy backend:
```bash
BACKEND_APP=VideoReport-backend
az containerapp create \
  -n $BACKEND_APP \
  -g $RG \
  --environment $ACA_ENV \
  --image $ACR.azurecr.io/VideoReport-backend:latest \
  --ingress external \
  --target-port 8005 \
  --min-replicas 0 \
  --max-replicas 1 \
  --cpu 0.5 \
  --memory 1.0Gi \
  --env-vars \
    OPENAI_PROVIDER=azure \
    AZURE_OPENAI_API_KEY=<key> \
    AZURE_OPENAI_ENDPOINT=<endpoint> \
    AZURE_OPENAI_DEPLOYMENT_NAME=<deployment> \
    AZURE_OPENAI_API_VERSION=2024-02-15-preview \
    AZURE_SPEECH_KEY=<key> \
    AZURE_SPEECH_REGION=<region> \
    DATABASE_URL="<sqlalchemy connection string>" \
    STORAGE_PROVIDER=azure \
    BLOB_UPLOADS_ENABLED=true \
    AZURE_STORAGE_CONNECTION_STRING="<conn string>" \
    AZURE_STORAGE_CONTAINER_NAME="<container>" \
    AZURE_BLOB_SAS_ENABLED=true \
    AZURE_BLOB_SAS_TTL_HOURS=24 \
    S2T_AUTH_ENABLED=true \
    S2T_BEARER_TOKEN="<bearer token>" \
    UPLOAD_DIR=/app/uploads \
    LOCAL_CLEANUP_ENABLED=true
```

4) Deploy MCP server:
```bash
MCP_APP=VideoReport-mcp
az containerapp create \
  -n $MCP_APP \
  -g $RG \
  --environment $ACA_ENV \
  --image $ACR.azurecr.io/VideoReport-mcp:latest \
  --ingress external \
  --target-port 8006 \
  --min-replicas 0 \
  --max-replicas 1 \
  --cpu 0.25 \
  --memory 0.5Gi \
  --env-vars \
    S2T_BACKEND_URL="https://<backend-app-fqdn>" \
    S2T_AUTH_TYPE=bearer \
    S2T_BEARER_TOKEN="<same bearer token>" \
    MCP_TRANSPORT=streamable-http \
    MCP_HOST=0.0.0.0 \
    MCP_PORT=8006 \
    MCP_PATH=/mcp \
    MCP_JSON_RESPONSE=true \
    MCP_STATELESS_HTTP=true
```

Provider registration note:
- If you see `AuthorizationFailed` registering providers, your account lacks permission.
- Ask an admin/Owner to run:
  ```
  az provider register -n Microsoft.App --wait
  az provider register -n Microsoft.OperationalInsights --wait
  ```

Notes:
- Replace env vars based on your chosen providers (OpenAI/Ollama/IBM).
- For local-only storage, set `BLOB_UPLOADS_ENABLED=false`.
- Get public URLs:
  `az containerapp show -n $BACKEND_APP -g $RG --query properties.configuration.ingress.fqdn -o tsv`
  `az containerapp show -n $MCP_APP -g $RG --query properties.configuration.ingress.fqdn -o tsv`

### Audio Extraction Performance

For long videos, disable preprocessing and let ffmpeg use all cores:
```
AUDIO_PREPROCESSING_ENABLED=false
AUDIO_FFMPEG_THREADS=0
AUDIO_FFPROBE_ENABLED=true
```
