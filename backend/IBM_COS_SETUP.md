# IBM Cloud Object Storage Setup Guide

See `IBM_SETUP.md` for a combined overview of IBM integrations.

## Your IBM Cloud Object Storage Credentials

**API Key**: `<your_api_key>`  
**Resource Instance ID**: `<resource_instance_id>`  
**Endpoints URL**: `https://control.cloud-object-storage.cloud.ibm.com/v2/endpoints`  
**Service ID**: `<service_id>`

## Quick Setup

### 1. Determine Your Endpoint

IBM Cloud Object Storage has different endpoints based on region and resiliency. Common endpoints:

**US Cross Region**:
- Public: `s3.us.cloud-object-storage.appdomain.cloud`
- Private: `s3.private.us.cloud-object-storage.appdomain.cloud`

**US South Regional**:
- Public: `s3.us-south.cloud-object-storage.appdomain.cloud`
- Private: `s3.private.us-south.cloud-object-storage.appdomain.cloud`

**US East Regional**:
- Public: `s3.us-east.cloud-object-storage.appdomain.cloud`

### 2. Get HMAC Credentials (Recommended for S3 Compatibility)

IBM COS can be accessed via:
1. **IAM API Key** (what you have)
2. **HMAC Credentials** (S3-compatible, recommended for our backend)

To get HMAC credentials:
1. Go to IBM Cloud Console
2. Navigate to your Cloud Object Storage instance
3. Go to "Service Credentials"
4. Create new credential with "Include HMAC Credential" checked
5. You'll get `access_key_id` and `secret_access_key`

### 3. Add to `.env` File

**Option A: Using HMAC Credentials (Recommended)**

If you have HMAC credentials:
```env
# IBM Cloud Object Storage Configuration
STORAGE_PROVIDER=ibm
IBM_COS_ENDPOINT=https://s3.us.cloud-object-storage.appdomain.cloud
IBM_COS_ACCESS_KEY=your_hmac_access_key_id
IBM_COS_SECRET_KEY=your_hmac_secret_access_key
IBM_COS_BUCKET_NAME=your_bucket_name
```

**Option B: Using IAM API Key (Current)**

With your current credentials:
```env
# IBM Cloud Object Storage Configuration
STORAGE_PROVIDER=ibm
IBM_COS_ENDPOINT=https://s3.us.cloud-object-storage.appdomain.cloud
IBM_COS_API_KEY=<your_api_key>
IBM_COS_RESOURCE_INSTANCE_ID=<resource_instance_id>
IBM_COS_BUCKET_NAME=your_bucket_name
```

**Note**: The current backend implementation uses HMAC credentials (S3-compatible). You'll need to either:
1. Generate HMAC credentials (recommended), OR
2. Update the backend code to support IAM API Key authentication

### 4. Create a Bucket

If you haven't created a bucket yet:

```bash
# Using IBM Cloud CLI
ibmcloud cos bucket-create --bucket your-bucket-name --ibm-service-instance-id <resource_instance_id> --region us-south
```

Or via IBM Cloud Console:
1. Go to your Cloud Object Storage instance
2. Click "Create bucket"
3. Choose "Custom bucket"
4. Select resiliency (Regional recommended)
5. Select location (us-south recommended)
6. Name your bucket (e.g., "VideoReport-videos")

## Complete Credentials Reference

```json
{
    "apikey": "<your_api_key>",
    "endpoints": "https://control.cloud-object-storage.cloud.ibm.com/v2/endpoints",
    "iam_apikey_description": "Auto-generated for key <resource_key_crn>",
    "iam_apikey_id": "<api_key_id>",
    "iam_apikey_name": "<api_key_name>",
    "iam_role_crn": "<iam_role_crn>",
    "iam_serviceid_crn": "<service_id_crn>",
    "resource_instance_id": "<resource_instance_id>"
}
```

## Getting HMAC Credentials

### Via IBM Cloud Console

1. Go to https://cloud.ibm.com/resources
2. Find your Cloud Object Storage instance
3. Click on it to open
4. Go to "Service credentials" in left menu
5. Click "New credential"
6. Name it (e.g., "HMAC-credentials")
7. **Important**: Check "Include HMAC Credential"
8. Click "Add"
9. View the credential and copy the HMAC keys:

```json
{
    "apikey": "...",
    "cos_hmac_keys": {
        "access_key_id": "xxxxxxxxxxxxx",
        "secret_access_key": "yyyyyyyyyyyyyyy"
    },
    ...
}
```

### Via IBM Cloud CLI

```bash
# Create service key with HMAC
ibmcloud resource service-key-create hmac-key Writer \
  --instance-name "your-cos-instance-name" \
  --parameters '{"HMAC":true}'

# View the key
ibmcloud resource service-key hmac-key
```

