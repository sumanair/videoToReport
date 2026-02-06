# Backend Enhancements - January 2026

## Overview

This document outlines the major enhancements made to the Video Transcription Chat API backend to support IBM Consulting Advantage App Studio integration and provide flexible transcription provider options.

---

## 🆕 Enhancement 1: Block Storage Integration

### Problem Solved
IBM App Studio does not have storage capability, requiring videos to be hosted externally in block storage (Azure Blob Storage, IBM Cloud Object Storage, or S3-compatible storage).

### Solution
Implemented a complete block storage workflow where:
1. Videos remain in block storage (no need to upload to backend)
2. Backend downloads videos temporarily for processing
3. Backend uploads processed files (audio + transcription) back to block storage
4. Backend automatically cleans up local temporary files
5. Only transcription text remains in database for fast chat access

### New API Endpoint

**`POST /api/videos/block-storage`**

Process a video from a block storage URL.

**Request:**
```json
{
  "url": "https://your-storage.blob.core.windows.net/videos/meeting.mp4",
  "title": "Optional Video Title",
  "transcription_provider": "azure"  // Optional: "azure" or "ibm"
}
```

**Response:**
```json
{
  "id": 1,
  "title": "Meeting Recording",
  "block_storage_url": "https://your-storage.blob.core.windows.net/videos/meeting.mp4",
  "audio_storage_url": "https://your-storage.blob.core.windows.net/audio/audio_1.wav",
  "transcription_text": "Full transcription...",
  "transcription_storage_url": "https://your-storage.blob.core.windows.net/transcriptions/transcription_1.txt",
  "transcription_provider": "azure",
  "status": "completed",
  "created_at": "2026-01-26T12:00:00Z",
  "updated_at": "2026-01-26T12:05:00Z"
}
```

### New Files

1. **`backend/app/services/block_storage.py`**
   - `download_from_block_storage()` - Download video from URL
   - `upload_to_block_storage()` - Upload files back to storage
   - `delete_local_file()` - Clean up temporary files
   - `validate_block_storage_url()` - URL validation
   - Support for Azure Blob Storage, IBM COS, and S3

2. **`backend/BLOCK_STORAGE_INTEGRATION.md`**
   - Complete integration guide
   - Configuration instructions
   - API usage examples
   - Troubleshooting guide

### Database Schema Changes

New fields added to `videos` table:
```sql
block_storage_url VARCHAR(500)           -- Original video URL from App Studio
audio_storage_url VARCHAR(500)           -- Audio file URL in block storage
transcription_storage_url VARCHAR(500)   -- Transcription file URL in block storage
```

### Configuration

New environment variables:
```env
# Storage Provider Selection
STORAGE_PROVIDER=azure  # Options: "azure", "ibm", "s3"

# Azure Blob Storage
AZURE_STORAGE_CONNECTION_STRING=your_connection_string
AZURE_STORAGE_CONTAINER_NAME=videos

# IBM Cloud Object Storage
IBM_COS_ENDPOINT=https://s3.us-south.cloud-object-storage.appdomain.cloud
IBM_COS_ACCESS_KEY=your_access_key
IBM_COS_SECRET_KEY=your_secret_key
IBM_COS_BUCKET_NAME=videos

# Generic S3
S3_ENDPOINT_URL=  # Optional for S3-compatible services
S3_ACCESS_KEY=your_access_key
S3_SECRET_KEY=your_secret_key
S3_BUCKET_NAME=videos
S3_REGION=us-east-1
```

### Benefits

- ✅ **No Backend Storage Required** - All files in cloud storage
- ✅ **Scalable** - Handle videos of any size
- ✅ **Cost Effective** - No backend disk space costs
- ✅ **Multi-Provider Support** - Azure, IBM, or S3
- ✅ **Automatic Cleanup** - Temporary files deleted after processing
- ✅ **Fast Access** - Transcription in database for instant chat

---

## 🆕 Enhancement 2: Multiple Transcription Providers

### Problem Solved
Users need flexibility to choose between different speech-to-text services based on:
- Cost considerations
- Accuracy requirements
- Service availability
- Regional preferences
- Existing cloud provider relationships

### Solution
Implemented support for multiple transcription providers with **user-selectable choice per video**:
- Azure Speech-to-Text (existing)
- IBM Watson Speech-to-Text (new)

