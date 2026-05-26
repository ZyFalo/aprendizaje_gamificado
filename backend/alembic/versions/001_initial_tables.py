"""Crear tablas iniciales del sistema.

Revision ID: 001_initial_tables
Revises:
Create Date: 2026-03-23

Crea las 13 tablas definidas en el PRD seccion 6:
- users, levels, categories
- challenges, quiz_details, quiz_questions,
  code_completion_details, free_code_details
- challenge_completions
- badges, badge_rules, user_badges
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "001_initial_tables"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- ENUMs ---
    userrole_enum = sa.Enum("student", "teacher", "admin", name="userrole")
    difficulty_enum = sa.Enum("easy", "medium", "hard", name="difficulty")
    challengetype_enum = sa.Enum(
        "quiz", "code_completion", "free_code", name="challengetype"
    )
    badgetype_enum = sa.Enum("level", "achievement", "category", name="badgetype")
    ruletype_enum = sa.Enum(
        "level_reached", "challenges_count", "category_completed", name="ruletype"
    )

    userrole_enum.create(op.get_bind(), checkfirst=True)
    difficulty_enum.create(op.get_bind(), checkfirst=True)
    challengetype_enum.create(op.get_bind(), checkfirst=True)
    badgetype_enum.create(op.get_bind(), checkfirst=True)
    ruletype_enum.create(op.get_bind(), checkfirst=True)

    # --- Tabla levels (se crea primero, sin FK a users por ahora) ---
    op.create_table(
        "levels",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("display_order", sa.Integer(), unique=True, nullable=False),
        sa.Column("min_points", sa.Integer(), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.Column(
            "created_by",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    # --- Tabla users ---
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(255), unique=True, nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column(
            "role",
            userrole_enum,
            nullable=False,
            server_default="student",
        ),
        sa.Column(
            "current_level_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("levels.id"),
            nullable=False,
        ),
        sa.Column(
            "total_points",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    # --- FK circular: levels.created_by -> users.id (use_alter) ---
    op.create_foreign_key(
        "fk_levels_created_by_users",
        "levels",
        "users",
        ["created_by"],
        ["id"],
    )

    # --- Tabla categories ---
    op.create_table(
        "categories",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(100), unique=True, nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("color_hex", sa.String(7), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    # --- Tabla challenges ---
    op.create_table(
        "challenges",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column(
            "category_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("categories.id"),
            nullable=False,
        ),
        sa.Column(
            "level_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("levels.id"),
            nullable=False,
        ),
        sa.Column("difficulty", difficulty_enum, nullable=False),
        sa.Column("challenge_type", challengetype_enum, nullable=False),
        sa.Column("points", sa.Integer(), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.Column(
            "created_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    # --- Tabla quiz_details ---
    op.create_table(
        "quiz_details",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "challenge_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("challenges.id"),
            unique=True,
            nullable=False,
        ),
    )

    # --- Tabla quiz_questions ---
    op.create_table(
        "quiz_questions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "quiz_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("quiz_details.id"),
            nullable=False,
        ),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("options", sa.JSON(), nullable=False),
        sa.Column("correct_option_index", sa.Integer(), nullable=False),
        sa.Column("display_order", sa.Integer(), nullable=False),
    )

    # --- Tabla code_completion_details ---
    op.create_table(
        "code_completion_details",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "challenge_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("challenges.id"),
            unique=True,
            nullable=False,
        ),
        sa.Column("code_template", sa.Text(), nullable=False),
        sa.Column("expected_answers", sa.JSON(), nullable=False),
        sa.Column("language", sa.String(30), nullable=False),
    )

    # --- Tabla free_code_details ---
    op.create_table(
        "free_code_details",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "challenge_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("challenges.id"),
            unique=True,
            nullable=False,
        ),
        sa.Column("instructions", sa.Text(), nullable=False),
        sa.Column("language", sa.String(30), nullable=False),
        sa.Column("gemini_prompt", sa.Text(), nullable=True),
    )

    # --- Tabla challenge_completions ---
    op.create_table(
        "challenge_completions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column(
            "challenge_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("challenges.id"),
            nullable=False,
        ),
        sa.Column("points_earned", sa.Integer(), nullable=False),
        sa.Column(
            "completed_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint("user_id", "challenge_id", name="uq_user_challenge"),
    )

    # --- Tabla badges ---
    op.create_table(
        "badges",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(100), unique=True, nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("image_url", sa.String(500), nullable=True),
        sa.Column("badge_type", badgetype_enum, nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    # --- Tabla badge_rules ---
    op.create_table(
        "badge_rules",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "badge_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("badges.id"),
            nullable=False,
        ),
        sa.Column("rule_type", ruletype_enum, nullable=False),
        sa.Column(
            "level_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("levels.id"),
            nullable=True,
        ),
        sa.Column(
            "category_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("categories.id"),
            nullable=True,
        ),
        sa.Column("threshold", sa.Integer(), nullable=False),
    )

    # --- Tabla user_badges ---
    op.create_table(
        "user_badges",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column(
            "badge_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("badges.id"),
            nullable=False,
        ),
        sa.Column(
            "awarded_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=True,
        ),
        sa.Column(
            "awarded_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint("user_id", "badge_id", name="uq_user_badge"),
    )


def downgrade() -> None:
    # Eliminar tablas en orden inverso de dependencias
    op.drop_table("user_badges")
    op.drop_table("badge_rules")
    op.drop_table("badges")
    op.drop_table("challenge_completions")
    op.drop_table("free_code_details")
    op.drop_table("code_completion_details")
    op.drop_table("quiz_questions")
    op.drop_table("quiz_details")
    op.drop_table("challenges")
    op.drop_table("categories")

    # Eliminar FK circular antes de borrar tablas
    op.drop_constraint("fk_levels_created_by_users", "levels", type_="foreignkey")

    op.drop_table("users")
    op.drop_table("levels")

    # Eliminar ENUMs
    sa.Enum(name="ruletype").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="badgetype").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="challengetype").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="difficulty").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="userrole").drop(op.get_bind(), checkfirst=True)
