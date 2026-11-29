from datetime import date, datetime, time
from decimal import Decimal
from typing import Any
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Plan(Base):
    __tablename__ = "plans"

    code: Mapped[str] = mapped_column(sa.Text, primary_key=True)
    price_vnd: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    max_profiles: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    daily_voice_sec: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    features: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")
    )


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    email: Mapped[str] = mapped_column(sa.Text, unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(sa.Text, nullable=False)
    owner_pin_hash: Mapped[str] = mapped_column(sa.Text, nullable=False)
    pin_failed_count: Mapped[int] = mapped_column(
        sa.Integer, nullable=False, server_default=sa.text("0")
    )
    pin_locked_until: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    timezone: Mapped[str] = mapped_column(
        sa.Text, nullable=False, server_default=sa.text("'Asia/Ho_Chi_Minh'")
    )
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
    )


class Subscription(Base):
    __tablename__ = "subscriptions"
    __table_args__ = (
        sa.CheckConstraint(
            "status IN ('trial', 'active', 'past_due', 'canceled')",
            name="status_valid",
        ),
        sa.Index(
            "idx_subscriptions_one_active",
            "account_id",
            unique=True,
            postgresql_where=sa.text("status IN ('trial', 'active', 'past_due')"),
        ),
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    account_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), sa.ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False
    )
    plan_code: Mapped[str] = mapped_column(
        sa.Text, sa.ForeignKey("plans.code"), nullable=False
    )
    status: Mapped[str] = mapped_column(sa.Text, nullable=False)
    current_period_end: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False
    )
    provider: Mapped[str] = mapped_column(sa.Text, nullable=False)
    auto_renew: Mapped[bool] = mapped_column(
        sa.Boolean, nullable=False, server_default=sa.text("false")
    )
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
    )


class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (
        sa.CheckConstraint(
            "order_type IN ('subscription', 'voice_topup', 'coach_pack', 'hardware')",
            name="order_type_valid",
        ),
        sa.CheckConstraint("amount_vnd >= 0", name="amount_non_negative"),
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    account_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), sa.ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False
    )
    subscription_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), sa.ForeignKey("subscriptions.id", ondelete="SET NULL")
    )
    order_type: Mapped[str] = mapped_column(sa.Text, nullable=False)
    amount_vnd: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    provider: Mapped[str] = mapped_column(sa.Text, nullable=False)
    provider_txn_id: Mapped[str] = mapped_column(sa.Text, nullable=False)
    idempotency_key: Mapped[str] = mapped_column(sa.Text, unique=True, nullable=False)
    invoice_no: Mapped[str | None] = mapped_column(sa.Text)
    paid_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
    )


class VoiceTopupPack(Base):
    __tablename__ = "voice_topup_packs"
    __table_args__ = (
        sa.CheckConstraint("total_sec > 0", name="total_sec_positive"),
        sa.CheckConstraint(
            "remaining_sec >= 0 AND remaining_sec <= total_sec",
            name="remaining_sec_bounds",
        ),
        sa.Index(
            "idx_topup_active",
            "account_id",
            "expires_at",
            postgresql_where=sa.text("remaining_sec > 0"),
        ),
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    account_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), sa.ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False
    )
    payment_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), sa.ForeignKey("payments.id"), unique=True
    )
    total_sec: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    remaining_sec: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
    )


class LearnerProfile(Base):
    __tablename__ = "learner_profiles"
    __table_args__ = (
        sa.CheckConstraint("profile_type IN ('kid', 'teen', 'adult')", name="profile_type_valid"),
        sa.CheckConstraint("goal IN ('general', 'ielts')", name="goal_valid"),
        sa.CheckConstraint("birth_year BETWEEN 1920 AND 2025", name="birth_year_valid"),
        sa.CheckConstraint("birth_month BETWEEN 1 AND 12", name="birth_month_valid"),
        sa.CheckConstraint("cefr_stage BETWEEN 1 AND 6", name="cefr_stage_valid"),
        sa.UniqueConstraint("id", "account_id", name="uq_learner_profiles_id_account"),
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    account_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), sa.ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False
    )
    profile_type: Mapped[str] = mapped_column(sa.Text, nullable=False)
    goal: Mapped[str] = mapped_column(
        sa.Text, nullable=False, server_default=sa.text("'general'")
    )
    display_name: Mapped[str] = mapped_column(sa.Text, nullable=False)
    birth_year: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    birth_month: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    cefr_stage: Mapped[int] = mapped_column(
        sa.Integer, nullable=False, server_default=sa.text("1")
    )
    estimated_band_low: Mapped[Decimal | None] = mapped_column(sa.Numeric(2, 1))
    estimated_band_high: Mapped[Decimal | None] = mapped_column(sa.Numeric(2, 1))
    vocab_families_est: Mapped[int] = mapped_column(
        sa.Integer, nullable=False, server_default=sa.text("600")
    )
    voice_sub_quota_sec: Mapped[int | None] = mapped_column(sa.Integer)
    require_app_unlock: Mapped[bool] = mapped_column(
        sa.Boolean, nullable=False, server_default=sa.text("false")
    )
    share_with_owner: Mapped[bool] = mapped_column(
        sa.Boolean, nullable=False, server_default=sa.text("true")
    )
    placement_completed_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    age_verified_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
    )