### Implementation

1. **`backend/app/services/ibm_transcription.py`** (NEW)
   - `transcribe_audio_watson()` - IBM Watson transcription
   - `transcribe_audio_watson_chunked()` - Handle large files
   - Full integration with IBM Watson Speech-to-Text API

2. **`backend/app/services/transcription_router.py`** (NEW)
   - `transcribe_audio_with_provider()` - Route to correct provider
   - `validate_transcription_provider()` - Validate provider choice
   - `get_available_providers()` - List configured providers

3. **`backend/TRANSCRIPTION_PROVIDERS.md`** (NEW)
   - Provider comparison guide
   - Configuration instructions
   - Usage examples
   - Best practices

### API Changes

All video processing endpoints now accept optional `transcription_provider` parameter:

**Video Upload:**
```javascript
const formData = new FormData();
formData.append('file', videoFile);
formData.append('transcription_provider', 'ibm'); // or 'azure'
```

**YouTube URL:**
```json
POST /api/videos/youtube
{
  "url": "https://youtube.com/watch?v=...",
  "transcription_provider": "ibm"  // Optional, defaults to "azure"
}
```

**Block Storage:**
```json
POST /api/videos/block-storage
{
  "url": "https://storage.blob.core.windows.net/videos/video.mp4",
  "title": "My Video",
  "transcription_provider": "azure"  // Optional
}
```

### Database Schema Changes

New field added to `videos` table:
```sql
transcription_provider VARCHAR(50)  -- "azure" or "ibm"
```

### Configuration

New environment variables:
```env
# IBM Watson Speech-to-Text
IBM_WATSON_SPEECH_API_KEY=your_api_key
IBM_WATSON_SPEECH_URL=https://api.us-south.speech-to-text.watson.cloud.ibm.com
```

### Provider Comparison

| Feature | Azure Speech | IBM Watson |
|---------|--------------|------------|
| **Accuracy** | Excellent | Excellent |
| **Speed** | Fast | Fast |
| **Languages** | 100+ | 20+ |
| **Pricing** | ~$1/hour | ~$0.02/minute |
| **Free Tier** | 5 hours/month | 500 minutes/month |
| **Chunking** | Automatic | Automatic |

### Benefits

- ✅ **User Choice** - Select provider per video
- ✅ **Flexibility** - Use best provider for each use case
- ✅ **Cost Optimization** - Choose based on pricing
- ✅ **Redundancy** - Fallback if one provider unavailable
- ✅ **No Breaking Changes** - Defaults to Azure if not specified

---

## 📦 New Dependencies

Added to `requirements.txt`:
```
aiohttp              # HTTP client for block storage downloads
aioboto3             # S3/IBM COS support
azure-storage-blob   # Azure Blob Storage uploads
ibm-watson           # IBM Watson Speech-to-Text
```

Install with:
```bash
pip install -r requirements.txt
```

---

## 🔄 Modified Files Summary

### Core Application Files

1. **`backend/app/config.py`**
   - Added block storage configuration
   - Added IBM Watson configuration
   - New settings for storage provider selection

2. **`backend/app/models.py`**
   - Added `BlockStorageRequest` model
   - Expanded `VideoResponse` fields to include storage URLs and metadata

3. **`backend/app/routers/videos.py`**
   - Moved upload processing to background tasks for faster responses
   - Added `/api/videos/{id}/transcript` endpoint
   - Added `/api/videos/clear/all` endpoint (bulk delete)

4. **`backend/app/main.py`**
   - Serves local uploads for dev via `/uploads`

5. **`backend/app/services/ibm_transcription.py`**
   - Added timestamps + speaker labels support
   - Added chunk offsets to preserve global timing

6. **`backend/app/services/audio.py`**
   - Added `split_audio_into_chunks_with_offsets()`

7. **`backend/app/services/block_storage.py`**
   - Added COS delete helpers (best-effort)

8. **`backend/app/config.py`**
   - Added `BLOB_UPLOADS_ENABLED` toggle
   - Added `OLLAMA_BASE_URL` + `OLLAMA_MODEL` for local LLMs

---

## 🆕 Enhancement 3: Background Upload Processing + Status Visibility

### Problem Solved
Large uploads appeared “stuck” at 100% because server work (COS upload, audio extraction, transcription) happened before the response.

