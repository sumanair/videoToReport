import aiohttp
import asyncio
import os
import logging
from typing import Optional, Literal
from urllib.parse import urlparse
from app.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)

# Storage provider type
StorageProvider = Literal["azure", "ibm", "s3"]


async def download_from_block_storage(
    url: str,
    video_id: int,
    timeout: int = 300
) -> dict:
    """
    Download video from block storage URL.
    Supports Azure Blob Storage, IBM Cloud Object Storage, and generic S3-compatible storage.
    
    Args:
        url: Block storage URL to the video file
        video_id: Video ID for naming the downloaded file
        timeout: Download timeout in seconds (default 5 minutes)
    
    Returns:
        dict with file_path and title
    """
    logger.info(f"Starting block storage download for video_id={video_id}, url={url}")
    
    video_dir = os.path.join(settings.upload_dir, "videos")
    os.makedirs(video_dir, exist_ok=True)
    
    # Extract filename from URL or use default
    url_parts = url.split('/')
    original_filename = url_parts[-1] if url_parts else f"video_{video_id}"
    
    # Get file extension from URL or default to .mp4
    file_ext = os.path.splitext(original_filename)[1].lower()
    if not file_ext or file_ext not in ['.mp4', '.avi', '.mov', '.mkv', '.webm', '.m4v', '.wmv']:
        file_ext = '.mp4'
    
    output_filename = f"blockstorage_{video_id}{file_ext}"
    output_path = os.path.join(video_dir, output_filename)
    
    try:
        # Download file with streaming to handle large files
        async with aiohttp.ClientSession() as session:
            logger.info(f"Initiating HTTP request to {url}")
            
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=timeout)) as response:
                if response.status != 200:
                    raise Exception(f"Failed to download from block storage. HTTP {response.status}: {response.reason}")
                
                # Get content length if available
                content_length = response.headers.get('Content-Length')
                if content_length:
                    logger.info(f"Downloading {int(content_length) / (1024*1024):.2f} MB")
                
                # Stream download to file
                downloaded_bytes = 0
                chunk_size = 1024 * 1024  # 1MB chunks
                
                with open(output_path, 'wb') as f:
                    async for chunk in response.content.iter_chunked(chunk_size):
                        f.write(chunk)
                        downloaded_bytes += len(chunk)
                        
                        # Log progress every 10MB
                        if downloaded_bytes % (10 * 1024 * 1024) < chunk_size:
                            logger.info(f"Downloaded {downloaded_bytes / (1024*1024):.2f} MB")
                
                logger.info(f"Download complete: {downloaded_bytes / (1024*1024):.2f} MB")
        
        # Verify file was created
        if not os.path.exists(output_path):
            raise Exception(f"Video file not created at {output_path}")
        
        file_size = os.path.getsize(output_path)
        if file_size == 0:
            raise Exception("Downloaded file is empty")
        
        logger.info(f"Video file created: {output_path}, size={file_size} bytes")
        
        # Extract title from filename (remove extension and video_id prefix)
        title = os.path.splitext(original_filename)[0]
        
        return {
            'file_path': output_path,
            'title': title,
            'filename': original_filename,
            'size': file_size
        }
        
    except aiohttp.ClientError as e:
        logger.error(f"Network error downloading from block storage: {str(e)}")
        raise Exception(f"Failed to download from block storage: Network error - {str(e)}")
    except asyncio.TimeoutError:
        logger.error(f"Timeout downloading from block storage after {timeout}s")
        raise Exception(f"Download timeout after {timeout} seconds")
    except Exception as e:
        logger.error(f"Error downloading from block storage: {str(e)}")
        # Clean up partial download
        if os.path.exists(output_path):
            try:
                os.remove(output_path)
            except:
                pass
        raise Exception(f"Failed to download from block storage: {str(e)}")


def validate_block_storage_url(url: str) -> bool:
    """
    Validate if the URL appears to be a valid block storage URL.
    
    Args:
        url: URL to validate
    
    Returns:
        bool: True if URL appears valid
    """
    if not url or not isinstance(url, str):
        return False
    
    # Check if it's a valid HTTP/HTTPS URL
    if not url.startswith(('http://', 'https://')):
        return False
    
    # Check if URL has a path component
    if len(url.split('/')) < 4:
        return False
    
    return True

async def upload_to_block_storage(
    file_path: str,
    destination_key: str,
    provider: StorageProvider = "azure",
    content_type: Optional[str] = None
) -> str:
    """
    Upload file to block storage.
    
    Args:
        file_path: Local file path to upload
        destination_key: Destination path/key in block storage (e.g., "audio/audio_123.wav")
        provider: Storage provider ("azure", "ibm", or "s3")
        content_type: MIME type of the file (auto-detected if not provided)
    
    Returns:
        str: Public URL to the uploaded file
    """
    if not os.path.exists(file_path):
        raise Exception(f"File not found: {file_path}")
    
    # Auto-detect content type if not provided
    if not content_type:
        ext = os.path.splitext(file_path)[1].lower()
        content_type_map = {
            '.wav': 'audio/wav',
            '.mp3': 'audio/mpeg',
            '.mp4': 'video/mp4',
            '.txt': 'text/plain',
            '.json': 'application/json'
        }
        content_type = content_type_map.get(ext, 'application/octet-stream')
    
    logger.info(f"Uploading {file_path} to {provider} storage as {destination_key}")
    
    if provider == "azure":
        return await _upload_to_azure_blob(file_path, destination_key, content_type)
    elif provider == "ibm":
        return await _upload_to_ibm_cos(file_path, destination_key, content_type)
    elif provider == "s3":
        return await _upload_to_s3(file_path, destination_key, content_type)
    else:
        raise Exception(f"Unsupported storage provider: {provider}")


