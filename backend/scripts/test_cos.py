import asyncio
import os
import sys
import tempfile
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from app.config import get_settings
from app.services.block_storage import upload_to_block_storage


async def main() -> int:
    settings = get_settings()

    missing = []
    if not settings.ibm_cos_endpoint:
        missing.append("IBM_COS_ENDPOINT")
    if not settings.ibm_cos_access_key:
        missing.append("IBM_COS_ACCESS_KEY")
    if not settings.ibm_cos_secret_key:
        missing.append("IBM_COS_SECRET_KEY")
    if not settings.ibm_cos_bucket_name:
        missing.append("IBM_COS_BUCKET_NAME")

    if missing:
        print(f"Missing required settings: {', '.join(missing)}")
        return 1

    timestamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    destination_key = f"cos-test/cos_test_{timestamp}.txt"

    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        f.write(f"cos connectivity test at {timestamp}\n")
        temp_path = f.name

    try:
        print("Uploading test file to IBM COS...")
        url = await upload_to_block_storage(
            temp_path,
            destination_key,
            provider="ibm",
            content_type="text/plain",
        )
        print(f"Upload OK: {url}")
        return 0
    except Exception as e:
        print(f"Upload FAILED: {e}")
        return 2
    finally:
        try:
            os.remove(temp_path)
        except Exception:
            pass


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
