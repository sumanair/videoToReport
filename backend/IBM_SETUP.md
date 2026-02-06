# IBM Setup Guide (Watson STT + COS + Secrets Manager)

This is a combined overview of IBM integrations used by this project. Detailed guides remain available in:
- `IBM_WATSON_SETUP.md`
- `IBM_COS_SETUP.md`
- `IBM_SECRETS_MANAGER.md`

## 1) IBM Watson Speech-to-Text

### Required env
```env
IBM_WATSON_SPEECH_API_KEY=<your_api_key>
IBM_WATSON_SPEECH_URL=https://api.<region>.speech-to-text.watson.cloud.ibm.com/instances/<instance_id>
```

### Usage
Set `transcription_provider=ibm` on uploads, YouTube, or block-storage requests.

## 2) IBM Cloud Object Storage (COS)

### Required env (HMAC recommended)
```env
STORAGE_PROVIDER=ibm
IBM_COS_ENDPOINT=https://s3.us.cloud-object-storage.appdomain.cloud
IBM_COS_ACCESS_KEY=<your_hmac_access_key_id>
IBM_COS_SECRET_KEY=<your_hmac_secret_access_key>
IBM_COS_BUCKET_NAME=<your_bucket_name>
```

### Notes
- COS is used for block-storage workflow and optional uploads of audio/transcripts/screenshots/reports.
- If you want local-only mode for direct uploads, set:
```env
BLOB_UPLOADS_ENABLED=false
```
- To delete local working files after successful uploads:
```env
LOCAL_CLEANUP_ENABLED=true
```

## 3) IBM Secrets Manager (optional, recommended for prod)

Store COS credentials in Secrets Manager and load them at startup.

### Required env
```env
IBM_CLOUD_API_KEY=<your_ibm_cloud_api_key>
```

### Endpoint format
```
https://<instance_id>.private.<region>.secrets-manager.appdomain.cloud
```

## Where to go next

- Watson details: `IBM_WATSON_SETUP.md`
- COS details: `IBM_COS_SETUP.md`
- Secrets Manager details: `IBM_SECRETS_MANAGER.md`
