
from pathlib import Path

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
from app.services.worksheet_service import discover_worksheets


router = APIRouter(
    prefix="/api/v1/uploads",
    tags=["Excel Upload Management"]
)


# =========================================================
# Upload Multiple Excel Files
# =========================================================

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
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please select at least one Excel file."
        )

    batch = UploadBatch(
        status="pending",
        total_files=len(files)
    )

    saved_paths = []

    try:

        db.add(batch)
        db.flush()

        uploaded_count = 0
        failed_count = 0
        response_files = []

        for file in files:

            result = await save_upload_file(
                file=file,
                batch_uuid=batch.batch_uuid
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
            db.flush()

            if result["status"] == "uploaded":
                uploaded_count += 1

                if result["storage_path"]:
                    saved_paths.append(result["storage_path"])

            else:
                failed_count += 1

            response_files.append({
                "id": uploaded_file.id,
                "original_filename": uploaded_file.original_filename,
                "file_size": uploaded_file.file_size,
                "status": uploaded_file.status,
                "error_message": uploaded_file.error_message,
            })

        # Update batch status
        if uploaded_count == 0:
            batch.status = "failed"

        elif failed_count > 0:
            batch.status = "partially_failed"

        else:
            batch.status = "uploaded"

        db.commit()
        db.refresh(batch)

        return {
            "id": batch.id,
            "batch_uuid": batch.batch_uuid,
            "status": batch.status,
            "total_files": batch.total_files,
            "uploaded_files": uploaded_count,
            "failed_files": failed_count,
            "files": response_files
        }

    except Exception:

        db.rollback()

        # Remove files if database transaction fails
        for path in saved_paths:
            try:
                Path(path).unlink(missing_ok=True)
            except OSError:
                pass

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to process upload request."
        )


# =========================================================
# Discover Worksheets
# =========================================================

@router.post("/{batch_id}/discover")
def discover_batch_worksheets(
    batch_id: int,
    db: Session = Depends(get_db)
):

    batch = db.query(UploadBatch).filter(
        UploadBatch.id == batch_id
    ).first()

    if batch is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Upload batch not found."
        )

    files = db.query(UploadedFile).filter(
        UploadedFile.batch_id == batch_id,
        UploadedFile.status.in_(["uploaded", "discovered"])
    ).all()

    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No eligible uploaded files found."
        )

    results = []

    try:

        for uploaded_file in files:

            try:

                worksheets = discover_worksheets(
                    db=db,
                    uploaded_file=uploaded_file
                )

                uploaded_file.status = "discovered"
                uploaded_file.error_message = None

                results.append({
                    "file_id": uploaded_file.id,
                    "filename": uploaded_file.original_filename,
                    "status": "discovered",
                    "worksheet_count": len(worksheets),
                    "worksheets": worksheets
                })

            except Exception:

                uploaded_file.status = "failed"
                uploaded_file.error_message = (
                    "Unable to discover worksheets. "
                    "Check the Excel file and try again."
                )

                results.append({
                    "file_id": uploaded_file.id,
                    "filename": uploaded_file.original_filename,
                    "status": "failed",
                    "error": uploaded_file.error_message
                })

        successful = sum(
            1 for result in results
            if result["status"] == "discovered"
        )

        failed = len(results) - successful

        batch.total_worksheets = sum(
            result.get("worksheet_count", 0)
            for result in results
        )

        if failed == 0:
            batch.status = "discovered"

        elif successful > 0:
            batch.status = "partially_failed"

        else:
            batch.status = "failed"

        db.commit()

        return {
            "success": successful > 0,
            "batch_id": batch.id,
            "batch_uuid": str(batch.batch_uuid),
            "total_files": len(files),
            "successful_files": successful,
            "failed_files": failed,
            "total_worksheets": batch.total_worksheets,
            "results": results
        }

    except Exception:

        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to discover worksheets."
        )