### Solution
Uploads now return immediately and processing happens in background tasks.
Status continues to update (`pending → processing → completed`), and intermediate outputs can be accessed via links.

### API Changes
- **New:** `GET /api/videos/{id}/transcript`
- **New:** `DELETE /api/videos/clear/all`
- **New:** Static files served from `/uploads` (dev)

---

## 🆕 Enhancement 4: Storage Upload Toggle + Safe Deletes

### Problem Solved
Storage uploads should be optional for local-only workflows and should not break when objects are missing.

### Solution
Add a toggle to bypass storage uploads, and best-effort deletion for storage objects.

### Configuration
```env
BLOB_UPLOADS_ENABLED=false
LOCAL_CLEANUP_ENABLED=true
```

### Notes
- When storage uploads are disabled, audio/transcripts remain local.
- Delete calls are best‑effort and ignore missing objects.

---

## 🆕 Enhancement 5: LLM Provider Expansion (Ollama)

### Problem Solved
Need a local LLM option for offline use and quota-free development.

### Solution
Added **Ollama** as a provider alongside Azure/OpenAI.

### Configuration
```env
OPENAI_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b
```

---

## 🆕 Enhancement 6: IBM STT Timestamps + Speaker Labels

### Problem Solved
Need timing alignment between transcript and audio/video for downstream UI (images, highlights).

### Solution
IBM STT now requests:
- **Word-level timestamps**
- **Speaker labels (segment level)**

Chunking is supported with **offsets applied**, preserving global time alignment.

### Database Schema Changes
```sql
transcription_timestamps TEXT         -- JSON [word, start, end] entries
transcription_speaker_labels TEXT     -- JSON speaker segment list
```

### Caveat
Speaker continuity across chunks is best-effort and may require diarization if strict identity is needed.

---

## 🆕 Enhancement 7: LLM Key Moments (Timestamped)

### Problem Solved
Need a structured way to align transcripts with media for screenshots and highlight reels.

### Solution
Generate **key moments** from timecoded transcript segments using the configured LLM provider.
Each moment includes start/end time and a short summary.

### New API Endpoint
**`POST /api/videos/{id}/moments`**
```json
{ "count": 5 }
```

### Database Schema Changes
```sql
key_moments TEXT   -- JSON array of {title, summary, start_time, end_time, confidence}
```

### Notes
- Uses word-level timestamps + speaker labels to build a timecoded transcript.
- LLM returns timestamped moments that can be used to extract screenshots/clips.

---

## 🆕 Enhancement 8: Local Screenshot Extraction (Key Moments)

### Problem Solved
Need visual anchors for key moments to support review and future document generation.

### Solution
Generate local screenshots at the midpoint of each key moment.

### New API Endpoint
**`POST /api/videos/{id}/moments/screenshots`**

### Storage
- Images are saved locally under `./uploads/screenshots`
- These can later be uploaded to COS or other block storage

### Next Step (Planned)
Render a document with summary paragraphs interspersed with screenshots.

---

## 🆕 Enhancement 9: Markdown Report (Moments + Screenshots)

### Problem Solved
Need a single, shareable artifact that combines summaries with visuals.

### Solution
Generate a Markdown report that interleaves key moment summaries with screenshots.

### New API Endpoint
**`GET /api/videos/{id}/report`**

### Output
Returns a Markdown string (`report_markdown`) with:
- Title
- Key moment headings
- Time ranges
- Summary paragraph
- Screenshot image links

---

## 🆕 Enhancement 10: Transition‑Aware Reports (Density Control)

### Problem Solved
Need better control over image density and capture true topic transitions.

### Solution
Added a transition analysis pipeline that:
- Finds **transitional points** using LLM + timestamps
- Supports **density levels** (low / medium / high)
- Generates screenshots for those points
- Builds reports using transition moments

### New API Endpoints
**`POST /api/videos/{id}/transitions`**  
**`POST /api/videos/{id}/transitions/screenshots`**

### Notes
Report endpoint supports a `source=transitions` query parameter.

---

## 🆕 Enhancement 11: Faster Audio Extraction (Single‑Pass)

### Problem Solved
Long videos were taking hours to extract audio because the pipeline ran **two full ffmpeg passes** (extract then preprocess).

### Solution
Audio extraction now runs in a **single pass**, with optional preprocessing. New performance flags allow tuning for speed vs validation.

