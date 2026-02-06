# Frontend - Video Chat & Reports

React UI for video upload, transcription status, chat, and report generation.

## Quick Start

```bash
cd Frontend
npm install
npm run dev
```

Open: `http://localhost:8080`  
Backend: `http://localhost:8005`

## Features

- Video upload + YouTube + block storage URL
- Provider selector (IBM Watson / Azure Speech)
- Status timeline with per-step progress
- Chat with transcripts (multi-video + personas)
- Report generation with image density + text detail
- Saved report download (HTML)

## Configuration

Edit `Frontend/.env`:
```env
VITE_API_BASE_URL=http://localhost:8005
VITE_BLOB_UPLOADS_ENABLED=false  # optional: hide “Saved to storage” step
```

## Docs

- Setup guide: `Frontend/SETUP.md`
- API client: `Frontend/src/lib/api.ts`
