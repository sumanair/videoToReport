# IBM Watson Speech-to-Text Setup Guide

See `IBM_SETUP.md` for a combined overview of IBM integrations.

## Your IBM Watson Credentials

**API Key**: `<your_api_key>`  
**Service URL**: `https://api.<region>.speech-to-text.watson.cloud.ibm.com/instances/<instance_id>`  
**Region**: `<region>`

## Quick Setup

### 1. Add to `.env` File

```env
# IBM Watson Speech-to-Text Configuration
IBM_WATSON_SPEECH_API_KEY=<your_api_key>
IBM_WATSON_SPEECH_URL=https://api.<region>.speech-to-text.watson.cloud.ibm.com/instances/<instance_id>
```

### 2. Test the Connection

You can test your IBM Watson credentials using curl:

```bash
curl -X POST -u "apikey:<your_api_key>" \
--header "Content-Type: audio/wav" \
--data-binary @audio.wav \
"https://api.<region>.speech-to-text.watson.cloud.ibm.com/instances/<instance_id>/v1/recognize"
```

### 3. Use in API Requests

When submitting videos, specify `"transcription_provider": "ibm"`:

```bash
# Upload video with IBM Watson transcription
curl -X POST "http://localhost:8005/api/videos/upload" \
  -F "file=@video.mp4" \
  -F "transcription_provider=ibm"

# YouTube video with IBM Watson transcription
curl -X POST "http://localhost:8005/api/videos/youtube" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://youtube.com/watch?v=...",
    "transcription_provider": "ibm"
  }'

# Block storage video with IBM Watson transcription
curl -X POST "http://localhost:8005/api/videos/block-storage" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://your-storage.blob.core.windows.net/videos/video.mp4",
    "title": "My Video",
    "transcription_provider": "ibm"
  }'
```

## IBM Watson Speech-to-Text Features

### Supported Audio Formats
- WAV (recommended for best quality)
- MP3
- FLAC
- OGG
- WebM

### Language Models
- **Broadband Model** (16kHz) - Used by default in this implementation
- **Narrowband Model** (8kHz) - For telephony audio
- Multiple language support (English, Spanish, French, German, etc.)

### Key Features
- Real-time transcription
- Speaker diarization (identify different speakers)
- Custom language models
- Profanity filtering
- Smart formatting
- Keyword spotting

## Pricing

IBM Watson Speech-to-Text pricing (as of 2024):
- **Standard**: $0.02 per minute
- **Free Tier**: 500 minutes per month
- **Premium models**: $0.03 per minute

Compare with Azure Speech:
- **Azure Standard**: ~$1.00 per hour (~$0.017 per minute)
- **Azure Free Tier**: 5 hours per month

## Documentation Links

- **Getting Started**: https://cloud.ibm.com/docs/speech-to-text?topic=speech-to-text-gettingStarted
- **API Reference**: https://cloud.ibm.com/apidocs/speech-to-text
- **Using curl with Watson**: https://cloud.ibm.com/docs/watson?topic=watson-using-curl
- **Language Models**: https://cloud.ibm.com/docs/speech-to-text?topic=speech-to-text-models

## Troubleshooting

### Authentication Error
If you get authentication errors:
1. Verify API key is correct
2. Check service URL includes the full instance path
3. Ensure service is active in IBM Cloud console

### Audio Format Issues
If transcription fails:
1. Ensure audio is in supported format (WAV recommended)
2. Check sample rate (16kHz for broadband model)
3. Verify audio file is not corrupted

### Rate Limiting
IBM Watson has rate limits:
- **Concurrent requests**: 100 per instance
- **Request size**: 100 MB maximum
- If you hit limits, consider upgrading your plan

## Advanced Configuration

### Custom Language Models

You can create custom language models for domain-specific vocabulary:

```python
# Example: Create custom model (not implemented in current version)
from ibm_watson import SpeechToTextV1

speech_to_text = SpeechToTextV1(
    authenticator=IAMAuthenticator('your_api_key')
)

custom_model = speech_to_text.create_language_model(
    name='Custom Model',
    base_model_name='en-US_BroadbandModel',
    description='Custom model for technical terms'
).get_result()
```

### Speaker Diarization

Enable speaker identification (future enhancement):

```python
# Example configuration
response = speech_to_text.recognize(
    audio=audio_file,
    content_type='audio/wav',
    speaker_labels=True  # Enable speaker diarization
).get_result()
```

## Monitoring Usage

Monitor your IBM Watson usage:
1. Go to IBM Cloud Console
2. Navigate to Speech to Text service
3. View usage dashboard
4. Set up usage alerts

## Security Best Practices

1. **Never commit credentials** to version control
2. **Use environment variables** for API keys
3. **Rotate API keys** regularly
4. **Monitor usage** for unexpected activity
5. **Use IAM policies** to restrict access

## Support

For IBM Watson support:
- **IBM Cloud Support**: https://cloud.ibm.com/unifiedsupport/supportcenter
- **Community Forum**: https://community.ibm.com/community/user/watsonai/communities/community-home?CommunityKey=f5dc5e8d-91f2-4e8e-8e2e-c3a7e7c0e7e7
- **Stack Overflow**: Tag questions with `ibm-watson`

## Comparison: Azure vs IBM Watson

| Feature | Azure Speech | IBM Watson |
|---------|--------------|------------|
| **Pricing** | ~$1/hour | ~$0.02/min (~$1.20/hour) |
| **Free Tier** | 5 hours/month | 500 minutes/month |
| **Languages** | 100+ | 20+ |
| **Real-time** | Yes | Yes |
| **Custom Models** | Yes | Yes |
| **Speaker ID** | Yes | Yes |
| **Accuracy** | Excellent | Excellent |

**Recommendation**: 
- Use **Azure** for: More languages, larger free tier
- Use **IBM Watson** for: Better pricing at scale, IBM Cloud integration

## Next Steps

1. ✅ Credentials configured in `.env`
2. ✅ Test with sample audio file
3. ✅ Submit test video with `transcription_provider=ibm`
4. ✅ Compare results with Azure transcription
5. ✅ Choose preferred provider for production

---

**Last Updated**: January 26, 2026  
**Service Region**: `<region>`  
**Instance ID**: `<instance_id>`