## Testing Your Connection

### Using curl (with HMAC credentials)

```bash
# List buckets
curl -X GET \
  https://s3.us.cloud-object-storage.appdomain.cloud/ \
  -H "Authorization: AWS4-HMAC-SHA256 ..." \
  # (AWS Signature V4 required)
```

### Using Python (ibm-cos-sdk)

```python
import ibm_boto3
from ibm_botocore.client import Config

# Using HMAC credentials
cos = ibm_boto3.client(
    's3',
    aws_access_key_id='your_access_key_id',
    aws_secret_access_key='your_secret_access_key',
    endpoint_url='https://s3.us.cloud-object-storage.appdomain.cloud'
)

# List buckets
response = cos.list_buckets()
print(response)
```

## Usage with Backend API

Once configured, use the block storage endpoint:

```bash
# Upload video to IBM COS first (via IBM Cloud Console or CLI)
# Then process it:

curl -X POST "http://localhost:8005/api/videos/block-storage" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://s3.us.cloud-object-storage.appdomain.cloud/your-bucket/video.mp4",
    "title": "My Video",
    "transcription_provider": "ibm"
  }'
```

## Bucket Organization

Recommended structure:
```
your-bucket/
├── videos/              # Original videos from App Studio
│   └── meeting-2026-01-26.mp4
├── audio/               # Extracted audio (uploaded by backend)
│   └── audio_1.wav
└── transcriptions/      # Transcription text files (uploaded by backend)
    └── transcription_1.txt
```

## Pricing

IBM Cloud Object Storage pricing:
- **Standard Storage**: $0.023 per GB/month
- **Vault Storage**: $0.005 per GB/month (for archival)
- **Cold Vault**: $0.002 per GB/month (for long-term archival)
- **Data Retrieval**: $0.01 per GB (Standard)
- **Public Outbound**: $0.09 per GB

**Free Tier**: 25 GB storage per month

## Security Best Practices

1. **Use HMAC Credentials** for S3 compatibility
2. **Enable encryption** at rest and in transit
3. **Use private endpoints** when possible
4. **Set bucket policies** to restrict access
5. **Enable versioning** for important data
6. **Monitor access logs**
7. **Rotate credentials** regularly

## Troubleshooting

### "Access Denied" Error
- Verify HMAC credentials are correct
- Check bucket policy allows your service ID
- Ensure bucket exists and name is correct

### "Endpoint Not Found" Error
- Verify endpoint URL matches your bucket's region
- Check if using public vs private endpoint correctly

### "Signature Mismatch" Error
- Verify access key and secret key are correct
- Check system time is synchronized (AWS Signature V4 requirement)

## Advanced Configuration

### Enable Versioning

```bash
ibmcloud cos bucket-versioning-put --bucket your-bucket-name --versioning-configuration Status=Enabled
```

### Set Bucket Policy

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "IBM": ["<service_id>"]
      },
      "Action": ["s3:*"],
      "Resource": ["arn:aws:s3:::your-bucket-name/*"]
    }
  ]
}
```

### Enable Lifecycle Rules

Automatically archive or delete old files:

```bash
ibmcloud cos bucket-lifecycle-put --bucket your-bucket-name \
  --lifecycle-configuration file://lifecycle.json
```

## Monitoring

Monitor your IBM COS usage:
1. Go to IBM Cloud Console
2. Navigate to your COS instance
3. View "Usage" tab
4. Set up alerts for storage limits

## Documentation Links

- **IBM COS Documentation**: https://cloud.ibm.com/docs/cloud-object-storage
- **S3 API Compatibility**: https://cloud.ibm.com/docs/cloud-object-storage?topic=cloud-object-storage-compatibility-api
- **HMAC Credentials**: https://cloud.ibm.com/docs/cloud-object-storage?topic=cloud-object-storage-uhc-hmac-credentials-main
- **Python SDK**: https://github.com/IBM/ibm-cos-sdk-python

## Next Steps

1. ✅ Generate HMAC credentials (recommended)
2. ✅ Create a bucket for videos
3. ✅ Add credentials to `.env`
4. ✅ Test connection with sample file
5. ✅ Upload test video to bucket
6. ✅ Process via backend API

## Support

For IBM Cloud Object Storage support:
- **IBM Cloud Support**: https://cloud.ibm.com/unifiedsupport/supportcenter
- **Documentation**: https://cloud.ibm.com/docs/cloud-object-storage
- **Community**: https://community.ibm.com/community/user/cloud/home

---

**Last Updated**: January 26, 2026  
**Service Name**: `<service_name>`  
**Instance ID**: `<resource_instance_id>`
