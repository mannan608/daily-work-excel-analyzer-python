
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class UploadedFileResponse(BaseModel):
    id: int
    original_filename: str
    file_size: int
    status: str
    error_message: str | None = None

    model_config = ConfigDict(from_attributes=True)


class UploadBatchResponse(BaseModel):
    id: int
    batch_uuid: UUID
    status: str
    total_files: int
    uploaded_files: int
    failed_files: int
    files: list[UploadedFileResponse]