### New Environment Variables
```env
# Disable preprocessing for faster runs
AUDIO_PREPROCESSING_ENABLED=false

# Let ffmpeg use all CPU cores (0 = auto)
AUDIO_FFMPEG_THREADS=0

# Skip format validation (ffprobe) for speed
AUDIO_FFPROBE_ENABLED=true
```

### Notes
- Preprocessing can be enabled for noisy audio, but increases runtime.
- Skipping ffprobe removes validation logs only; it does not change audio output.

## 🆕 Enhancement 11: Saved Reports + HTML Output

### Problem Solved
Need a shareable report artifact that can be downloaded and revisited later, not just generated on demand.

### Solution
Reports can be **saved** as both Markdown and **self-contained HTML** (images embedded or linked), with metadata tracked per video.

### New API Endpoints
- `POST /api/videos/{id}/report/save` - Save markdown + HTML
- `GET /api/videos/{id}/report/saved` - Get saved report metadata
- `GET /api/videos/{id}/report/saved/html` - Download saved report HTML

### Database Schema Changes
```sql
report_markdown TEXT
report_html TEXT
report_storage_url VARCHAR(500)
report_density VARCHAR(50)
report_source VARCHAR(50)
report_saved_at DATETIME
```

### Notes
- Supports both **moments** and **transitions** sources.
- Frontend can toggle “Save report” to control persistence.

3. **`backend/app/schemas/video.py`**
   - Added `block_storage_url` field
   - Added `audio_storage_url` field
   - Added `transcription_storage_url` field
   - Added `transcription_provider` field

4. **`backend/app/routers/videos.py`**
   - Added `/block-storage` endpoint
   - Updated to use transcription router
   - Added provider selection support
   - Added background task for block storage processing

5. **`backend/requirements.txt`**
   - Added 4 new dependencies

6. **`backend/env.example`**
   - Documented all new environment variables
   - Added configuration examples

---

## 🎯 IBM App Studio Integration

### Workflow

```
┌─────────────────┐
│  IBM App Studio │
│                 │
│  1. Upload video│
│     to block    │
│     storage     │
└────────┬────────┘
         │
         │ 2. Send URL + provider choice
         ▼
┌─────────────────┐
│  Backend API    │
│                 │
│  3. Download    │
│  4. Extract     │
│  5. Transcribe  │
│  6. Upload back │
│  7. Cleanup     │
└────────┬────────┘
         │
         │ 8. Transcription ready
         ▼
┌─────────────────┐
│  Chat/Summary   │
│  Features       │
└─────────────────┘
```

### Integration Steps

1. **Upload video to block storage** (Azure/IBM/S3)
2. **Get public URL** of uploaded video
3. **Call backend API** with URL and provider choice
4. **Poll for status** until completed
5. **Use transcription** for chat/summarization

### Example Integration Code

```javascript
// Step 1: Upload to block storage (handled by App Studio)
const videoUrl = 'https://your-storage.blob.core.windows.net/videos/meeting.mp4';

// Step 2: Submit to backend
const response = await fetch('https://your-backend.com/api/videos/block-storage', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    url: videoUrl,
    title: 'Team Meeting - Jan 26',
    transcription_provider: 'ibm'  // User's choice
  })
});

const video = await response.json();

// Step 3: Poll for completion
const pollStatus = async (videoId) => {
  const res = await fetch(`https://your-backend.com/api/videos/${videoId}`);
  const data = await res.json();
  
  if (data.status === 'completed') {
    console.log('Ready!', data.transcription_text);
    return data;
  } else if (data.status === 'processing') {
    setTimeout(() => pollStatus(videoId), 5000);
  } else if (data.status === 'error') {
    console.error('Error:', data.error_message);
  }
};

