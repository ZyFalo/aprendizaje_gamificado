"""
Modelo Challenge — tabla padre challenges + tablas hijas.

Tablas hijas con relacion 1:1:
- quiz_details + quiz_questions (N:1 con quiz_details)
- code_completion_details
- free_code_details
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
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.database import Base
from app.models.enums import ChallengeType, Difficulty

if TYPE_CHECKING:
    from app.models.category import Category
    from app.models.completion import ChallengeCompletion
    from app.models.level import Level
    from app.models.user import User


class Challenge(Base):
    """Reto de la plataforma (tabla padre)."""

    __tablename__ = "challenges"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("categories.id"),
        nullable=False,
    )
    level_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("levels.id"),
        nullable=False,
    )
    difficulty: Mapped[Difficulty] = mapped_column(
        Enum(Difficulty, name="difficulty", create_constraint=True),
        nullable=False,
    )
    challenge_type: Mapped[ChallengeType] = mapped_column(
        Enum(ChallengeType, name="challengetype", create_constraint=True),
        nullable=False,
    )
    points: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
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
    category: Mapped["Category"] = relationship(
        "Category",
        back_populates="challenges",
    )
    level: Mapped["Level"] = relationship("Level")
    creator: Mapped["User"] = relationship("User")
    completions: Mapped[list["ChallengeCompletion"]] = relationship(
        "ChallengeCompletion",
        back_populates="challenge",
    )

    # Relaciones 1:1 con tablas hijas
    quiz_detail: Mapped[Optional["QuizDetail"]] = relationship(
        "QuizDetail",
        back_populates="challenge",
        uselist=False,
    )
    code_completion_detail: Mapped[Optional["CodeCompletionDetail"]] = relationship(
        "CodeCompletionDetail",
        back_populates="challenge",
        uselist=False,
    )
    free_code_detail: Mapped[Optional["FreeCodeDetail"]] = relationship(
        "FreeCodeDetail",
        back_populates="challenge",
        uselist=False,
    )

    def __repr__(self) -> str:
        return f"<Challenge(title={self.title!r}, type={self.challenge_type.value})>"


class QuizDetail(Base):
    """Detalle de un reto tipo quiz (relacion 1:1 con challenges)."""

    __tablename__ = "quiz_details"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    challenge_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("challenges.id"),
        unique=True,
        nullable=False,
    )

    # --- Relaciones ---
    challenge: Mapped["Challenge"] = relationship(
        "Challenge",
        back_populates="quiz_detail",
    )
    questions: Mapped[list["QuizQuestion"]] = relationship(
        "QuizQuestion",
        back_populates="quiz_detail",
        order_by="QuizQuestion.display_order",
    )

    def __repr__(self) -> str:
        return f"<QuizDetail(challenge_id={self.challenge_id})>"


class QuizQuestion(Base):
    """Pregunta individual de un quiz."""

    __tablename__ = "quiz_questions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    quiz_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("quiz_details.id"),
        nullable=False,
    )
    question_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    options: Mapped[list] = mapped_column(
        JSON,
        nullable=False,
    )
    correct_option_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    display_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    # --- Relaciones ---
    quiz_detail: Mapped["QuizDetail"] = relationship(
        "QuizDetail",
        back_populates="questions",
    )

    def __repr__(self) -> str:
        return f"<QuizQuestion(quiz_id={self.quiz_id}, order={self.display_order})>"


class CodeCompletionDetail(Base):
    """Detalle de un reto tipo completar codigo (relacion 1:1 con challenges)."""

    __tablename__ = "code_completion_details"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    challenge_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("challenges.id"),
        unique=True,
        nullable=False,
    )
    code_template: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    expected_answers: Mapped[list] = mapped_column(
        JSON,
        nullable=False,
    )
    language: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    # --- Relaciones ---
    challenge: Mapped["Challenge"] = relationship(
        "Challenge",
        back_populates="code_completion_detail",
    )

    def __repr__(self) -> str:
        return f"<CodeCompletionDetail(challenge_id={self.challenge_id})>"


class FreeCodeDetail(Base):
    """Detalle de un reto tipo codigo libre (relacion 1:1 con challenges)."""

    __tablename__ = "free_code_details"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    challenge_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("challenges.id"),
        unique=True,
        nullable=False,
    )
    instructions: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    language: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )
    gemini_prompt: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # --- Relaciones ---
    challenge: Mapped["Challenge"] = relationship(
        "Challenge",
        back_populates="free_code_detail",
    )

    def __repr__(self) -> str:
        return f"<FreeCodeDetail(challenge_id={self.challenge_id})>"
