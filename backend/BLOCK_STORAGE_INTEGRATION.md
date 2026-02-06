# Block Storage Integration Guide

## Overview

The backend now supports processing videos hosted in block storage (Azure Blob Storage, IBM Cloud Object Storage, or S3-compatible storage). This eliminates the need for IBM App Studio to have local storage, as videos can remain in block storage throughout the entire process.

## Workflow

```
1. IBM App Studio provides block storage URL → Backend API
2. Backend downloads video temporarily
3. Backend extracts audio from video
4. Backend transcribes audio using Azure Speech-to-Text or IBM Watson
5. Backend uploads audio file back to block storage
6. Backend uploads transcription text back to block storage
7. Backend deletes all local temporary files
8. Backend stores URLs in database:
   - Original video URL (from App Studio)
   - Audio file URL (uploaded by backend)
   - Transcription text (stored in DB for fast access)
   - Transcription file URL (uploaded by backend)
```

## New API Endpoint

### POST `/api/videos/block-storage`

Process a video from block storage URL.

**Request Body:**
```json
{
  "url": "https://your-storage.blob.core.windows.net/videos/video123.mp4",
  "title": "Optional Video Title",
  "transcription_provider": "ibm"
}
```

**Response:**
```json
{
  "id": 1,
  "title": "Video Title",
  "block_storage_url": "https://your-storage.blob.core.windows.net/videos/video123.mp4",
  "audio_storage_url": "https://your-storage.blob.core.windows.net/audio/audio_1.wav",
  "transcription_text": "Full transcription text...",
  "transcription_storage_url": "https://your-storage.blob.core.windows.net/transcriptions/transcription_1.txt",
  "transcription_provider": "ibm",
  "status": "completed",
  "created_at": "2024-01-26T12:00:00Z",
  "updated_at": "2024-01-26T12:05:00Z"
}
```

**Status Values:**
- `pending` - Video record created, processing not started
- `processing` - Downloading, extracting audio, or transcribing
- `completed` - All processing complete, files uploaded to block storage
- `error` - Processing failed (check `error_message` field)

## Configuration

### Environment Variables

Add to your `.env` file:

```env
# Choose your storage provider
STORAGE_PROVIDER=azure  # Options: "azure", "ibm", "s3"

# Azure Blob Storage
AZURE_STORAGE_CONNECTION_STRING=DefaultEndpointsProtocol=https;AccountName=myaccount;AccountKey=mykey;EndpointSuffix=core.windows.net
AZURE_STORAGE_CONTAINER_NAME=videos

# IBM Cloud Object Storage
IBM_COS_ENDPOINT=https://s3.us-south.cloud-object-storage.appdomain.cloud
IBM_COS_ACCESS_KEY=your_access_key
IBM_COS_SECRET_KEY=your_secret_key
IBM_COS_BUCKET_NAME=videos

# Generic S3 (AWS or compatible)
S3_ENDPOINT_URL=  # Leave empty for AWS S3
S3_ACCESS_KEY=your_access_key
S3_SECRET_KEY=your_secret_key
S3_BUCKET_NAME=videos
S3_REGION=us-east-1
```

### Azure Blob Storage Setup

1. Create Azure Storage Account
2. Create a container (e.g., "videos")
3. Get connection string from Azure Portal
4. Set `STORAGE_PROVIDER=azure`
5. Configure `AZURE_STORAGE_CONNECTION_STRING` and `AZURE_STORAGE_CONTAINER_NAME`

### IBM Cloud Object Storage Setup

1. Create IBM Cloud Object Storage instance
2. Create a bucket
3. Create HMAC credentials (S3-compatible)
4. Get endpoint URL for your region
5. Set `STORAGE_PROVIDER=ibm`
6. Configure IBM_COS_* variables

### AWS S3 or S3-Compatible Setup

1. Create S3 bucket or equivalent
2. Create IAM user with S3 access
3. Get access key and secret key
4. Set `STORAGE_PROVIDER=s3`
5. Configure S3_* variables

## Storage Structure

Files are organized in block storage as:

```
your-bucket/
├── videos/              # Original videos (from App Studio)
│   └── video_123.mp4
├── audio/               # Extracted audio (uploaded by backend)
│   └── audio_123.wav
└── transcriptions/      # Transcription text files (uploaded by backend)
    └── transcription_123.txt
```