class Consent(Base):
    __tablename__ = "consents"
    __table_args__ = (
        sa.CheckConstraint("subject IN ('child', 'guardian', 'self')", name="subject_valid"),
        sa.CheckConstraint(
            "purpose IN ('voice_processing', 'audio_retention', 'cross_border', "
            "'weekly_report', 'coach_access', 'model_improvement')",
            name="purpose_valid",
        ),
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
        sa.Index(
            "idx_consents_active",
            "learner_profile_id",
            "purpose",
            postgresql_where=sa.text("withdrawn_at IS NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    account_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    learner_profile_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    subject: Mapped[str] = mapped_column(sa.Text, nullable=False)
    purpose: Mapped[str] = mapped_column(sa.Text, nullable=False)
    policy_version: Mapped[str] = mapped_column(sa.Text, nullable=False)
    granted_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
    )
    withdrawn_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    evidence: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)


class Device(Base):
    __tablename__ = "devices"
    __table_args__ = (
        sa.CheckConstraint("transport_mode IN ('webrtc', 'ws_opus')", name="transport_mode_valid"),
        sa.CheckConstraint("status IN ('active', 'revoked', 'returned')", name="status_valid"),
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    account_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), sa.ForeignKey("accounts.id", ondelete="SET NULL")
    )
    serial_hash: Mapped[str] = mapped_column(sa.Text, unique=True, nullable=False)
    cert_fingerprint: Mapped[str] = mapped_column(sa.Text, unique=True, nullable=False)
    firmware_version: Mapped[str] = mapped_column(sa.Text, nullable=False)
    transport_mode: Mapped[str] = mapped_column(
        sa.Text, nullable=False, server_default=sa.text("'ws_opus'")
    )
    active_profile_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), sa.ForeignKey("learner_profiles.id", ondelete="SET NULL")
    )
    active_profile_expires_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    led_color_map: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")
    )
    mic_muted_physical: Mapped[bool] = mapped_column(
        sa.Boolean, nullable=False, server_default=sa.text("false")
    )
    status: Mapped[str] = mapped_column(
        sa.Text, nullable=False, server_default=sa.text("'active'")
    )
    last_seen_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))


class NudgeSchedule(Base):
    __tablename__ = "nudge_schedules"
    __table_args__ = (
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
    )

    learner_profile_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    account_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    nudge_time_local: Mapped[time] = mapped_column(
        sa.Time, nullable=False, server_default=sa.text("'19:30'")
    )
    quiet_from: Mapped[time | None] = mapped_column(sa.Time)
    quiet_to: Mapped[time | None] = mapped_column(sa.Time)
    ignored_streak: Mapped[int] = mapped_column(
        sa.Integer, nullable=False, server_default=sa.text("0")
    )
    enabled: Mapped[bool] = mapped_column(
        sa.Boolean, nullable=False, server_default=sa.text("true")
    )


