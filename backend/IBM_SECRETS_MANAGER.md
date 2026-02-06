# IBM Secrets Manager Integration Guide

See `IBM_SETUP.md` for a combined overview of IBM integrations.

## Your Secret Configuration

**Secret Name**: `<secret_name>`  
**Secret Type**: Service credentials  
**Secret ID**: `<secret_id>`  
**Secrets Manager Endpoint**: `https://<instance_id>.private.<region>.secrets-manager.appdomain.cloud`

## Overview

Your IBM Cloud Object Storage credentials are securely stored in IBM Secrets Manager. This is a best practice for production deployments as it:
- Keeps credentials out of code and config files
- Enables credential rotation without code changes
- Provides audit logging of credential access
- Centralizes secret management

## Retrieving Your Secret

### Option 1: Using IBM Cloud CLI

```bash
# Set Secrets Manager endpoint
ibmcloud secrets-manager config set service-url \
  https://<instance_id>.private.<region>.secrets-manager.appdomain.cloud

# Get secret by ID
ibmcloud secrets-manager secret --id <secret_id>

# Get secret by name
ibmcloud secrets-manager secret-by-name \
  --secret-type service_credentials \
  --name <secret_name>
```

### Option 2: Using REST API

```bash
# Get IAM token first
IAM_TOKEN=$(ibmcloud iam oauth-tokens --output json | jq -r '.iam_token')

# Retrieve secret
curl -X GET \
  "https://<instance_id>.private.<region>.secrets-manager.appdomain.cloud/api/v2/secrets/<secret_id>" \
  -H "Authorization: Bearer $IAM_TOKEN" \
  -H "Accept: application/json"
```

### Option 3: Using Python SDK

```python
from ibm_cloud_sdk_core.authenticators import IAMAuthenticator
from ibm_secrets_manager_sdk.secrets_manager_v2 import *

# Authenticate
authenticator = IAMAuthenticator('your_ibm_cloud_api_key')

# Create Secrets Manager client
secrets_manager = SecretsManagerV2(
    authenticator=authenticator
)
secrets_manager.set_service_url(
    'https://<instance_id>.private.<region>.secrets-manager.appdomain.cloud'
)

# Get secret
secret = secrets_manager.get_secret(
    id='<secret_id>'
).get_result()

# Extract credentials
credentials = secret['resources'][0]['secret_data']
print(credentials)
```

## Integration with Backend

### Approach 1: Load at Startup (Recommended)

Update your backend to load secrets at startup:

```python
# backend/app/config.py

from pydantic_settings import BaseSettings
from functools import lru_cache
import os
import json

def load_ibm_cos_credentials():
    """Load IBM COS credentials from Secrets Manager"""
    try:
        from ibm_cloud_sdk_core.authenticators import IAMAuthenticator
        from ibm_secrets_manager_sdk.secrets_manager_v2 import SecretsManagerV2
        
        # Get IBM Cloud API key from environment
        ibm_api_key = os.getenv('IBM_CLOUD_API_KEY')
        if not ibm_api_key:
            return None
        
        # Create Secrets Manager client
        authenticator = IAMAuthenticator(ibm_api_key)
        secrets_manager = SecretsManagerV2(authenticator=authenticator)
        secrets_manager.set_service_url(
            'https://<instance_id>.private.<region>.secrets-manager.appdomain.cloud'
        )
        
        # Get secret
        secret = secrets_manager.get_secret(
            id='<secret_id>'
        ).get_result()
        
        # Extract credentials
        credentials = secret['resources'][0]['secret_data']
        return credentials
        
    except Exception as e:
        print(f"Error loading IBM COS credentials from Secrets Manager: {e}")
        return None

class Settings(BaseSettings):
    # ... existing settings ...
    
    # IBM Cloud API Key for Secrets Manager
    ibm_cloud_api_key: str = ""
    
    # IBM COS credentials (loaded from Secrets Manager or env vars)
    ibm_cos_endpoint: str = ""
    ibm_cos_access_key: str = ""
    ibm_cos_secret_key: str = ""
    ibm_cos_bucket_name: str = ""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # Try to load from Secrets Manager if IBM Cloud API key is provided
        if self.ibm_cloud_api_key and not self.ibm_cos_access_key:
            credentials = load_ibm_cos_credentials()
            if credentials:
                # Extract HMAC credentials if available
                if 'cos_hmac_keys' in credentials:
                    self.ibm_cos_access_key = credentials['cos_hmac_keys']['access_key_id']
                    self.ibm_cos_secret_key = credentials['cos_hmac_keys']['secret_access_key']
                
                # Set endpoint (you may need to determine this from the credentials)
                self.ibm_cos_endpoint = os.getenv('IBM_COS_ENDPOINT', 
                    'https://s3.us.cloud-object-storage.appdomain.cloud')
```

### Approach 2: Environment Variables (Current)

For now, manually retrieve the secret and add to `.env`:

```bash
# Get the secret
ibmcloud secrets-manager secret --id <secret_id> --output json > secret.json

# Extract HMAC credentials (if available)
# Then add to .env:
```

