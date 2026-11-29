"""Sprint 1 core domain & runtime engines: Auth/PIN, Consent, FSRS, Planner, Placement, Quota."""

from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Any

import fsrs
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.domain.pedagogy import is_under_16_conservative

_hasher = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=2)


# ===== 1. Auth, Argon2id PIN Lockout & Step-up JWT (S1-03, S1-04) =====
@dataclass
class PinAuthState:
    pin_hash: str
    failed_count: int = 0
    locked_until: datetime | None = None


def hash_secret(secret: str) -> str:
    return str(_hasher.hash(secret))


def verify_owner_pin(state: PinAuthState, candidate_pin: str, now: datetime) -> bool:
    if state.locked_until is not None and now < state.locked_until:
        raise PermissionError("PIN_LOCKED")

    try:
        _hasher.verify(state.pin_hash, candidate_pin)
    except VerifyMismatchError:
        state.failed_count += 1
        if state.failed_count >= 5:
            backoff_minutes = min(60, 2 ** (state.failed_count - 5) * 5)
            state.locked_until = now + timedelta(minutes=backoff_minutes)
        return False

    state.failed_count = 0
    state.locked_until = None
    return True


def issue_step_up_token(account_id: str, secret: str, ttl_minutes: int = 5) -> str:
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": account_id,
        "scope": "owner_step_up",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=ttl_minutes)).timestamp()),
    }
    return str(jwt.encode(payload, secret, algorithm="HS256"))