class VoiceSession(Base):
    __tablename__ = "voice_sessions"
    __table_args__ = (
        sa.CheckConstraint(
            "mode IN ('tutor', 'fluency', 'examiner', 'placement')", name="mode_valid"
        ),
        sa.CheckConstraint(
            "end_reason IS NULL OR end_reason IN "
            "('quota', 'idle', 'max_len', 'user', 'circuit_breaker', 'error')",
            name="end_reason_valid",
        ),
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    account_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    learner_profile_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    device_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), sa.ForeignKey("devices.id", ondelete="SET NULL")
    )
    mode: Mapped[str] = mapped_column(sa.Text, nullable=False)
    provider: Mapped[str] = mapped_column(sa.Text, nullable=False)
    context_compressed: Mapped[bool] = mapped_column(
        sa.Boolean, nullable=False, server_default=sa.text("true")
    )
    started_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
    )
    ended_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    billed_plan_sec: Mapped[int] = mapped_column(
        sa.Integer, nullable=False, server_default=sa.text("0")
    )
    billed_topup_sec: Mapped[int] = mapped_column(
        sa.Integer, nullable=False, server_default=sa.text("0")
    )
    cost_usd_micro: Mapped[int] = mapped_column(
        sa.BigInteger, nullable=False, server_default=sa.text("0")
    )
    end_reason: Mapped[str | None] = mapped_column(sa.Text)


class VoiceUsageDaily(Base):
    __tablename__ = "voice_usage_daily"
    __table_args__ = (
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
        sa.Index("idx_voice_usage_account_date", "account_id", "usage_date"),
    )

    learner_profile_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    usage_date: Mapped[date] = mapped_column(sa.Date, primary_key=True)
    account_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    used_plan_sec: Mapped[int] = mapped_column(
        sa.Integer, nullable=False, server_default=sa.text("0")
    )
    used_topup_sec: Mapped[int] = mapped_column(
        sa.Integer, nullable=False, server_default=sa.text("0")
    )


class Coach(Base):
    __tablename__ = "coaches"
    __table_args__ = (
        sa.CheckConstraint(
            "coach_type IN ('external_byoc', 'lingua_staff')", name="coach_type_valid"
        ),
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    email: Mapped[str] = mapped_column(sa.Text, unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(sa.Text, nullable=False)
    coach_type: Mapped[str] = mapped_column(sa.Text, nullable=False)
    verified_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    child_safety_signed_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    active: Mapped[bool] = mapped_column(
        sa.Boolean, nullable=False, server_default=sa.text("true")
    )


class CoachGrant(Base):
    __tablename__ = "coach_grants"
    __table_args__ = (
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
        sa.Index(
            "idx_coach_grants_active",
            "coach_id",
            "learner_profile_id",
            unique=True,
            postgresql_where=sa.text("revoked_at IS NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    coach_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), sa.ForeignKey("coaches.id"), nullable=False
    )
    account_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    learner_profile_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    scope: Mapped[list[str]] = mapped_column(
        ARRAY(sa.Text), nullable=False, server_default=sa.text("'{read_progress}'")
    )
    expires_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    granted_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
    )


class CoachCreditPack(Base):
    __tablename__ = "coach_credit_packs"
    __table_args__ = (
        sa.CheckConstraint("total_credits > 0", name="total_credits_positive"),
        sa.CheckConstraint(
            "remaining_credits >= 0 AND remaining_credits <= total_credits",
            name="remaining_credits_bounds",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    account_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), sa.ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False
    )
    payment_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), sa.ForeignKey("payments.id"), unique=True
    )
    total_credits: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    remaining_credits: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
    )


class PlacementSession(Base):
    __tablename__ = "placement_sessions"
    __table_args__ = (
        sa.CheckConstraint(
            "assigned_stage IS NULL OR assigned_stage BETWEEN 1 AND 6",
            name="assigned_stage_valid",
        ),
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    account_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    learner_profile_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    version: Mapped[str] = mapped_column(
        sa.Text, nullable=False, server_default=sa.text("'v1_web_adaptive'")
    )
    responses_json: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, server_default=sa.text("'[]'::jsonb")
    )
    assigned_stage: Mapped[int | None] = mapped_column(sa.Integer)
    estimated_vocab_families: Mapped[int | None] = mapped_column(sa.Integer)
    completed_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
    )


class VocabItem(Base):
    __tablename__ = "vocab_items"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    lemma: Mapped[str] = mapped_column(sa.Text, nullable=False)
    pos: Mapped[str | None] = mapped_column(sa.Text)
    ipa: Mapped[str | None] = mapped_column(sa.Text)
    meaning_vi: Mapped[str] = mapped_column(sa.Text, nullable=False)
    example_sentence: Mapped[str | None] = mapped_column(sa.Text)
    cefr_level: Mapped[str] = mapped_column(sa.Text, nullable=False)
    source_list: Mapped[str] = mapped_column(
        sa.Text, nullable=False, server_default=sa.text("'NGSL'")
    )
    family_rank: Mapped[int | None] = mapped_column(sa.Integer)