```env
# IBM Cloud API Key (for Secrets Manager access)
IBM_CLOUD_API_KEY=your_ibm_cloud_api_key

# Or manually set IBM COS credentials
IBM_COS_ENDPOINT=https://s3.us.cloud-object-storage.appdomain.cloud
IBM_COS_ACCESS_KEY=<from_secret>
IBM_COS_SECRET_KEY=<from_secret>
IBM_COS_BUCKET_NAME=your_bucket_name
```

## Required Dependencies

Add to `requirements.txt`:

```
ibm-secrets-manager-sdk>=2.0.0
ibm-cloud-sdk-core>=3.16.0
```

Install:
```bash
pip install ibm-secrets-manager-sdk ibm-cloud-sdk-core
```

## Security Best Practices

### 1. Use IAM API Key for Secrets Manager Access

Store only the IBM Cloud API Key in your environment:
```env
IBM_CLOUD_API_KEY=your_ibm_cloud_api_key
```

All other secrets are retrieved from Secrets Manager.

### 2. Use Private Endpoint

Your Secrets Manager uses a private endpoint (`.private.`), which is more secure:
```
https://<instance_id>.private.<region>.secrets-manager.appdomain.cloud
```

### 3. Rotate Credentials Regularly

With Secrets Manager, you can rotate credentials without changing code:
1. Update secret in Secrets Manager
2. Restart application to load new credentials

### 4. Enable Audit Logging

Monitor who accesses your secrets:
1. Go to IBM Cloud Console
2. Navigate to Secrets Manager
3. Enable Activity Tracker
4. Review access logs regularly

### 5. Use Secret Groups

Organize secrets by environment:
- `production-secrets`
- `staging-secrets`
- `development-secrets`

## Monitoring

### Check Secret Access

```bash
# View secret metadata
ibmcloud secrets-manager secret-metadata --id <secret_id>

# View secret versions
ibmcloud secrets-manager secret-versions --secret-id <secret_id>
```

### Set Up Alerts

Configure alerts for:
- Secret access from unexpected IPs
- Failed authentication attempts
- Secret rotation events

## Credential Rotation

### Manual Rotation

1. Generate new HMAC credentials in IBM COS
2. Update secret in Secrets Manager:
```bash
ibmcloud secrets-manager secret-version-create \
  --secret-id <secret_id> \
  --secret-version-prototype '{"secret_data": {...}}'
```
3. Restart backend application

### Automatic Rotation (Future Enhancement)

Implement automatic credential rotation:
1. Set up rotation policy in Secrets Manager
2. Configure webhook to notify backend
3. Backend reloads credentials on notification

## Troubleshooting

### "Unauthorized" Error

- Verify IBM Cloud API key has access to Secrets Manager
- Check IAM policies allow `secrets-manager.secret.read`

### "Secret Not Found" Error

- Verify secret ID is correct: `<secret_id>`
- Check secret exists in Secrets Manager console

### "Network Error" Error

- Verify network can reach private endpoint
- Check if running in IBM Cloud (private endpoint requires IBM Cloud network)
- Use public endpoint if running outside IBM Cloud

## Documentation Links

- **Secrets Manager Docs**: https://cloud.ibm.com/docs/secrets-manager
- **Python SDK**: https://github.com/IBM/secrets-manager-python-sdk
- **API Reference**: https://cloud.ibm.com/apidocs/secrets-manager
- **Best Practices**: https://cloud.ibm.com/docs/secrets-manager?topic=secrets-manager-best-practices

## Example: Complete Integration

```python
# backend/app/services/secrets_manager.py

from ibm_cloud_sdk_core.authenticators import IAMAuthenticator
from ibm_secrets_manager_sdk.secrets_manager_v2 import SecretsManagerV2
import os
import logging

logger = logging.getLogger(__name__)

class SecretsManagerClient:
    def __init__(self):
        self.api_key = os.getenv('IBM_CLOUD_API_KEY')
        self.endpoint = 'https://<instance_id>.private.<region>.secrets-manager.appdomain.cloud'
        self.client = None
        
        if self.api_key:
            self._initialize_client()
    
    def _initialize_client(self):
        try:
            authenticator = IAMAuthenticator(self.api_key)
            self.client = SecretsManagerV2(authenticator=authenticator)
            self.client.set_service_url(self.endpoint)
            logger.info("Secrets Manager client initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Secrets Manager client: {e}")
    
    def get_ibm_cos_credentials(self):
        """Get IBM COS credentials from Secrets Manager"""
        if not self.client:
            logger.warning("Secrets Manager client not initialized")
            return None
        
        try:
            secret = self.client.get_secret(
                id='<secret_id>'
            ).get_result()
            
            credentials = secret['resources'][0]['secret_data']
            logger.info("Successfully retrieved IBM COS credentials")
            return credentials
            
        except Exception as e:
            logger.error(f"Failed to retrieve IBM COS credentials: {e}")
            return None

# Usage
secrets_client = SecretsManagerClient()
cos_credentials = secrets_client.get_ibm_cos_credentials()
```

## Next Steps

1. ✅ Secret stored in Secrets Manager
2. ⬜ Add IBM Cloud API key to `.env`
3. ⬜ Install Secrets Manager SDK
4. ⬜ Update backend to load from Secrets Manager
5. ⬜ Test credential retrieval
6. ⬜ Deploy to production

---

**Last Updated**: January 26, 2026  
**Secret ID**: <secret_id>  
**Secrets Manager Instance**: <instance_id>