async def _upload_to_azure_blob(
    file_path: str,
    destination_key: str,
    content_type: str
) -> str:
    """Upload file to Azure Blob Storage."""
    try:
        from azure.storage.blob.aio import BlobServiceClient
        from azure.storage.blob import ContentSettings, generate_blob_sas, BlobSasPermissions
        from datetime import datetime, timedelta
        
        connection_string = settings.azure_storage_connection_string
        container_name = settings.azure_storage_container_name
        
        if not connection_string or not container_name:
            raise Exception("Azure Blob Storage credentials not configured")
        
        async with BlobServiceClient.from_connection_string(connection_string) as blob_service_client:
            blob_client = blob_service_client.get_blob_client(
                container=container_name,
                blob=destination_key
            )
            
            with open(file_path, 'rb') as data:
                await blob_client.upload_blob(
                    data,
                    overwrite=True,
                    content_settings=ContentSettings(content_type=content_type)
                )
            
            blob_url = blob_client.url
            if settings.azure_blob_sas_enabled:
                parts = _parse_azure_connection_string(connection_string)
                sas = generate_blob_sas(
                    account_name=parts.get("AccountName", ""),
                    container_name=container_name,
                    blob_name=destination_key,
                    account_key=parts.get("AccountKey", ""),
                    permission=BlobSasPermissions(read=True),
                    expiry=datetime.utcnow() + timedelta(hours=settings.azure_blob_sas_ttl_hours),
                )
                blob_url = f"{blob_url}?{sas}"
            logger.info(f"Uploaded to Azure Blob Storage: {blob_url}")
            return blob_url
            
    except ImportError:
        raise Exception("Azure Storage SDK not installed. Run: pip install azure-storage-blob")
    except Exception as e:
        logger.error(f"Azure Blob upload error: {str(e)}")
        raise Exception(f"Failed to upload to Azure Blob Storage: {str(e)}")


def _parse_azure_connection_string(connection_string: str) -> dict:
    parts = {}
    for chunk in connection_string.split(";"):
        if "=" in chunk:
            key, value = chunk.split("=", 1)
            parts[key] = value
    return parts


def maybe_add_azure_sas(url: str) -> str:
    """Return a SAS URL for Azure Blob if enabled and URL has no query string."""
    if not url or not settings.azure_blob_sas_enabled:
        return url
    parsed = urlparse(url)
    if parsed.query:
        return url
    connection_string = settings.azure_storage_connection_string
    container_name = settings.azure_storage_container_name
    if not connection_string or not container_name:
        return url
    try:
        from azure.storage.blob import generate_blob_sas, BlobSasPermissions
        from datetime import datetime, timedelta

        parts = _parse_azure_connection_string(connection_string)
        account_name = parts.get("AccountName", "")
        account_key = parts.get("AccountKey", "")
        if not account_name or not account_key:
            return url

        path = parsed.path.lstrip("/")
        if path.startswith(f"{container_name}/"):
            blob_name = path[len(container_name) + 1:]
        else:
            blob_name = path

        sas = generate_blob_sas(
            account_name=account_name,
            container_name=container_name,
            blob_name=blob_name,
            account_key=account_key,
            permission=BlobSasPermissions(read=True),
            expiry=datetime.utcnow() + timedelta(hours=settings.azure_blob_sas_ttl_hours),
        )
        return f"{url}?{sas}"
    except Exception:
        return url


async def _upload_to_ibm_cos(
    file_path: str,
    destination_key: str,
    content_type: str
) -> str:
    """Upload file to IBM Cloud Object Storage (S3-compatible)."""
    try:
        import aioboto3
        
        # IBM COS uses S3-compatible API
        endpoint_url = settings.ibm_cos_endpoint
        access_key = settings.ibm_cos_access_key
        secret_key = settings.ibm_cos_secret_key
        bucket_name = settings.ibm_cos_bucket_name
        
        if not all([endpoint_url, access_key, secret_key, bucket_name]):
            raise Exception("IBM Cloud Object Storage credentials not configured")
        
        session = aioboto3.Session()
        async with session.client(
            's3',
            endpoint_url=endpoint_url,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key
        ) as s3_client:
            with open(file_path, 'rb') as data:
                await s3_client.put_object(
                    Bucket=bucket_name,
                    Key=destination_key,
                    Body=data,
                    ContentType=content_type
                )
            
            # Construct public URL
            file_url = f"{endpoint_url}/{bucket_name}/{destination_key}"
            logger.info(f"Uploaded to IBM COS: {file_url}")
            return file_url
            
    except ImportError:
        raise Exception("aioboto3 not installed. Run: pip install aioboto3")
    except Exception as e:
        logger.error(f"IBM COS upload error: {str(e)}")
        raise Exception(f"Failed to upload to IBM Cloud Object Storage: {str(e)}")


