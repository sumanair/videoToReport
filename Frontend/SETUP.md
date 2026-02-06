# Frontend Setup Guide

## Quick Start (3 Minutes)

### Prerequisites
- Node.js 18+ and npm installed
- Backend running on `http://localhost:8005`

### Step-by-Step Setup

**1. Navigate to frontend directory:**
```bash
cd Frontend
```

**2. Install dependencies:**
```bash
npm install
```

**3. Start the development server:**
```bash
npm run dev
```

**4. Open your browser:**
```
http://localhost:8080
```

That's it! The frontend is now running and connected to your backend.

## What's Configured

✅ **API Connection** - Points to `http://localhost:8005` (your backend)  
✅ **Video Upload** - Drag & drop or browse for video files  
✅ **YouTube Input** - Process YouTube videos  
✅ **Chat Interface** - Ask questions about transcribed videos  
✅ **Personas** - Create custom AI personas  
✅ **Multi-video Selection** - Chat with multiple videos at once

## Features

### Video Processing
- **File Upload**: Drag & drop video files (MP4, AVI, MOV, MKV, WebM)
- **YouTube URLs**: Process videos directly from YouTube
- **Status Tracking**: Real-time status updates (pending → processing → completed)
- **Transcription Provider**: Choose between Azure Speech or IBM Watson

### Chat & Analysis
- **Interactive Chat**: Ask questions about video content
- **Multi-video Chat**: Select multiple videos and chat with all of them
- **Streaming Responses**: Real-time AI responses
- **Markdown Support**: Formatted responses with headers, lists, and emphasis

### Personas
- **Custom AI Personas**: Create personas with specific instructions
- **Persona Management**: Create, edit, and delete personas
- **Persona Selection**: Choose which persona to use for chat

## Configuration

### Backend URL

The frontend connects to the backend via the `VITE_API_BASE_URL` environment variable.

**Default**: `http://localhost:8005`

To change it, edit `Frontend/.env`:
```env
VITE_API_BASE_URL=http://your-backend-url:port
```

### Port Configuration

The frontend runs on port 8080 by default. To change it, edit `Frontend/vite.config.ts`:
```typescript
export default defineConfig({
  server: {
    host: "::",
    port: 8080, // Change this
  },
  // ...
});
```

## Available Scripts

```bash
# Start development server
npm run dev

# Build for production
npm run build

# Build for development (with source maps)
npm run build:dev

# Preview production build
npm run preview

# Run linter
npm run lint
```

## Project Structure

```
Frontend/
├── src/
│   ├── components/          # React components
│   │   ├── ChatInterface.tsx
│   │   ├── VideoUpload.tsx
│   │   ├── YouTubeInput.tsx
│   │   ├── PersonaManager.tsx
│   │   └── ui/             # shadcn/ui components
│   ├── hooks/              # Custom React hooks
│   │   ├── useVideos.ts
│   │   ├── usePersonas.ts
│   │   └── useSelectedVideos.ts
│   ├── lib/                # Utilities
│   │   ├── api.ts          # Backend API client
│   │   └── utils.ts        # Helper functions
│   ├── pages/              # Page components
│   │   └── Index.tsx       # Main page
│   ├── App.tsx             # App root
│   └── main.tsx            # Entry point
├── .env                    # Environment variables
├── package.json
├── vite.config.ts
└── tailwind.config.ts
```

## API Integration

The frontend uses a centralized API client (`src/lib/api.ts`) that handles all backend communication:

### Video Operations
```typescript
// Upload video file
await api.uploadVideo(file, onProgress, 'ibm');

// Process YouTube URL
await api.uploadYouTubeVideo({ url, transcription_provider: 'ibm' });

// Get all videos
const videos = await api.getVideos();

// Delete video
await api.deleteVideo(id);
```

### Chat Operations
```typescript
// Send chat message
const response = await api.chat({
  video_ids: [1, 2],
  message: "What are the key points?",
  persona_id: 1
});

// Stream chat response
for await (const chunk of api.chatStream(data)) {
  console.log(chunk);
}
```

### Persona Operations
```typescript
// Get all personas
const personas = await api.getPersonas();

// Create persona
const persona = await api.createPersona(name, promptText);

// Update persona
await api.updatePersona(id, name, promptText);

// Delete persona
await api.deletePersona(id);
```

## Troubleshooting

### Frontend won't start
```bash
# Clear node_modules and reinstall
rm -rf node_modules package-lock.json
npm install
```

### Can't connect to backend
1. Check backend is running: `http://localhost:8005/docs`
2. Verify `VITE_API_BASE_URL` in `.env`
3. Check browser console for CORS errors

### Videos not loading
1. Check backend logs for errors
2. Verify video processing completed successfully
3. Check network tab in browser dev tools

### Build errors
```bash
# Update dependencies
npm update

# Clear cache
rm -rf node_modules/.vite
npm run dev
```

## Technologies Used

- **React 18** - UI framework
- **TypeScript** - Type safety
- **Vite** - Build tool and dev server
- **Tailwind CSS** - Styling
- **shadcn/ui** - UI component library
- **React Query** - Data fetching (configured but not actively used)
- **React Router** - Routing
- **React Markdown** - Markdown rendering

## Next Steps

1. **Test Video Upload**: Drag a video file to the upload area
2. **Try YouTube**: Paste a YouTube URL
3. **Chat with Videos**: Select videos and ask questions
4. **Create Personas**: Add custom AI personas for different use cases
5. **Multi-video Chat**: Select multiple videos and chat with all of them

## Support

For issues or questions:
- Check backend logs: `backend/` directory
- Review API documentation: `http://localhost:8005/docs`
- Check browser console for frontend errors