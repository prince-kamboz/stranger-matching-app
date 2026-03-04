"""initial schema

Revision ID: 20250303_init
Revises: 
Create Date: 2026-03-03
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = "20250303_init"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("email", sa.String(), nullable=False, unique=True),
        sa.Column("phone", sa.String(), unique=True),
        sa.Column("password_hash", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "user_profiles",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("user_name", sa.String(), nullable=False, unique=True),
        sa.Column("display_name", sa.String(), nullable=False),
        sa.Column("avatar_url", sa.String()),
        sa.Column("bio", sa.Text()),
        sa.Column("gender", sa.String()),
        sa.Column("age", sa.Integer()),
        sa.Column("country", sa.String()),
        sa.Column("city", sa.String()),
        sa.Column("interests", sa.JSON()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "user_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("refresh_token_hash", sa.String(), nullable=False),
        sa.Column("user_agent", sa.Text()),
        sa.Column("ip", sa.String()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_user_sessions_user_id", "user_sessions", ["user_id"])

    op.create_table(
        "match_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("room_name", sa.String(), nullable=False, unique=True),
        sa.Column("status", sa.String(), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("ended_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_match_sessions_status_created_at", "match_sessions", ["status", "created_at"])

    op.create_table(
        "match_participants",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("match_session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("match_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("left_at", sa.DateTime(timezone=True)),
        sa.Column("left_reason", sa.String()),
        sa.UniqueConstraint("match_session_id", "user_id", name="uq_match_participants"),
    )
    op.create_index("ix_match_participants_match_user", "match_participants", ["match_session_id", "user_id"])

    op.create_table(
        "connection_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("match_session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("match_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("event_type", sa.String(), nullable=False),
        sa.Column("event_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("payload", sa.JSON()),
    )
    op.create_index("ix_connection_events_session_time", "connection_events", ["match_session_id", "event_at"])
    op.create_index("ix_connection_events_user_time", "connection_events", ["user_id", "event_at"])

    op.create_table(
        "connection_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("match_session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("match_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_a_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_b_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("ended_at", sa.DateTime(timezone=True)),
        sa.Column("duration_seconds", sa.Integer()),
        sa.Column("end_reason", sa.String()),
    )
    op.create_index("ix_connection_logs_user_a", "connection_logs", ["user_a_id", "started_at"])
    op.create_index("ix_connection_logs_user_b", "connection_logs", ["user_b_id", "started_at"])
    op.create_index("ix_connection_logs_match", "connection_logs", ["match_session_id"])

    op.create_table(
        "friend_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("requester_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("recipient_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("responded_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("requester_id", "recipient_id", name="uq_friend_requests"),
    )
    op.create_index("ix_friend_requests_requester", "friend_requests", ["requester_id", "status"])
    op.create_index("ix_friend_requests_recipient", "friend_requests", ["recipient_id", "status"])

    op.create_table(
        "friendships",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_a_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_b_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("user_a_id", "user_b_id", name="uq_friendships"),
    )
    op.create_index("ix_friendships_user_a", "friendships", ["user_a_id"])
    op.create_index("ix_friendships_user_b", "friendships", ["user_b_id"])


def downgrade() -> None:
    op.drop_index("ix_friendships_user_b", table_name="friendships")
    op.drop_index("ix_friendships_user_a", table_name="friendships")
    op.drop_table("friendships")

    op.drop_index("ix_friend_requests_recipient", table_name="friend_requests")
    op.drop_index("ix_friend_requests_requester", table_name="friend_requests")
    op.drop_table("friend_requests")

    op.drop_index("ix_connection_logs_match", table_name="connection_logs")
    op.drop_index("ix_connection_logs_user_b", table_name="connection_logs")
    op.drop_index("ix_connection_logs_user_a", table_name="connection_logs")
    op.drop_table("connection_logs")

    op.drop_index("ix_connection_events_user_time", table_name="connection_events")
    op.drop_index("ix_connection_events_session_time", table_name="connection_events")
    op.drop_table("connection_events")

    op.drop_index("ix_match_participants_match_user", table_name="match_participants")
    op.drop_table("match_participants")

    op.drop_index("ix_match_sessions_status_created_at", table_name="match_sessions")
    op.drop_table("match_sessions")

    op.drop_index("ix_user_sessions_user_id", table_name="user_sessions")
    op.drop_table("user_sessions")

    op.drop_table("user_profiles")
    op.drop_table("users")