async def _upload_to_s3(
    file_path: str,
    destination_key: str,
    content_type: str
) -> str:
    """Upload file to generic S3-compatible storage."""
    try:
        import aioboto3
        
        endpoint_url = settings.s3_endpoint_url
        access_key = settings.s3_access_key
        secret_key = settings.s3_secret_key
        bucket_name = settings.s3_bucket_name
        region = settings.s3_region or 'us-east-1'
        
        if not all([access_key, secret_key, bucket_name]):
            raise Exception("S3 credentials not configured")
        
        session = aioboto3.Session()
        client_kwargs = {
            'aws_access_key_id': access_key,
            'aws_secret_access_key': secret_key,
            'region_name': region
        }
        
        if endpoint_url:
            client_kwargs['endpoint_url'] = endpoint_url
        
        async with session.client('s3', **client_kwargs) as s3_client:
            with open(file_path, 'rb') as data:
                await s3_client.put_object(
                    Bucket=bucket_name,
                    Key=destination_key,
                    Body=data,
                    ContentType=content_type
                )
            
            # Construct public URL
            if endpoint_url:
                file_url = f"{endpoint_url}/{bucket_name}/{destination_key}"
            else:
                file_url = f"https://{bucket_name}.s3.{region}.amazonaws.com/{destination_key}"
            
            logger.info(f"Uploaded to S3: {file_url}")
            return file_url
            
    except ImportError:
        raise Exception("aioboto3 not installed. Run: pip install aioboto3")
    except Exception as e:
        logger.error(f"S3 upload error: {str(e)}")
        raise Exception(f"Failed to upload to S3: {str(e)}")


async def delete_local_file(file_path: str) -> bool:
    """
    Safely delete a local file.
    
    Args:
        file_path: Path to file to delete
    
    Returns:
        bool: True if deleted successfully, False otherwise
    """
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            logger.info(f"Deleted local file: {file_path}")
            return True
        else:
            logger.warning(f"File not found for deletion: {file_path}")
            return False
    except Exception as e:
        logger.error(f"Error deleting file {file_path}: {str(e)}")
        return False


async def delete_from_block_storage_url(
    file_url: str,
    provider: StorageProvider = "ibm"
) -> bool:
    """
    Delete a file from block storage using its URL.
    Best-effort: returns False if it can't be deleted, but will not raise for missing objects.
    """
    if not file_url:
        return False

    if provider != "ibm":
        logger.info(f"Delete from block storage not implemented for provider: {provider}")
        return False

    endpoint_url = settings.ibm_cos_endpoint.rstrip("/")
    bucket_name = settings.ibm_cos_bucket_name

    if not endpoint_url or not bucket_name:
        logger.warning("IBM COS delete skipped: missing endpoint or bucket name")
        return False

    prefix = f"{endpoint_url}/{bucket_name}/"
    if not file_url.startswith(prefix):
        logger.warning(f"IBM COS delete skipped: URL does not match expected prefix: {file_url}")
        return False

    object_key = file_url[len(prefix):]
    if not object_key:
        logger.warning("IBM COS delete skipped: empty object key")
        return False

    return await delete_from_block_storage_key(object_key, provider=provider)


async def delete_from_block_storage_key(
    object_key: str,
    provider: StorageProvider = "ibm"
) -> bool:
    """
    Delete a file from block storage using its object key.
    Best-effort: returns False if it can't be deleted, but will not raise for missing objects.
    """
    if provider != "ibm":
        logger.info(f"Delete from block storage not implemented for provider: {provider}")
        return False

    try:
        import aioboto3
        from botocore.exceptions import ClientError

        endpoint_url = settings.ibm_cos_endpoint
        access_key = settings.ibm_cos_access_key
        secret_key = settings.ibm_cos_secret_key
        bucket_name = settings.ibm_cos_bucket_name

        if not all([endpoint_url, access_key, secret_key, bucket_name]):
            logger.warning("IBM COS delete skipped: credentials not configured")
            return False

        session = aioboto3.Session()
        async with session.client(
            "s3",
            endpoint_url=endpoint_url,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key
        ) as s3_client:
            try:
                await s3_client.delete_object(Bucket=bucket_name, Key=object_key)
                logger.info(f"Deleted from IBM COS: {object_key}")
                return True
            except ClientError as e:
                error_code = e.response.get("Error", {}).get("Code", "")
                if error_code in {"NoSuchKey", "NoSuchBucket"}:
                    logger.info(f"IBM COS object not found (ok to ignore): {object_key}")
                    return False
                raise
    except Exception as e:
        logger.error(f"IBM COS delete error: {str(e)}")
        return False
