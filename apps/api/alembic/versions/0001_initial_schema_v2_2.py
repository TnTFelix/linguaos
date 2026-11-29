"""Initial LinguaOS Master Blueprint v2.2 schema, FORCE RLS, and plan seeds.

Revision ID: 0001_initial_schema_v2_2
Revises: None
Create Date: 2026-11-29 16:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema_v2_2"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ACCOUNT_SCOPED_TABLES: tuple[str, ...] = (
    "subscriptions",
    "payments",
    "voice_topup_packs",
    "learner_profiles",
    "consents",
    "devices",
    "nudge_schedules",
    "voice_sessions",
    "voice_usage_daily",
    "coach_grants",
    "coach_credit_packs",
    "placement_sessions",
    "fsrs_cards",
    "fsrs_review_logs",
    "learner_skill_state",
    "daily_tasks",
    "assessments",
    "deletion_requests",
)

COACH_READABLE_TABLES: tuple[str, ...] = (
    "fsrs_cards",
    "learner_skill_state",
    "daily_tasks",
    "assessments",
)


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")

    # Safe session context getters (avoids invalid UUID syntax when reset to empty string)
    op.execute(
        """
        CREATE OR REPLACE FUNCTION app_current_account_id() RETURNS UUID AS $$
          SELECT NULLIF(current_setting('app.account_id', true), '')::uuid;
        $$ LANGUAGE sql STABLE;
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION app_current_coach_id() RETURNS UUID AS $$
          SELECT NULLIF(current_setting('app.coach_id', true), '')::uuid;
        $$ LANGUAGE sql STABLE;
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION is_under_16_conservative(
          b_year INT,
          b_month INT,
          ref_date DATE DEFAULT CURRENT_DATE
        ) RETURNS BOOLEAN AS $$
          SELECT ref_date <= (
            make_date(b_year + 16, COALESCE(b_month, 12), 1) + INTERVAL '1 month - 1 day'
          )::date;
        $$ LANGUAGE sql IMMUTABLE;
        """
    )

    # 1. plans
    op.create_table(
        "plans",
        sa.Column("code", sa.Text(), primary_key=True),
        sa.Column("price_vnd", sa.Integer(), nullable=False),
        sa.Column("max_profiles", sa.Integer(), nullable=False),
        sa.Column("daily_voice_sec", sa.Integer(), nullable=False),
        sa.Column(
            "features",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
    )

    # 2. accounts
    op.create_table(
        "accounts",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("email", sa.Text(), nullable=False, unique=True),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("owner_pin_hash", sa.Text(), nullable=False),
        sa.Column(
            "pin_failed_count", sa.Integer(), nullable=False, server_default=sa.text("0")
        ),
        sa.Column("pin_locked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "timezone",
            sa.Text(),
            nullable=False,
            server_default=sa.text("'Asia/Ho_Chi_Minh'"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )

    # 3. subscriptions
    op.create_table(
        "subscriptions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "account_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("accounts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "plan_code", sa.Text(), sa.ForeignKey("plans.code"), nullable=False
        ),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("current_period_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column(
            "auto_renew", sa.Boolean(), nullable=False, server_default=sa.text("false")
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint(
            "status IN ('trial', 'active', 'past_due', 'canceled')",
            name="ck_subscriptions_status_valid",
        ),
    )
    op.create_index(
        "idx_subscriptions_one_active",
        "subscriptions",
        ["account_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('trial', 'active', 'past_due')"),
    )

    # 4. payments
    op.create_table(
        "payments",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "account_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("accounts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "subscription_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("subscriptions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("order_type", sa.Text(), nullable=False),
        sa.Column("amount_vnd", sa.Integer(), nullable=False),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column("provider_txn_id", sa.Text(), nullable=False),
        sa.Column("idempotency_key", sa.Text(), nullable=False, unique=True),
        sa.Column("invoice_no", sa.Text(), nullable=True),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint(
            "order_type IN ('subscription', 'voice_topup', 'coach_pack', 'hardware')",
            name="ck_payments_order_type_valid",
        ),
        sa.CheckConstraint("amount_vnd >= 0", name="ck_payments_amount_non_negative"),
    )

    # 5. voice_topup_packs
    op.create_table(
        "voice_topup_packs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "account_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("accounts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "payment_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("payments.id"),
            nullable=True,
            unique=True,
        ),
        sa.Column("total_sec", sa.Integer(), nullable=False),
        sa.Column("remaining_sec", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint("total_sec > 0", name="ck_voice_topup_packs_total_sec_positive"),
        sa.CheckConstraint(
            "remaining_sec >= 0 AND remaining_sec <= total_sec",
            name="ck_voice_topup_packs_remaining_sec_bounds",
        ),
    )
    op.create_index(
        "idx_topup_active",
        "voice_topup_packs",
        ["account_id", "expires_at"],
        postgresql_where=sa.text("remaining_sec > 0"),
    )

    # 6. learner_profiles
    op.create_table(
        "learner_profiles",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "account_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("accounts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("profile_type", sa.Text(), nullable=False),
        sa.Column(
            "goal", sa.Text(), nullable=False, server_default=sa.text("'general'")
        ),
        sa.Column("display_name", sa.Text(), nullable=False),
        sa.Column("birth_year", sa.Integer(), nullable=False),
        sa.Column("birth_month", sa.Integer(), nullable=False),
        sa.Column("cefr_stage", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("estimated_band_low", sa.Numeric(2, 1), nullable=True),
        sa.Column("estimated_band_high", sa.Numeric(2, 1), nullable=True),
        sa.Column(
            "vocab_families_est", sa.Integer(), nullable=False, server_default=sa.text("600")
        ),
        sa.Column("voice_sub_quota_sec", sa.Integer(), nullable=True),
        sa.Column(
            "require_app_unlock",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "share_with_owner",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.Column("placement_completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("age_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint("id", "account_id", name="uq_learner_profiles_id_account"),
        sa.CheckConstraint(
            "profile_type IN ('kid', 'teen', 'adult')",
            name="ck_learner_profiles_profile_type_valid",
        ),
        sa.CheckConstraint("goal IN ('general', 'ielts')", name="ck_learner_profiles_goal_valid"),
        sa.CheckConstraint(
            "birth_year BETWEEN 1920 AND 2025",
            name="ck_learner_profiles_birth_year_valid",
        ),
        sa.CheckConstraint(
            "birth_month BETWEEN 1 AND 12",
            name="ck_learner_profiles_birth_month_valid",
        ),
        sa.CheckConstraint(
            "cefr_stage BETWEEN 1 AND 6",
            name="ck_learner_profiles_cefr_stage_valid",
        ),
    )

    # 7. consents
    op.create_table(
        "consents",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("learner_profile_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("subject", sa.Text(), nullable=False),
        sa.Column("purpose", sa.Text(), nullable=False),
        sa.Column("policy_version", sa.Text(), nullable=False),
        sa.Column(
            "granted_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("withdrawn_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("evidence", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "subject IN ('child', 'guardian', 'self')",
            name="ck_consents_subject_valid",
        ),
        sa.CheckConstraint(
            "purpose IN ('voice_processing', 'audio_retention', 'cross_border', "
            "'weekly_report', 'coach_access', 'model_improvement')",
            name="ck_consents_purpose_valid",
        ),
    )
    op.create_index(
        "idx_consents_active",
        "consents",
        ["learner_profile_id", "purpose"],
        postgresql_where=sa.text("withdrawn_at IS NULL"),
    )

    # 8. devices
    op.create_table(
        "devices",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "account_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("accounts.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("serial_hash", sa.Text(), nullable=False, unique=True),
        sa.Column("cert_fingerprint", sa.Text(), nullable=False, unique=True),
        sa.Column("firmware_version", sa.Text(), nullable=False),
        sa.Column(
            "transport_mode",
            sa.Text(),
            nullable=False,
            server_default=sa.text("'ws_opus'"),
        ),
        sa.Column(
            "active_profile_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("learner_profiles.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("active_profile_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "led_color_map",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "mic_muted_physical",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "status", sa.Text(), nullable=False, server_default=sa.text("'active'")
        ),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "transport_mode IN ('webrtc', 'ws_opus')",
            name="ck_devices_transport_mode_valid",
        ),
        sa.CheckConstraint(
            "status IN ('active', 'revoked', 'returned')",
            name="ck_devices_status_valid",
        ),
    )

    # 9. nudge_schedules
    op.create_table(
        "nudge_schedules",
        sa.Column("learner_profile_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "nudge_time_local",
            sa.Time(),
            nullable=False,
            server_default=sa.text("'19:30'"),
        ),
        sa.Column("quiet_from", sa.Time(), nullable=True),
        sa.Column("quiet_to", sa.Time(), nullable=True),
        sa.Column(
            "ignored_streak", sa.Integer(), nullable=False, server_default=sa.text("0")
        ),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
    )

    # 10. voice_sessions
    op.create_table(
        "voice_sessions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("learner_profile_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "device_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("devices.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("mode", sa.Text(), nullable=False),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column(
            "context_compressed",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("billed_plan_sec", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("billed_topup_sec", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column(
            "cost_usd_micro", sa.BigInteger(), nullable=False, server_default=sa.text("0")
        ),
        sa.Column("end_reason", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "mode IN ('tutor', 'fluency', 'examiner', 'placement')",
            name="ck_voice_sessions_mode_valid",
        ),
        sa.CheckConstraint(
            "end_reason IS NULL OR end_reason IN "
            "('quota', 'idle', 'max_len', 'user', 'circuit_breaker', 'error')",
            name="ck_voice_sessions_end_reason_valid",
        ),
    )

    # 11. voice_usage_daily
    op.create_table(
        "voice_usage_daily",
        sa.Column("learner_profile_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("usage_date", sa.Date(), primary_key=True),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("used_plan_sec", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("used_topup_sec", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
    )
    op.create_index(
        "idx_voice_usage_account_date",
        "voice_usage_daily",
        ["account_id", "usage_date"],
    )

    # 12. coaches
    op.create_table(
        "coaches",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("email", sa.Text(), nullable=False, unique=True),
        sa.Column("full_name", sa.Text(), nullable=False),
        sa.Column("coach_type", sa.Text(), nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("child_safety_signed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.CheckConstraint(
            "coach_type IN ('external_byoc', 'lingua_staff')",
            name="ck_coaches_coach_type_valid",
        ),
    )

    # 13. coach_grants
    op.create_table(
        "coach_grants",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "coach_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("coaches.id"),
            nullable=False,
        ),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("learner_profile_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "scope",
            postgresql.ARRAY(sa.Text()),
            nullable=False,
            server_default=sa.text("'{read_progress}'"),
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "granted_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
    )
    op.create_index(
        "idx_coach_grants_active",
        "coach_grants",
        ["coach_id", "learner_profile_id"],
        unique=True,
        postgresql_where=sa.text("revoked_at IS NULL"),
    )

    # 14. coach_credit_packs
    op.create_table(
        "coach_credit_packs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "account_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("accounts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "payment_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("payments.id"),
            nullable=True,
            unique=True,
        ),
        sa.Column("total_credits", sa.Integer(), nullable=False),
        sa.Column("remaining_credits", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint(
            "total_credits > 0", name="ck_coach_credit_packs_total_credits_positive"
        ),
        sa.CheckConstraint(
            "remaining_credits >= 0 AND remaining_credits <= total_credits",
            name="ck_coach_credit_packs_remaining_credits_bounds",
        ),
    )

    # 15. placement_sessions
    op.create_table(
        "placement_sessions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("learner_profile_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "version",
            sa.Text(),
            nullable=False,
            server_default=sa.text("'v1_web_adaptive'"),
        ),
        sa.Column(
            "responses_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("assigned_stage", sa.Integer(), nullable=True),
        sa.Column("estimated_vocab_families", sa.Integer(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "assigned_stage IS NULL OR assigned_stage BETWEEN 1 AND 6",
            name="ck_placement_sessions_assigned_stage_valid",
        ),
    )

    # 16. vocab_items
    op.create_table(
        "vocab_items",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("lemma", sa.Text(), nullable=False),
        sa.Column("pos", sa.Text(), nullable=True),
        sa.Column("ipa", sa.Text(), nullable=True),
        sa.Column("meaning_vi", sa.Text(), nullable=False),
        sa.Column("example_sentence", sa.Text(), nullable=True),
        sa.Column("cefr_level", sa.Text(), nullable=False),
        sa.Column(
            "source_list", sa.Text(), nullable=False, server_default=sa.text("'NGSL'")
        ),
        sa.Column("family_rank", sa.Integer(), nullable=True),
    )

    # 17. fsrs_cards
    op.create_table(
        "fsrs_cards",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("learner_profile_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "vocab_item_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("vocab_items.id"),
            nullable=False,
        ),
        sa.Column("state", sa.SmallInteger(), nullable=False, server_default=sa.text("0")),
        sa.Column("difficulty", sa.REAL(), nullable=False, server_default=sa.text("5.0")),
        sa.Column("stability", sa.REAL(), nullable=False, server_default=sa.text("1.0")),
        sa.Column("reps", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("lapses", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("last_review_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "learner_profile_id", "vocab_item_id", name="uq_fsrs_profile_vocab"
        ),
        sa.UniqueConstraint("id", "account_id", name="uq_fsrs_cards_id_account"),
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
    )
    op.create_index("idx_fsrs_due", "fsrs_cards", ["learner_profile_id", "due_at"])

    # 18. fsrs_review_logs
    op.create_table(
        "fsrs_review_logs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("card_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("rating", sa.SmallInteger(), nullable=False),
        sa.Column(
            "reviewed_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("state_before", sa.SmallInteger(), nullable=True),
        sa.Column("stability_before", sa.REAL(), nullable=True),
        sa.Column("difficulty_before", sa.REAL(), nullable=True),
        sa.Column("elapsed_days", sa.REAL(), nullable=True),
        sa.Column("scheduled_days", sa.REAL(), nullable=True),
        sa.ForeignKeyConstraint(
            ["card_id", "account_id"],
            ["fsrs_cards.id", "fsrs_cards.account_id"],
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "rating BETWEEN 1 AND 4", name="ck_fsrs_review_logs_rating_valid"
        ),
    )

    # 19. skill_nodes
    op.create_table(
        "skill_nodes",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column("strand", sa.Text(), nullable=False),
        sa.Column("cefr_stage", sa.Integer(), nullable=True),
        sa.Column(
            "parent_id", sa.Text(), sa.ForeignKey("skill_nodes.id"), nullable=True
        ),
        sa.CheckConstraint(
            "strand IN ('input', 'output', 'language', 'fluency')",
            name="ck_skill_nodes_strand_valid",
        ),
        sa.CheckConstraint(
            "cefr_stage IS NULL OR cefr_stage BETWEEN 1 AND 6",
            name="ck_skill_nodes_cefr_stage_valid",
        ),
    )

    # 20. learner_skill_state
    op.create_table(
        "learner_skill_state",
        sa.Column("learner_profile_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "skill_id", sa.Text(), sa.ForeignKey("skill_nodes.id"), primary_key=True
        ),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("mastery", sa.REAL(), nullable=False, server_default=sa.text("0")),
        sa.Column("confidence", sa.REAL(), nullable=False, server_default=sa.text("0")),
        sa.Column(
            "evidence_count", sa.Integer(), nullable=False, server_default=sa.text("0")
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "mastery BETWEEN 0 AND 1", name="ck_learner_skill_state_mastery_bounds"
        ),
    )

    # 21. daily_tasks
    op.create_table(
        "daily_tasks",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("learner_profile_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("task_date", sa.Date(), nullable=False),
        sa.Column("strand", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("duration_min", sa.Integer(), nullable=False),
        sa.Column(
            "source",
            sa.Text(),
            nullable=False,
            server_default=sa.text("'ai_planner'"),
        ),
        sa.Column("rationale", sa.Text(), nullable=True),
        sa.Column(
            "completed", sa.Boolean(), nullable=False, server_default=sa.text("false")
        ),
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "strand IN ('input', 'output', 'language', 'fluency')",
            name="ck_daily_tasks_strand_valid",
        ),
        sa.CheckConstraint("duration_min > 0", name="ck_daily_tasks_duration_positive"),
        sa.CheckConstraint(
            "source IN ('ai_planner', 'coach')", name="ck_daily_tasks_source_valid"
        ),
    )
    op.create_index(
        "idx_daily_tasks_lookup", "daily_tasks", ["learner_profile_id", "task_date"]
    )

    # 22. test_form_conversions
    op.create_table(
        "test_form_conversions",
        sa.Column("test_form_id", sa.Text(), primary_key=True),
        sa.Column("skill", sa.Text(), primary_key=True),
        sa.Column("raw_score", sa.Integer(), primary_key=True),
        sa.Column(
            "module", sa.Text(), nullable=False, server_default=sa.text("'academic'")
        ),
        sa.Column("band", sa.Numeric(2, 1), nullable=False),
        sa.CheckConstraint(
            "skill IN ('listening', 'reading')",
            name="ck_test_form_conversions_skill_valid",
        ),
        sa.CheckConstraint(
            "module IN ('academic', 'general', 'cambridge_sim')",
            name="ck_test_form_conversions_module_valid",
        ),
        sa.CheckConstraint(
            "raw_score BETWEEN 0 AND 40",
            name="ck_test_form_conversions_raw_score_bounds",
        ),
    )

    # 23. assessments
    op.create_table(
        "assessments",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("learner_profile_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("skill", sa.Text(), nullable=False),
        sa.Column("test_form_id", sa.Text(), nullable=False),
        sa.Column("raw_correct", sa.Integer(), nullable=True),
        sa.Column("raw_total", sa.Integer(), nullable=True),
        sa.Column("ai_band_low", sa.Numeric(2, 1), nullable=True),
        sa.Column("ai_band_high", sa.Numeric(2, 1), nullable=True),
        sa.Column("ai_confidence", sa.REAL(), nullable=True),
        sa.Column(
            "coach_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("coaches.id"),
            nullable=True,
        ),
        sa.Column("coach_band", sa.Numeric(2, 1), nullable=True),
        sa.Column(
            "credit_pack_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("coach_credit_packs.id"),
            nullable=True,
        ),
        sa.Column("criteria_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("rubric_version", sa.Text(), nullable=False),
        sa.Column("model_version", sa.Text(), nullable=False),
        sa.Column("archival_audio_key", sa.Text(), nullable=True),
        sa.Column("audio_retain_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("coach_note", sa.Text(), nullable=True),
        sa.Column(
            "status",
            sa.Text(),
            nullable=False,
            server_default=sa.text("'pending_review'"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "skill IN ('listening', 'reading', 'writing', 'speaking')",
            name="ck_assessments_skill_valid",
        ),
        sa.CheckConstraint(
            "status IN ('pending_review', 'ai_graded', 'coach_reviewed', 'needs_regrade')",
            name="ck_assessments_status_valid",
        ),
    )

    # 24. audit_logs
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("actor_type", sa.Text(), nullable=False),
        sa.Column("actor_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("target_type", sa.Text(), nullable=True),
        sa.Column("target_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("meta", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )

    # 25. deletion_requests
    op.create_table(
        "deletion_requests",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("learner_profile_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("requested_by", sa.Text(), nullable=False),
        sa.Column(
            "requested_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("scope", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "scope IN ('audio', 'transcripts', 'all')",
            name="ck_deletion_requests_scope_valid",
        ),
    )

    # ===== Enable FORCE ROW LEVEL SECURITY across tenant tables =====
    op.execute("ALTER TABLE accounts ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE accounts FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY tenant_self_account ON accounts
          USING (id = app_current_account_id())
          WITH CHECK (id = app_current_account_id());
        """
    )

    for tbl in ACCOUNT_SCOPED_TABLES:
        op.execute(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {tbl} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_owner_isolation ON {tbl}
              USING (account_id = app_current_account_id())
              WITH CHECK (account_id = app_current_account_id());
            """
        )

    # Coach read policies (strictly bounded by active, non-expired coach_grants)
    op.execute(
        """
        CREATE POLICY coach_self_grants ON coach_grants
          FOR SELECT USING (
            coach_id = app_current_coach_id()
            AND revoked_at IS NULL
            AND expires_at > now()
          );
        """
    )
    op.execute(
        """
        CREATE POLICY coach_read_granted_profiles ON learner_profiles
          FOR SELECT USING (
            app_current_coach_id() IS NOT NULL AND EXISTS (
              SELECT 1 FROM coach_grants cg
              WHERE cg.learner_profile_id = learner_profiles.id
                AND cg.coach_id = app_current_coach_id()
                AND cg.revoked_at IS NULL
                AND cg.expires_at > now()
            )
          );
        """
    )
    for tbl in COACH_READABLE_TABLES:
        op.execute(
            f"""
            CREATE POLICY coach_read_granted_{tbl} ON {tbl}
              FOR SELECT USING (
                app_current_coach_id() IS NOT NULL AND EXISTS (
                  SELECT 1 FROM coach_grants cg
                  WHERE cg.learner_profile_id = {tbl}.learner_profile_id
                    AND cg.coach_id = app_current_coach_id()
                    AND cg.revoked_at IS NULL
                    AND cg.expires_at > now()
                )
              );
            """
        )

    # Seed official subscription plans (§9.2)
    op.execute(
        """
        INSERT INTO plans (code, price_vnd, max_profiles, daily_voice_sec, features) VALUES
          (
            'individual',
            299000,
            1,
            1200,
            '{"examiner_mode":false,"deep_phoneme":false,"monthly_mock_tests":1,"weekly_report":false}'::jsonb
          ),
          (
            'family',
            449000,
            3,
            2100,
            '{"examiner_mode":true,"deep_phoneme":false,"monthly_mock_tests":1,"weekly_report":true,"default_sub_quota_sec":{"kid":900,"teen":900,"adult":1200}}'::jsonb
          ),
          (
            'ielts_sprint',
            549000,
            1,
            1500,
            '{"examiner_mode":true,"deep_phoneme":true,"monthly_mock_tests":4,"weekly_report":true}'::jsonb
          );
        """
    )

    # Grant privileges to non-superuser runtime role if present
    op.execute(
        """
        DO $$
        BEGIN
          IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'lingua_app') THEN
            GRANT USAGE ON SCHEMA public TO lingua_app;
            GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO lingua_app;
            GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO lingua_app;
          END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    tables_in_reverse: tuple[str, ...] = (
        "deletion_requests",
        "audit_logs",
        "assessments",
        "test_form_conversions",
        "daily_tasks",
        "learner_skill_state",
        "skill_nodes",
        "fsrs_review_logs",
        "fsrs_cards",
        "vocab_items",
        "placement_sessions",
        "coach_credit_packs",
        "coach_grants",
        "coaches",
        "voice_usage_daily",
        "voice_sessions",
        "nudge_schedules",
        "devices",
        "consents",
        "learner_profiles",
        "voice_topup_packs",
        "payments",
        "subscriptions",
        "accounts",
        "plans",
    )
    for tbl in tables_in_reverse:
        op.drop_table(tbl)

    op.execute("DROP FUNCTION IF EXISTS is_under_16_conservative(INT, INT, DATE)")
    op.execute("DROP FUNCTION IF EXISTS app_current_coach_id()")
    op.execute("DROP FUNCTION IF EXISTS app_current_account_id()")
