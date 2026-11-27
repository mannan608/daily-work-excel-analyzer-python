
import uuid

from datetime import datetime

from sqlalchemy import String, Integer, DateTime, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class UploadBatch(Base):
    __tablename__ = "upload_batches"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    batch_uuid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        default=uuid.uuid4,
        unique=True,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        nullable=False,
        index=True
    )

    total_files: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    total_worksheets: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    total_rows: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    imported_rows: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    rejected_rows: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    warning_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    files = relationship(
        "UploadedFile",
        back_populates="batch",
        cascade="all, delete-orphan"
    )
