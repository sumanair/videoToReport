# Azure Batch Transcription + Diarization (Design Notes)

This document outlines the **setup path** for Azure speaker diarization using **Batch Transcription**.  
No code changes are included here—this is a planning + configuration guide.

---

## Why Batch Transcription?

The Azure Speech SDK (real‑time `SpeechRecognizer`) reliably provides:
- **Transcript**
- **Word‑level timestamps**

But **speaker diarization** is not reliably supported in the real‑time SDK path for file transcription.  
Azure’s **Batch Transcription API** is the recommended path for speaker labels.

---

## High‑Level Flow

1) **Extract audio** locally (already done in backend).
2) **Upload audio to Azure Blob Storage** (SAS URL required).
3) **Call Batch Transcription API** with diarization enabled.
4) **Poll job** until completion.
5) **Download results JSON** and store speaker labels in DB.

We keep the SDK transcription for **text + word timestamps**, and use Batch Transcription **only** for speaker labels.

---

## Azure Resources Needed

1) **Speech resource** (Azure AI Speech)  
2) **Storage account + container**  
3) **SAS URL** for audio file(s)

---

## Required Environment Variables (Proposed)

Add these to `backend/.env`:

```env
# Azure Speech (already used)
AZURE_SPEECH_KEY=...
AZURE_SPEECH_REGION=eastus

# Azure Storage (for batch diarization)
AZURE_STORAGE_CONNECTION_STRING=...
AZURE_STORAGE_CONTAINER_NAME=...

# Batch transcription API settings
AZURE_SPEECH_BATCH_ENDPOINT=https://eastus.api.cognitive.microsoft.com/speechtotext/v3.1
AZURE_SPEECH_BATCH_LOCALE=en-US
AZURE_SPEECH_BATCH_POLL_SECONDS=10
```

---

## Batch Transcription Request (v3.1)

Endpoint:
```
POST {AZURE_SPEECH_BATCH_ENDPOINT}/transcriptions
```

Headers:
```
Ocp-Apim-Subscription-Key: <AZURE_SPEECH_KEY>
Content-Type: application/json
```

Payload (example):
```json
{
  "displayName": "video-123-diarization",
  "description": "Diarization for video 123",
  "locale": "en-US",
  "contentUrls": [
    "https://<storage-account>.blob.core.windows.net/<container>/audio_123.wav?<sas>"
  ],
  "properties": {
    "diarizationEnabled": true,
    "wordLevelTimestampsEnabled": true
  }
}
```

---

## Poll Job Status

```
GET {AZURE_SPEECH_BATCH_ENDPOINT}/transcriptions/{id}
```

When `status` is `Succeeded`, fetch the output files URL.

---

## Output Parsing (What to Extract)

Batch output JSON includes:
- **recognized phrases** with `speaker` and `offset/duration`
- word-level timestamps (optional)

We only need **speaker labels** to align with the SDK’s timestamps:

```json
{
  "recognizedPhrases": [
    {
      "speaker": 1,
      "offset": "PT1.230S",
      "duration": "PT2.000S",
      "nBest": [ ... ]
    }
  ]
}
```

We can convert ISO 8601 durations to seconds and store as:
```json
{ "speaker": 1, "from": 1.23, "to": 3.23 }
```

---

## UI/Feature Flag (Proposed)

We should gate this behind a flag:
```env
AZURE_SPEECH_BATCH_DIARIZATION_ENABLED=true
```

If disabled, Azure will still provide timestamps (no speakers).

---

## Next Step (When You Approve)

Implement:
1) Upload audio to Azure Blob (if not already there)
2) Create batch transcription job
3) Poll + parse results
4) Save `transcription_speaker_labels` to DB

This preserves **provider parity** with IBM (timestamps + speakers).

