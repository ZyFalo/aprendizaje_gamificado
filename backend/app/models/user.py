"""
Modelo User — tabla users.

Representa a los usuarios de la plataforma (estudiantes, docentes, admins).
"""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import UserRole

if TYPE_CHECKING:
    from app.models.badge import UserBadge
    from app.models.completion import ChallengeCompletion
    from app.models.level import Level


class User(Base):
    """Usuario de la plataforma educativa."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
    )
    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="userrole", create_constraint=True),
        nullable=False,
        default=UserRole.student,
        server_default=UserRole.student.value,
    )
    current_level_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("levels.id"),
        nullable=False,
    )
    total_points: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # --- Relaciones ---
    current_level: Mapped["Level"] = relationship(
        "Level",
        foreign_keys=[current_level_id],
        back_populates="users",
    )
    created_levels: Mapped[list["Level"]] = relationship(
        "Level",
        foreign_keys="Level.created_by",
        back_populates="creator",
    )
    completions: Mapped[list["ChallengeCompletion"]] = relationship(
        "ChallengeCompletion",
        back_populates="user",
    )
    user_badges: Mapped[list["UserBadge"]] = relationship(
        "UserBadge",
        foreign_keys="UserBadge.user_id",
        back_populates="user",
    )

    def __repr__(self) -> str:
        return f"<User(email={self.email!r}, role={self.role.value})>"
