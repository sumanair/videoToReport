# Transcription Provider Selection Guide

## Overview

The backend now supports **multiple speech-to-text providers** that users can choose from when processing videos. This gives flexibility to use either Azure Speech Services or IBM Watson Speech-to-Text based on preference, pricing, or availability.

## Supported Providers

### 1. Azure Speech-to-Text (Default)
- **Provider Code**: `azure`
- **Features**:
  - Real-time continuous recognition
  - Automatic chunking for large files
  - High accuracy for English
  - 16kHz audio support
- **Configuration Required**:
  ```env
  AZURE_SPEECH_KEY=your_key
  AZURE_SPEECH_REGION=your_region
  ```

### 2. IBM Watson Speech-to-Text
- **Provider Code**: `ibm`
- **Features**:
  - Broadband model for 16kHz audio
  - Continuous recognition
  - Automatic chunking for large files
  - Multiple language support
  - Word-level timestamps
  - Speaker labels (segment-level)
- **Configuration Required**:
  ```env
  IBM_WATSON_SPEECH_API_KEY=your_api_key
  IBM_WATSON_SPEECH_URL=https://api.us-south.speech-to-text.watson.cloud.ibm.com
  ```

## How to Choose Provider

### Per-Request Selection

Users can specify the transcription provider when submitting videos:

#### Video Upload
```json
POST /api/videos/upload
Content-Type: multipart/form-data

file: video.mp4
transcription_provider: "ibm"  // or "azure" (default)
```

#### YouTube URL
```json
POST /api/videos/youtube
{
  "url": "https://youtube.com/watch?v=...",
  "transcription_provider": "ibm"  // or "azure" (default)
}
```

#### Block Storage URL
```json
POST /api/videos/block-storage
{
  "url": "https://storage.blob.core.windows.net/videos/video.mp4",
  "title": "My Video",
  "transcription_provider": "ibm"  // or "azure" (default)
}
```

### Frontend Integration

The frontend can provide a dropdown or radio buttons for users to select their preferred provider:

```typescript
// Example React component
const [transcriptionProvider, setTranscriptionProvider] = useState('azure');

<select value={transcriptionProvider} onChange={(e) => setTranscriptionProvider(e.target.value)}>
  <option value="azure">Azure Speech-to-Text</option>
  <option value="ibm">IBM Watson Speech-to-Text</option>
</select>

// When uploading
const formData = new FormData();
formData.append('file', videoFile);
formData.append('transcription_provider', transcriptionProvider);

fetch('/api/videos/upload', {
  method: 'POST',
  body: formData
});
```

## API Response

The video record includes which provider was used:

```json
{
  "id": 1,
  "title": "My Video",
  "transcription_text": "Full transcription...",
  "transcription_provider": "ibm",  // Shows which provider was used
  "status": "completed",
  ...
}
```

When using IBM Watson, the response also includes:
```json
{
  "transcription_timestamps": "[[\"word\", 1.23, 1.45], ...]",
  "transcription_speaker_labels": "[{\"speaker\":0,\"from\":1.2,\"to\":3.4}, ...]"
}
```

## Provider Comparison

| Feature | Azure Speech | IBM Watson |
|---------|--------------|------------|
| **Accuracy** | Excellent | Excellent |
| **Speed** | Fast | Fast |
| **Languages** | 100+ | 20+ |
| **Pricing** | ~$1/hour | ~$0.02/minute |
| **Free Tier** | 5 hours/month | 500 minutes/month |
| **Max File Size** | Unlimited (chunked) | Unlimited (chunked) |
| **Audio Format** | WAV, MP3, etc. | WAV, MP3, etc. |

## Configuration

### Azure Speech Services Setup

1. Create Azure Speech resource in Azure Portal
2. Get API key and region
3. Add to `.env`:
   ```env
   AZURE_SPEECH_KEY=your_key
   AZURE_SPEECH_REGION=eastus
   ```

### IBM Watson Speech-to-Text Setup

1. Create IBM Cloud account
2. Create Speech-to-Text service
3. Get API key and URL
4. Add to `.env`:
   ```env
   IBM_WATSON_SPEECH_API_KEY=your_api_key
   IBM_WATSON_SPEECH_URL=https://api.us-south.speech-to-text.watson.cloud.ibm.com
   ```

## Error Handling

If a provider is not configured, the API will return an error:

```json
{
  "detail": "IBM Watson Speech credentials not configured. Please set IBM_WATSON_SPEECH_API_KEY and IBM_WATSON_SPEECH_URL in .env file"
}
```

## Default Behavior

- If no `transcription_provider` is specified, **Azure** is used by default
- The provider choice is stored with the video record
- Users can see which provider was used for each video

## Best Practices

1. **Configure Both Providers**: Have both Azure and IBM credentials configured for redundancy
2. **Let Users Choose**: Provide UI option for users to select their preferred provider
3. **Monitor Costs**: Track usage of each provider to optimize costs
4. **Test Both**: Test with sample videos to compare accuracy and speed
5. **Fallback Strategy**: If one provider fails, consider implementing automatic fallback to the other

## Future Enhancements

Potential future additions:
- Google Cloud Speech-to-Text
- Amazon Transcribe
- OpenAI Whisper
- Custom model support
- Automatic provider selection based on language
- Cost optimization routing

## Troubleshooting

### Azure Speech Issues
- Verify API key and region are correct
- Check audio format (16kHz WAV recommended)
- Ensure network connectivity to Azure

### IBM Watson Issues
- Verify API key and URL are correct
- Check service instance is active
- Ensure audio format is supported
- Verify network connectivity to IBM Cloud

## Support

For provider-specific issues:
- **Azure**: https://docs.microsoft.com/azure/cognitive-services/speech-service/
- **IBM Watson**: https://cloud.ibm.com/docs/speech-to-text