class FsrsCard(Base):
    __tablename__ = "fsrs_cards"
    __table_args__ = (
        sa.UniqueConstraint("learner_profile_id", "vocab_item_id", name="uq_fsrs_profile_vocab"),
        sa.UniqueConstraint("id", "account_id", name="uq_fsrs_cards_id_account"),
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
        sa.Index("idx_fsrs_due", "learner_profile_id", "due_at"),
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    account_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    learner_profile_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    vocab_item_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), sa.ForeignKey("vocab_items.id"), nullable=False
    )
    state: Mapped[int] = mapped_column(
        sa.SmallInteger, nullable=False, server_default=sa.text("0")
    )
    difficulty: Mapped[float] = mapped_column(
        sa.REAL, nullable=False, server_default=sa.text("5.0")
    )
    stability: Mapped[float] = mapped_column(
        sa.REAL, nullable=False, server_default=sa.text("1.0")
    )
    reps: Mapped[int] = mapped_column(
        sa.Integer, nullable=False, server_default=sa.text("0")
    )
    lapses: Mapped[int] = mapped_column(
        sa.Integer, nullable=False, server_default=sa.text("0")
    )
    last_review_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    due_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), nullable=False)


class FsrsReviewLog(Base):
    __tablename__ = "fsrs_review_logs"
    __table_args__ = (
        sa.CheckConstraint("rating BETWEEN 1 AND 4", name="rating_valid"),
        sa.ForeignKeyConstraint(
            ["card_id", "account_id"],
            ["fsrs_cards.id", "fsrs_cards.account_id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    account_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    card_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    rating: Mapped[int] = mapped_column(sa.SmallInteger, nullable=False)
    reviewed_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
    )
    state_before: Mapped[int | None] = mapped_column(sa.SmallInteger)
    stability_before: Mapped[float | None] = mapped_column(sa.REAL)
    difficulty_before: Mapped[float | None] = mapped_column(sa.REAL)
    elapsed_days: Mapped[float | None] = mapped_column(sa.REAL)
    scheduled_days: Mapped[float | None] = mapped_column(sa.REAL)


class SkillNode(Base):
    __tablename__ = "skill_nodes"
    __table_args__ = (
        sa.CheckConstraint(
            "strand IN ('input', 'output', 'language', 'fluency')", name="strand_valid"
        ),
        sa.CheckConstraint(
            "cefr_stage IS NULL OR cefr_stage BETWEEN 1 AND 6", name="cefr_stage_valid"
        ),
    )

    id: Mapped[str] = mapped_column(sa.Text, primary_key=True)
    strand: Mapped[str] = mapped_column(sa.Text, nullable=False)
    cefr_stage: Mapped[int | None] = mapped_column(sa.Integer)
    parent_id: Mapped[str | None] = mapped_column(
        sa.Text, sa.ForeignKey("skill_nodes.id")
    )


class LearnerSkillState(Base):
    __tablename__ = "learner_skill_state"
    __table_args__ = (
        sa.CheckConstraint("mastery BETWEEN 0 AND 1", name="mastery_bounds"),
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
    )

    learner_profile_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    skill_id: Mapped[str] = mapped_column(
        sa.Text, sa.ForeignKey("skill_nodes.id"), primary_key=True
    )
    account_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    mastery: Mapped[float] = mapped_column(
        sa.REAL, nullable=False, server_default=sa.text("0")
    )
    confidence: Mapped[float] = mapped_column(
        sa.REAL, nullable=False, server_default=sa.text("0")
    )
    evidence_count: Mapped[int] = mapped_column(
        sa.Integer, nullable=False, server_default=sa.text("0")
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
    )


class DailyTask(Base):
    __tablename__ = "daily_tasks"
    __table_args__ = (
        sa.CheckConstraint(
            "strand IN ('input', 'output', 'language', 'fluency')", name="strand_valid"
        ),
        sa.CheckConstraint("duration_min > 0", name="duration_positive"),
        sa.CheckConstraint("source IN ('ai_planner', 'coach')", name="source_valid"),
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
        sa.Index("idx_daily_tasks_lookup", "learner_profile_id", "task_date"),
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    account_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    learner_profile_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    task_date: Mapped[date] = mapped_column(sa.Date, nullable=False)
    strand: Mapped[str] = mapped_column(sa.Text, nullable=False)
    title: Mapped[str] = mapped_column(sa.Text, nullable=False)
    duration_min: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    source: Mapped[str] = mapped_column(
        sa.Text, nullable=False, server_default=sa.text("'ai_planner'")
    )
    rationale: Mapped[str | None] = mapped_column(sa.Text)
    completed: Mapped[bool] = mapped_column(
        sa.Boolean, nullable=False, server_default=sa.text("false")
    )


class TestFormConversion(Base):
    __tablename__ = "test_form_conversions"
    __table_args__ = (
        sa.CheckConstraint("skill IN ('listening', 'reading')", name="skill_valid"),
        sa.CheckConstraint(
            "module IN ('academic', 'general', 'cambridge_sim')", name="module_valid"
        ),
        sa.CheckConstraint("raw_score BETWEEN 0 AND 40", name="raw_score_bounds"),
    )

    test_form_id: Mapped[str] = mapped_column(sa.Text, primary_key=True)
    skill: Mapped[str] = mapped_column(sa.Text, primary_key=True)
    raw_score: Mapped[int] = mapped_column(sa.Integer, primary_key=True)
    module: Mapped[str] = mapped_column(
        sa.Text, nullable=False, server_default=sa.text("'academic'")
    )
    band: Mapped[Decimal] = mapped_column(sa.Numeric(2, 1), nullable=False)


class Assessment(Base):
    __tablename__ = "assessments"
    __table_args__ = (
        sa.CheckConstraint(
            "skill IN ('listening', 'reading', 'writing', 'speaking')", name="skill_valid"
        ),
        sa.CheckConstraint(
            "status IN ('pending_review', 'ai_graded', 'coach_reviewed', 'needs_regrade')",
            name="status_valid",
        ),
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    account_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    learner_profile_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    skill: Mapped[str] = mapped_column(sa.Text, nullable=False)
    test_form_id: Mapped[str] = mapped_column(sa.Text, nullable=False)
    raw_correct: Mapped[int | None] = mapped_column(sa.Integer)
    raw_total: Mapped[int | None] = mapped_column(sa.Integer)
    ai_band_low: Mapped[Decimal | None] = mapped_column(sa.Numeric(2, 1))
    ai_band_high: Mapped[Decimal | None] = mapped_column(sa.Numeric(2, 1))
    ai_confidence: Mapped[float | None] = mapped_column(sa.REAL)
    coach_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), sa.ForeignKey("coaches.id")
    )
    coach_band: Mapped[Decimal | None] = mapped_column(sa.Numeric(2, 1))
    credit_pack_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), sa.ForeignKey("coach_credit_packs.id")
    )
    criteria_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    rubric_version: Mapped[str] = mapped_column(sa.Text, nullable=False)
    model_version: Mapped[str] = mapped_column(sa.Text, nullable=False)
    archival_audio_key: Mapped[str | None] = mapped_column(sa.Text)
    audio_retain_until: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    coach_note: Mapped[str | None] = mapped_column(sa.Text)
    status: Mapped[str] = mapped_column(
        sa.Text, nullable=False, server_default=sa.text("'pending_review'")
    )
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
    )


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True, autoincrement=True)
    actor_type: Mapped[str] = mapped_column(sa.Text, nullable=False)
    actor_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    account_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    action: Mapped[str] = mapped_column(sa.Text, nullable=False)
    target_type: Mapped[str | None] = mapped_column(sa.Text)
    target_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
    )
    meta: Mapped[dict[str, Any] | None] = mapped_column(JSONB)


class DeletionRequest(Base):
    __tablename__ = "deletion_requests"
    __table_args__ = (
        sa.CheckConstraint("scope IN ('audio', 'transcripts', 'all')", name="scope_valid"),
        sa.ForeignKeyConstraint(
            ["learner_profile_id", "account_id"],
            ["learner_profiles.id", "learner_profiles.account_id"],
            ondelete="CASCADE",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    account_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    learner_profile_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    requested_by: Mapped[str] = mapped_column(sa.Text, nullable=False)
    requested_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
    )
    completed_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    scope: Mapped[str] = mapped_column(sa.Text, nullable=False)
