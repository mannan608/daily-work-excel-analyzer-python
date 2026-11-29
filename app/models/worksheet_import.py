
from datetime import datetime
from sqlalchemy import JSON

from sqlalchemy import (
    String,
    Integer,
    DateTime,
    ForeignKey,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class WorksheetImport(Base):
    __tablename__ = "worksheet_imports"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    uploaded_file_id: Mapped[int] = mapped_column(
        ForeignKey("uploaded_files.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    worksheet_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    schema_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        nullable=False,
        index=True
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

    error_summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    uploaded_file = relationship(
        "UploadedFile",
        back_populates="worksheets"
    )

    errors = relationship(
        "ImportError",
        back_populates="worksheet",
        cascade="all, delete-orphan"
    )
detected_columns: Mapped[list | None] = mapped_column(
    JSON,
    nullable=True
)

header_row: Mapped[int] = mapped_column(
    Integer,
    default=1,
    nullable=False
)