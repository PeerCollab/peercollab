from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ProjectFile(Base):
    __tablename__ = "project_files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    uploaded_by_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    original_filename: Mapped[str] = mapped_column(String(255))
    storage_uuid: Mapped[str] = mapped_column(String(36), unique=True)
    file_size: Mapped[int] = mapped_column(Integer)  # bytes
    mime_type: Mapped[str] = mapped_column(String(150), default="application/octet-stream")
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    uploader = relationship("User", foreign_keys=[uploaded_by_id])

    @property
    def uploaded_by_name(self) -> Optional[str]:
        return self.uploader.full_name if self.uploader else None