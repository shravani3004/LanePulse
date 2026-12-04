"""SQLAlchemy ORM models for LanePulse."""

from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, Index, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class VehicleEvent(Base):
    """Represents a single direction-aware vehicle line-crossing event."""

    __tablename__ = "vehicle_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_key: Mapped[str] = mapped_column(String(160), unique=True, nullable=False, index=True)
    session_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    vehicle_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    camera_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    lane_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    vehicle_class: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    vehicle_color: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    direction: Mapped[str] = mapped_column(String(8), nullable=False, index=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    crossing_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    processing_mode: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )

    __table_args__ = (
        UniqueConstraint(
            "session_id",
            "camera_id",
            "lane_id",
            "vehicle_id",
            "direction",
            name="uq_vehicle_crossing_identity",
        ),
        Index("ix_vehicle_events_cam_lane_time", "camera_id", "lane_id", "crossing_timestamp"),
        Index("ix_vehicle_events_dir_class_color", "direction", "vehicle_class", "vehicle_color"),
    )
