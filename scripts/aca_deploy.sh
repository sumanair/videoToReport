#!/usr/bin/env bash
set -euo pipefail

# Azure Container Apps deployment script (PoC)
# Fill in the required values below, then run:
#   chmod +x scripts/aca_deploy.sh
#   ./scripts/aca_deploy.sh

# ---------- Required ----------
RG="VideoReport-poc-rg"
LOCATION="eastus"
APP_ENV="VideoReport-poc-env"
APP_NAME="VideoReport-backend"
ACR_NAME="VideoReportpocacr$RANDOM"

OPENAI_PROVIDER="azure"
AZURE_OPENAI_API_KEY="<your_azure_openai_api_key>"
AZURE_OPENAI_ENDPOINT="https://<your-resource>.cognitiveservices.azure.com/"
AZURE_OPENAI_DEPLOYMENT_NAME="<your_azure_openai_deployment>"
AZURE_OPENAI_API_VERSION="2024-02-15-preview"

AZURE_SPEECH_KEY="<your_azure_speech_key>"
AZURE_SPEECH_REGION="<your_azure_speech_region>"
AZURE_SPEECH_BATCH_DIARIZATION_ENABLED="true"

DATABASE_URL="mssql+pyodbc://<db_user>:<db_password>@<db_host>:1433/<db_name>?driver=ODBC+Driver+18+for+SQL+Server"

UPLOAD_DIR="./uploads"
AUDIO_PREPROCESSING_ENABLED="false"
AUDIO_FFMPEG_THREADS="0"
AUDIO_FFPROBE_ENABLED="true"

STORAGE_PROVIDER="azure"
BLOB_UPLOADS_ENABLED="true"
LOCAL_CLEANUP_ENABLED="true"
AZURE_STORAGE_CONNECTION_STRING="DefaultEndpointsProtocol=https;AccountName=<storage_account>;AccountKey=<storage_key>;EndpointSuffix=core.windows.net"
AZURE_STORAGE_CONTAINER_NAME="<storage_container>"
AZURE_BLOB_SAS_ENABLED="true"
AZURE_BLOB_SAS_TTL_HOURS="24"

S2T_AUTH_ENABLED="false"
S2T_BEARER_TOKEN="<your_random_token>"

# ---------- Create resources ----------
az group create -n "$RG" -l "$LOCATION"
az acr create -n "$ACR_NAME" -g "$RG" --sku Basic
az acr login -n "$ACR_NAME"

# Build and push backend image (run from repo root)
az acr build -t VideoReport-backend:latest -r "$ACR_NAME" ./backend

# Create Container Apps environment
az containerapp env create -n "$APP_ENV" -g "$RG" -l "$LOCATION"

# Deploy Container App
az containerapp create \
  -n "$APP_NAME" \
  -g "$RG" \
  --environment "$APP_ENV" \
  --image "$ACR_NAME.azurecr.io/VideoReport-backend:latest" \
  --ingress external \
  --target-port 8005 \
  --min-replicas 0 \
  --max-replicas 1 \
  --cpu 0.5 \
  --memory 1.0Gi \
  --env-vars \
    OPENAI_PROVIDER="$OPENAI_PROVIDER" \
    AZURE_OPENAI_API_KEY="$AZURE_OPENAI_API_KEY" \
    AZURE_OPENAI_ENDPOINT="$AZURE_OPENAI_ENDPOINT" \
    AZURE_OPENAI_DEPLOYMENT_NAME="$AZURE_OPENAI_DEPLOYMENT_NAME" \
    AZURE_OPENAI_API_VERSION="$AZURE_OPENAI_API_VERSION" \
    AZURE_SPEECH_KEY="$AZURE_SPEECH_KEY" \
    AZURE_SPEECH_REGION="$AZURE_SPEECH_REGION" \
    AZURE_SPEECH_BATCH_DIARIZATION_ENABLED="$AZURE_SPEECH_BATCH_DIARIZATION_ENABLED" \
    DATABASE_URL="$DATABASE_URL" \
    UPLOAD_DIR="$UPLOAD_DIR" \
    AUDIO_PREPROCESSING_ENABLED="$AUDIO_PREPROCESSING_ENABLED" \
    AUDIO_FFMPEG_THREADS="$AUDIO_FFMPEG_THREADS" \
    AUDIO_FFPROBE_ENABLED="$AUDIO_FFPROBE_ENABLED" \
    STORAGE_PROVIDER="$STORAGE_PROVIDER" \
    BLOB_UPLOADS_ENABLED="$BLOB_UPLOADS_ENABLED" \
    LOCAL_CLEANUP_ENABLED="$LOCAL_CLEANUP_ENABLED" \
    AZURE_STORAGE_CONNECTION_STRING="$AZURE_STORAGE_CONNECTION_STRING" \
    AZURE_STORAGE_CONTAINER_NAME="$AZURE_STORAGE_CONTAINER_NAME" \
    AZURE_BLOB_SAS_ENABLED="$AZURE_BLOB_SAS_ENABLED" \
    AZURE_BLOB_SAS_TTL_HOURS="$AZURE_BLOB_SAS_TTL_HOURS" \
    S2T_AUTH_ENABLED="$S2T_AUTH_ENABLED" \
    S2T_BEARER_TOKEN="$S2T_BEARER_TOKEN"

FQDN=$(az containerapp show -n "$APP_NAME" -g "$RG" --query properties.configuration.ingress.fqdn -o tsv)
echo "Deployed. Public URL: https://$FQDN"