def verify_step_up_token(token: str, expected_account_id: str, secret: str) -> bool:
    try:
        decoded = jwt.decode(token, secret, algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise PermissionError("STEP_UP_INVALID_OR_EXPIRED") from exc
    if decoded.get("scope") != "owner_step_up" or decoded.get("sub") != expected_account_id:
        raise PermissionError("STEP_UP_SCOPE_MISMATCH")
    return True


# ===== 2. Dual Consent Gate for Under-16 Profiles (S1-06) =====
@dataclass(frozen=True)
class ConsentRecord:
    subject: str  # 'child' | 'guardian' | 'self'
    purpose: str
    withdrawn_at: datetime | None = None


def assert_voice_consent_valid(
    *,
    birth_year: int,
    birth_month: int,
    today: date,
    consents: list[ConsentRecord],
    require_retention: bool = False,
) -> None:
    required_purposes = {"voice_processing", "cross_border"}
    if require_retention:
        required_purposes.add("audio_retention")

    under_16 = is_under_16_conservative(birth_year, birth_month, today)
    required_subjects = {"child", "guardian"} if under_16 else {"self"}

    for purpose in required_purposes:
        active_subjects = {
            c.subject for c in consents if c.purpose == purpose and c.withdrawn_at is None
        }
        if not required_subjects.issubset(active_subjects):
            raise PermissionError(f"CONSENT_MISSING:{purpose}")


# ===== 3. Server-Side FSRS Scheduler (S1-09) =====
@dataclass(frozen=True)
class FsrsReviewResult:
    state: int
    stability: float
    difficulty: float
    due_at: datetime
    reviewed_at: datetime


def schedule_fsrs_review(
    *,
    rating: int,
    now: datetime,
    existing_card: fsrs.Card | None = None,
) -> tuple[fsrs.Card, FsrsReviewResult]:
    if rating not in (1, 2, 3, 4):
        raise ValueError("Rating must be 1 (Again), 2 (Hard), 3 (Good), or 4 (Easy)")

    scheduler = fsrs.Scheduler()
    card = existing_card if existing_card is not None else fsrs.Card()
    fsrs_rating = fsrs.Rating(rating)
    updated_card, review_log = scheduler.review_card(card, fsrs_rating, now)
    result = FsrsReviewResult(
        state=int(updated_card.state),
        stability=float(updated_card.stability or 0.0),
        difficulty=float(updated_card.difficulty or 0.0),
        due_at=updated_card.due,
        reviewed_at=review_log.review_datetime,
    )
    return updated_card, result


# ===== 4. Four Strands Daily Planner & Adaptive Placement v1 (S1-10, S1-15) =====
@dataclass(frozen=True)
class PlannedTask:
    strand: str
    title: str
    duration_min: int
    rationale: str


def generate_four_strands_plan(total_minutes: int, goal: str = "general") -> list[PlannedTask]:
    if total_minutes < 12:
        raise ValueError("Minimum daily budget is 12 minutes")

    if goal == "ielts":
        weights = {"input": 0.20, "output": 0.30, "language": 0.25, "fluency": 0.25}
        reason = "IELTS Sprint shift (20/30/25/25): tang Output luyen Speaking/Writing co kiem soat"
    else:
        weights = {"input": 0.25, "output": 0.25, "language": 0.25, "fluency": 0.25}
        reason = "Chuan can bang Four Strands (25/25/25/25) cua Paul Nation"

    titles = {
        "input": "Nghe & Doc hieu ngu canh vua suc (i+1)",
        "output": "Hoi thoai phan xa voi Loa AI / Viet ngan",
        "language": "On the tu vung FSRS & Luyen am vi muc tieu",
        "fluency": "Shadowing toc do tu nhien khong tu moi",
    }

    allocated: dict[str, int] = {}
    running = 0
    strands = ["input", "output", "language", "fluency"]
    for idx, strand in enumerate(strands):
        if idx < 3:
            mins = max(1, round(total_minutes * weights[strand]))
            allocated[strand] = mins
            running += mins
        else:
            allocated[strand] = max(1, total_minutes - running)

    return [
        PlannedTask(strand=s, title=titles[s], duration_min=allocated[s], rationale=reason)
        for s in strands
    ]


def evaluate_adaptive_placement(item_stages_passed: list[int]) -> tuple[int, int]:
    """Return (assigned_cefr_stage 1..6, estimated_vocab_families) from adaptive answers."""
    if not item_stages_passed:
        return 1, 600
    avg_stage = round(sum(item_stages_passed) / len(item_stages_passed))
    stage = max(1, min(6, avg_stage))
    vocab_map = {1: 800, 2: 2200, 3: 4000, 4: 6000, 5: 7500, 6: 8800}
    return stage, vocab_map[stage]


# ===== 5. Atomic Quota + Top-up Engine & Idempotent Webhook Ledger (S1-11, S1-12) =====
@dataclass
class InMemoryQuotaStore:
    """Reference state engine mirroring the exact semantics of QUOTA_LUA_SCRIPT (§9.5)."""

    profile_used: dict[tuple[str, str], int] = field(default_factory=dict)
    account_used: dict[tuple[str, str], int] = field(default_factory=dict)
    account_topup_rem: dict[str, int] = field(default_factory=dict)

    def consume(
        self,
        *,
        account_id: str,
        profile_id: str,
        local_date: str,
        consumed_sec: int,
        profile_limit_sec: int,
        account_limit_sec: int,
    ) -> tuple[bool, int, int]:
        p_key = (profile_id, local_date)
        a_key = (account_id, local_date)

        p_used = self.profile_used.get(p_key, 0)
        a_used = self.account_used.get(a_key, 0)
        topup = self.account_topup_rem.get(account_id, 0)

        p_rem = max(0, profile_limit_sec - p_used)
        a_rem = max(0, account_limit_sec - a_used)
        plan_rem = min(p_rem, a_rem)

        if plan_rem + topup < consumed_sec:
            return False, 0, 0

        from_plan = min(consumed_sec, plan_rem)
        from_topup = consumed_sec - from_plan

        if from_plan > 0:
            self.profile_used[p_key] = p_used + from_plan
            self.account_used[a_key] = a_used + from_plan
        if from_topup > 0:
            self.account_topup_rem[account_id] = topup - from_topup

        return True, from_plan, from_topup


@dataclass
class IdempotentPaymentProcessor:
    seen_keys: set[str] = field(default_factory=set)
    credited_topup_sec: dict[str, int] = field(default_factory=dict)

    def process_topup_webhook(
        self, *, idempotency_key: str, account_id: str, seconds: int
    ) -> bool:
        if idempotency_key in self.seen_keys:
            return False
        self.seen_keys.add(idempotency_key)
        self.credited_topup_sec[account_id] = (
            self.credited_topup_sec.get(account_id, 0) + seconds
        )
        return True
