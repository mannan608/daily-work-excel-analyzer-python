
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    UploadFile,
    HTTPException,
    status,
)

from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models import UploadBatch, UploadedFile
from app.schemas.upload import UploadBatchResponse
from app.services.upload_service import save_upload_file


router = APIRouter(
    prefix="/api/v1/uploads",
    tags=["Excel Upload Management"]
)


@router.post(
    "",
    response_model=UploadBatchResponse,
    status_code=status.HTTP_201_CREATED
)
async def upload_excel_files(
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db)
):

    if not files:
        raise HTTPException(
            status_code=400,
            detail="Please select at least one Excel file."
        )

    # Create batch
    batch = UploadBatch(
        status="pending",
        total_files=len(files)
    )

    db.add(batch)
    db.flush()

    saved_paths = []

    try:

        uploaded_count = 0
        failed_count = 0

        response_files = []

        for file in files:

            result = await save_upload_file(
                file,
                batch.batch_uuid
            )

            uploaded_file = UploadedFile(
                batch_id=batch.id,
                original_filename=result["original_filename"],
                storage_path=result["storage_path"],
                file_size=result["file_size"],
                file_hash=result["file_hash"],
                status=result["status"],
                error_message=result["error_message"],
            )

            db.add(uploaded_file)

            if result["status"] == "uploaded":

                uploaded_count += 1
                saved_paths.append(result["storage_path"])

            else:
                failed_count += 1

            response_files.append({
                "record": uploaded_file,
                "original_filename": result["original_filename"],
                "file_size": result["file_size"],
                "status": result["status"],
                "error_message": result["error_message"],
            })

        if uploaded_count == 0:
            batch.status = "failed"

        elif failed_count > 0:
            batch.status = "partially_failed"

        else:
            batch.status = "uploaded"

        db.commit()

        for item in response_files:
            db.refresh(item["record"])

        return {
            "id": batch.id,
            "batch_uuid": batch.batch_uuid,
            "status": batch.status,
            "total_files": batch.total_files,
            "uploaded_files": uploaded_count,
            "failed_files": failed_count,
            "files": [
                {
                    "id": item["record"].id,
                    "original_filename": item["original_filename"],
                    "file_size": item["file_size"],
                    "status": item["status"],
                    "error_message": item["error_message"],
                }
                for item in response_files
            ]
        }

    except Exception:

        db.rollback()

        from pathlib import Path

        for path in saved_paths:
            Path(path).unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail="Unable to process upload request."
        )
