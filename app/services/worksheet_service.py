
from pathlib import Path

from openpyxl import load_workbook
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import UploadedFile, WorksheetImport


def discover_worksheets(
    db: Session,
    uploaded_file: UploadedFile
) -> list[dict]:

    if not uploaded_file.storage_path:
        raise ValueError("Uploaded file has no storage path.")

    storage_root = Path(settings.UPLOAD_DIR).resolve()
    file_path = Path(uploaded_file.storage_path).resolve()

    # Ensure the stored path belongs to our upload directory
    if not file_path.is_relative_to(storage_root):
        raise ValueError("Invalid file storage location.")

    if not file_path.is_file():
        raise FileNotFoundError("Uploaded Excel file not found.")

    workbook = load_workbook(
        filename=file_path,
        read_only=True,
        data_only=True
    )

    discovered = []

    try:
        for worksheet in workbook.worksheets:

            header_row = 1

            headers = next(
                worksheet.iter_rows(
                    min_row=header_row,
                    max_row=header_row,
                    values_only=True
                ),
                ()
            )

            detected_columns = [
                str(value).strip() if value is not None else None
                for value in headers
            ]

            # Remove empty trailing header cells
            while detected_columns and detected_columns[-1] is None:
                detected_columns.pop()

            total_rows = max(
                0,
                (worksheet.max_row or 0) - header_row
            )

            # Check if this worksheet was already discovered
            worksheet_import = (
                db.query(WorksheetImport)
                .filter(
                    WorksheetImport.uploaded_file_id == uploaded_file.id,
                    WorksheetImport.worksheet_name == worksheet.title
                )
                .first()
            )

            if worksheet_import is None:

                worksheet_import = WorksheetImport(
                    uploaded_file_id=uploaded_file.id,
                    worksheet_name=worksheet.title
                )

                db.add(worksheet_import)

            worksheet_import.header_row = header_row
            worksheet_import.detected_columns = detected_columns
            worksheet_import.total_rows = total_rows
            worksheet_import.status = "discovered"
            worksheet_import.error_summary = None

            discovered.append({
                "worksheet_name": worksheet.title,
                "header_row": header_row,
                "columns": detected_columns,
                "total_rows": total_rows,
                "status": "discovered"
            })

    finally:
        workbook.close()

    return discovered
