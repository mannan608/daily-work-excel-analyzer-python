
from datetime import datetime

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


class ImportError(Base):
    __tablename__ = "import_errors"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    worksheet_import_id: Mapped[int] = mapped_column(
        ForeignKey("worksheet_imports.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    row_number: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    error_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    column_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    error_message: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    worksheet = relationship(
        "WorksheetImport",
        back_populates="errors"
    )
