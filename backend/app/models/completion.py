"""
Modelo ChallengeCompletion — tabla challenge_completions.

Registra cuando un estudiante completa un reto.
Constraint UNIQUE(user_id, challenge_id) garantiza una sola completion por reto.
"""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.challenge import Challenge
    from app.models.user import User


class ChallengeCompletion(Base):
    """Registro de reto completado por un estudiante."""

    __tablename__ = "challenge_completions"
    __table_args__ = (
        UniqueConstraint("user_id", "challenge_id", name="uq_user_challenge"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
    )
    challenge_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("challenges.id"),
        nullable=False,
    )
    points_earned: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    # --- Relaciones ---
    user: Mapped["User"] = relationship(
        "User",
        back_populates="completions",
    )
    challenge: Mapped["Challenge"] = relationship(
        "Challenge",
        back_populates="completions",
    )

    def __repr__(self) -> str:
        return f"<ChallengeCompletion(user={self.user_id}, challenge={self.challenge_id})>"