pollStatus(video.id);
```

---

## 🔒 Security Considerations

1. **URL Validation** - All block storage URLs validated before processing
2. **Credential Management** - All credentials in environment variables
3. **Access Control** - Ensure block storage URLs are accessible
4. **HTTPS Required** - All storage URLs must use HTTPS
5. **Temporary File Cleanup** - Automatic deletion prevents data leakage

---

## 📊 Performance Improvements

1. **Streaming Downloads** - Large files downloaded in chunks
2. **Parallel Processing** - Audio extraction and transcription optimized
3. **Automatic Chunking** - Large audio files split for faster processing
4. **Background Tasks** - Non-blocking video processing
5. **Efficient Storage** - Only transcription text in database

---

## 🔄 Backward Compatibility

### No Breaking Changes

All existing functionality preserved:
- ✅ Direct video upload (`POST /api/videos/upload`) still works
- ✅ YouTube URL processing (`POST /api/videos/youtube`) still works
- ✅ Existing videos remain functional
- ✅ Default behavior unchanged (Azure transcription)
- ✅ Frontend UI continues to work

### Migration Path

1. **Immediate**: Use new features alongside existing ones
2. **Gradual**: Migrate videos to block storage over time
3. **Optional**: Provider selection is optional (defaults to Azure)
4. **Flexible**: Mix and match old and new approaches

---

## 📈 Future Enhancement Opportunities

### Potential Additions

1. **Additional Providers**
   - Google Cloud Speech-to-Text
   - Amazon Transcribe
   - OpenAI Whisper
   - AssemblyAI

2. **Advanced Features**
   - Automatic language detection
   - Speaker diarization
   - Sentiment analysis
   - Keyword extraction
   - Custom vocabulary support

3. **Optimization**
   - Automatic provider selection based on language
   - Cost-based routing
   - Quality-based routing
   - Parallel transcription with multiple providers

4. **Storage Enhancements**
   - Direct streaming from storage (no download)
   - CDN integration
   - Multi-region support
   - Automatic archival

---

## 🧪 Testing Recommendations

### Unit Tests
- Block storage download/upload functions
- Provider routing logic
- URL validation
- Cleanup operations

### Integration Tests
- End-to-end block storage workflow
- Provider switching
- Error handling
- File cleanup verification

### Performance Tests
- Large file handling
- Concurrent processing
- Storage upload/download speeds
- Memory usage during processing

---

## 📚 Documentation

### New Documentation Files

1. **`BLOCK_STORAGE_INTEGRATION.md`** - Complete block storage guide
2. **`TRANSCRIPTION_PROVIDERS.md`** - Provider selection guide
3. **`ENHANCEMENTS.md`** - This document

### Updated Documentation

1. **`README.md`** - Should be updated with new features
2. **`env.example`** - All new variables documented

---

## 🎓 Training & Onboarding

### For Developers

1. Review `BLOCK_STORAGE_INTEGRATION.md`
2. Review `TRANSCRIPTION_PROVIDERS.md`
3. Set up local environment with new dependencies
4. Test with sample videos
5. Understand provider routing logic

### For Users (IBM App Studio)

1. Upload videos to block storage
2. Understand provider options
3. Learn API usage patterns
4. Monitor processing status
5. Use transcriptions in chat

---

## 📞 Support & Troubleshooting

### Common Issues

**Block Storage Download Fails**
- Verify URL is publicly accessible
- Check network connectivity
- Verify storage credentials

**Transcription Provider Error**
- Verify provider credentials configured
- Check API key validity
- Ensure service is active

**Upload to Storage Fails**
- Verify write permissions
- Check storage quota
- Verify bucket/container exists

### Logs

Check backend logs for detailed error messages:
```bash
tail -f /var/log/backend.log
```

---

## ✅ Deployment Checklist

- [ ] Install new dependencies
- [ ] Configure block storage credentials
- [ ] Configure transcription provider(s)
- [ ] Update environment variables
- [ ] Run database migrations (automatic with SQLAlchemy)
- [ ] Test block storage endpoint
- [ ] Test provider selection
- [ ] Verify file cleanup
- [ ] Update frontend UI (if needed)
- [ ] Update documentation
- [ ] Train users

---

## 📝 Version History

**Version 2.0.0 - January 2026**
- Added block storage integration
- Added multiple transcription provider support
- Enhanced for IBM App Studio integration
- Improved scalability and cost efficiency

**Version 1.0.0 - Previous**
- Initial release with direct upload and YouTube support
- Azure Speech-to-Text only

---

## 🤝 Contributing

When adding new features:
1. Follow existing code patterns
2. Add comprehensive documentation
3. Include error handling
4. Write tests
5. Update this enhancement document

---

## 📄 License

Same as main project license.

---

**Document Version**: 1.0  
**Last Updated**: January 26, 2026  
**Author**: Backend Development Team
