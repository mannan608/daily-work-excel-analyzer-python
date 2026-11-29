
import hashlib
import uuid
import zipfile

from pathlib import Path

from fastapi import UploadFile
from openpyxl import load_workbook

from app.core.config import settings


async def save_upload_file(
    file: UploadFile,
    batch_uuid: uuid.UUID
) -> dict:

    original_filename = Path(
        file.filename or "unnamed.xlsx"
    ).name[:255]

    max_size = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    upload_directory = (
        Path(settings.UPLOAD_DIR).resolve()
        / str(batch_uuid)
    )

    upload_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    file_uuid = uuid.uuid4().hex

    temp_path = upload_directory / f".{file_uuid}.tmp"

    final_path = upload_directory / f"{file_uuid}.xlsx"

    file_hash = hashlib.sha256()

    file_size = 0
    error_message = None
    storage_path = None

    extension = Path(original_filename).suffix.lower()

    if extension != ".xlsx":
        error_message = "Only .xlsx files are supported."

    try:

        with open(temp_path, "wb") as destination:

            while True:

                chunk = await file.read(1024 * 1024)

                if not chunk:
                    break

                file_size += len(chunk)

                file_hash.update(chunk)

                if file_size > max_size:
                    error_message = (
                        f"File exceeds maximum size of "
                        f"{settings.MAX_UPLOAD_SIZE_MB} MB."
                    )

                if error_message is None:
                    destination.write(chunk)

        if file_size == 0:
            error_message = "Uploaded file is empty."

        # Validate actual Excel content
        if error_message is None:

            if not zipfile.is_zipfile(temp_path):
                error_message = "Invalid Excel workbook."

            else:

                try:
                    with zipfile.ZipFile(temp_path) as archive:
                        if "xl/workbook.xml" not in archive.namelist():
                            error_message = "Invalid Excel workbook."

                        elif sum(
                            item.file_size
                            for item in archive.infolist()
                        ) > 500 * 1024 * 1024:
                            error_message = "Excel workbook is too large after decompression."

                except Exception:
                    error_message = "Unable to validate Excel workbook."

        if error_message is None:

            try:
                workbook = load_workbook(
                    temp_path,
                    read_only=True,
                    data_only=True
                )

                if not workbook.sheetnames:
                    error_message = "Workbook has no worksheets."

                workbook.close()

            except Exception:
                error_message = "Excel workbook is corrupted or invalid."

        if error_message is None:

            temp_path.replace(final_path)

            storage_path = str(final_path)

        else:

            temp_path.unlink(missing_ok=True)

        return {
            "original_filename": original_filename,
            "storage_path": storage_path,
            "file_size": file_size,
            "file_hash": file_hash.hexdigest(),
            "status": (
                "uploaded"
                if error_message is None
                else "failed"
            ),
            "error_message": error_message,
        }

    except Exception:
        temp_path.unlink(missing_ok=True)
        raise

    finally:
        await file.close()