## IBM App Studio Integration

### Example API Call

```javascript
// From IBM App Studio
const response = await fetch('https://your-backend.com/api/videos/block-storage', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    url: 'https://your-storage.blob.core.windows.net/videos/meeting-recording.mp4',
    title: 'Team Meeting - Jan 26'
  })
});

const video = await response.json();
console.log('Video ID:', video.id);
console.log('Status:', video.status);

// Poll for completion
const checkStatus = async (videoId) => {
  const statusResponse = await fetch(`https://your-backend.com/api/videos/${videoId}`);
  const videoData = await statusResponse.json();
  
  if (videoData.status === 'completed') {
    console.log('Transcription:', videoData.transcription_text);
    console.log('Audio URL:', videoData.audio_storage_url);
    return videoData;
  } else if (videoData.status === 'error') {
    console.error('Error:', videoData.error_message);
    return null;
  } else {
    // Still processing, check again in 5 seconds
    setTimeout(() => checkStatus(videoId), 5000);
  }
};

checkStatus(video.id);
```

### Workflow in App Studio

1. **Upload video to your block storage** (Azure/IBM/S3)
2. **Get the public URL** of the uploaded video
3. **Call backend API** with the block storage URL
4. **Poll for status** until `completed`
5. **Use transcription** for chat/summarization

## Database Schema Changes

New fields added to `videos` table:

```sql
block_storage_url VARCHAR(500)           -- Original video URL from App Studio
audio_storage_url VARCHAR(500)           -- Audio file URL in block storage
transcription_storage_url VARCHAR(500)   -- Transcription file URL in block storage
file_path VARCHAR(500)                   -- Local temp file (NULL after cleanup)
audio_path VARCHAR(500)                  -- Local temp audio (NULL after cleanup)
```

## Benefits

1. **No Backend Storage Required** - All files stored in block storage
2. **Scalable** - Block storage handles large files efficiently
3. **Cost Effective** - Pay only for block storage, not backend disk space
4. **Flexible** - Support for multiple storage providers
5. **Clean** - Automatic cleanup of temporary files
6. **Fast Access** - Transcription text in database for instant chat responses

## Error Handling

The endpoint handles various error scenarios:

- **Invalid URL**: Returns 400 Bad Request
- **Download Failure**: Returns 500 with error details
- **Audio Extraction Failure**: Marks video as error, cleans up files
- **Transcription Failure**: Marks video as error, cleans up files
- **Upload Failure**: Continues (transcription still saved in DB)

## Monitoring

Check processing status:

```bash
# Get video details
curl https://your-backend.com/api/videos/1

# List all videos
curl https://your-backend.com/api/videos

# Check backend health
curl https://your-backend.com/health
```

## Dependencies

New Python packages required:

```
aiohttp          # For downloading from block storage
aioboto3         # For IBM COS and S3 uploads
azure-storage-blob  # For Azure Blob Storage uploads
ibm-watson       # For IBM Watson Speech-to-Text (optional)
```

Install with:
```bash
pip install -r requirements.txt
```

## Migration from Existing System

If you have existing videos uploaded directly:

1. The old endpoints (`/api/videos/upload`, `/api/videos/youtube`) still work
2. New block storage endpoint is additive, not replacing
3. Existing videos remain functional
4. Gradually migrate to block storage approach

## Security Considerations

1. **URL Validation**: Backend validates block storage URLs
2. **Access Control**: Ensure block storage URLs are accessible to backend
3. **Credentials**: Store storage credentials securely in environment variables
4. **HTTPS**: Use HTTPS URLs for block storage
5. **Signed URLs**: Consider using time-limited signed URLs for sensitive content

## Troubleshooting

### Video download fails
- Check URL is publicly accessible or backend has credentials
- Verify network connectivity from backend to storage
- Check firewall rules

### Upload to block storage fails
- Verify storage credentials are correct
- Check bucket/container exists
- Verify backend has write permissions
- Check storage quota/limits

### Transcription fails
- Verify Azure Speech or IBM Watson credentials
- Check audio file format (should be WAV, 16kHz, mono)
- Review backend logs for detailed errors

## Support

For issues or questions:
1. Check backend logs: `tail -f /var/log/backend.log`
2. Verify configuration: `GET /config-check`
3. Test with small video first
4. Review error messages in video record
