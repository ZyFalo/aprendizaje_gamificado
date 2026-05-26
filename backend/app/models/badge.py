"""
Modelos de insignias — tablas badges, badge_rules, user_badges.

- badges: definicion de insignias con tipo y metadata
- badge_rules: reglas para otorgar insignias automaticamente
- user_badges: registro de insignias otorgadas a usuarios
"""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import BadgeType, RuleType

if TYPE_CHECKING:
    from app.models.category import Category
    from app.models.level import Level
    from app.models.user import User


class Badge(Base):
    """Insignia de la plataforma."""

    __tablename__ = "badges"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
    )
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    image_url: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
    )
    badge_type: Mapped[BadgeType] = mapped_column(
        Enum(BadgeType, name="badgetype", create_constraint=True),
        nullable=False,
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
    rules: Mapped[list["BadgeRule"]] = relationship(
        "BadgeRule",
        back_populates="badge",
    )
    user_badges: Mapped[list["UserBadge"]] = relationship(
        "UserBadge",
        back_populates="badge",
    )

    def __repr__(self) -> str:
        return f"<Badge(name={self.name!r}, type={self.badge_type.value})>"


class BadgeRule(Base):
    """Regla para otorgar una insignia automaticamente."""

    __tablename__ = "badge_rules"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    badge_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("badges.id"),
        nullable=False,
    )
    rule_type: Mapped[RuleType] = mapped_column(
        Enum(RuleType, name="ruletype", create_constraint=True),
        nullable=False,
    )
    level_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("levels.id"),
        nullable=True,
    )
    category_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("categories.id"),
        nullable=True,
    )
    threshold: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    # --- Relaciones ---
    badge: Mapped["Badge"] = relationship(
        "Badge",
        back_populates="rules",
    )
    level: Mapped[Optional["Level"]] = relationship("Level")
    category: Mapped[Optional["Category"]] = relationship("Category")

    def __repr__(self) -> str:
        return f"<BadgeRule(badge_id={self.badge_id}, type={self.rule_type.value})>"


class UserBadge(Base):
    """Registro de una insignia otorgada a un usuario."""

    __tablename__ = "user_badges"
    __table_args__ = (
        UniqueConstraint("user_id", "badge_id", name="uq_user_badge"),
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
    badge_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("badges.id"),
        nullable=False,
    )
    awarded_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=True,
    )
    awarded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    # --- Relaciones ---
    user: Mapped["User"] = relationship(
        "User",
        foreign_keys=[user_id],
        back_populates="user_badges",
    )
    badge: Mapped["Badge"] = relationship(
        "Badge",
        back_populates="user_badges",
    )
    awarder: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[awarded_by],
    )

    def __repr__(self) -> str:
        return f"<UserBadge(user={self.user_id}, badge={self.badge_id})>"
