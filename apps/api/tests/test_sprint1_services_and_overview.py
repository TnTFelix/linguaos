from datetime import UTC, date, datetime

import httpx
import pytest

from app.domain.runtime_services import (
    ConsentRecord,
    IdempotentPaymentProcessor,
    InMemoryQuotaStore,
    PinAuthState,
    assert_voice_consent_valid,
    evaluate_adaptive_placement,
    generate_four_strands_plan,
    hash_secret,
    issue_step_up_token,
    schedule_fsrs_review,
    verify_owner_pin,
    verify_step_up_token,
)
from app.main import app


def test_pin_lockout_and_step_up_jwt() -> None:
    now = datetime.now(UTC)
    state = PinAuthState(pin_hash=hash_secret("135790"))

    assert verify_owner_pin(state, "135790", now) is True
    for _ in range(5):
        assert verify_owner_pin(state, "999999", now) is False

    assert state.locked_until is not None
    with pytest.raises(PermissionError, match="PIN_LOCKED"):
        verify_owner_pin(state, "135790", now)

    token = issue_step_up_token("acc-123", "test-secret-key-at-least-32-chars!!", ttl_minutes=5)
    assert verify_step_up_token(token, "acc-123", "test-secret-key-at-least-32-chars!!") is True
    with pytest.raises(PermissionError, match="STEP_UP_SCOPE_MISMATCH"):
        verify_step_up_token(token, "acc-other", "test-secret-key-at-least-32-chars!!")


def test_dual_consent_enforcement_under_16() -> None:
    today = date(2026, 11, 29)
    # Only guardian consented -> child missing -> MUST fail
    with pytest.raises(PermissionError, match="CONSENT_MISSING"):
        assert_voice_consent_valid(
            birth_year=2014,
            birth_month=6,
            today=today,
            consents=[
                ConsentRecord(subject="guardian", purpose="voice_processing"),
                ConsentRecord(subject="guardian", purpose="cross_border"),
            ],
        )

    # Both child & guardian consented, then guardian withdraws -> MUST fail immediately
    with pytest.raises(PermissionError, match="CONSENT_MISSING"):
        assert_voice_consent_valid(
            birth_year=2014,
            birth_month=6,
            today=today,
            consents=[
                ConsentRecord(subject="child", purpose="voice_processing"),
                ConsentRecord(
                    subject="guardian",
                    purpose="voice_processing",
                    withdrawn_at=datetime.now(UTC),
                ),
                ConsentRecord(subject="child", purpose="cross_border"),
                ConsentRecord(subject="guardian", purpose="cross_border"),
            ],
        )


def test_fsrs_planner_and_placement_engines() -> None:
    now = datetime.now(UTC)
    card, r1 = schedule_fsrs_review(rating=3, now=now)
    _, r2 = schedule_fsrs_review(rating=3, now=r1.due_at, existing_card=card)
    assert r2.due_at > r1.due_at

    general_tasks = generate_four_strands_plan(20, goal="general")
    assert [t.duration_min for t in general_tasks] == [5, 5, 5, 5]

    ielts_tasks = generate_four_strands_plan(20, goal="ielts")
    assert sum(t.duration_min for t in ielts_tasks) == 20
    assert ielts_tasks[1].strand == "output" and ielts_tasks[1].duration_min == 6

    stage, vocab = evaluate_adaptive_placement([5, 5, 6, 4])
    assert stage == 5 and vocab == 7500


def test_quota_no_phantom_drain_and_webhook_idempotency() -> None:
    store = InMemoryQuotaStore(account_topup_rem={"acc-fam": 100})
    ok, p_sec, t_sec = store.consume(
        account_id="acc-fam",
        profile_id="kid",
        local_date="2026-11-29",
        consumed_sec=900,
        profile_limit_sec=900,
        account_limit_sec=2100,
    )
    assert (ok, p_sec, t_sec) == (True, 900, 0)

    # Requesting 150s when plan_rem=0 and topup=100 -> denied, zero state mutation!
    ok_denied, _, _ = store.consume(
        account_id="acc-fam",
        profile_id="kid",
        local_date="2026-11-29",
        consumed_sec=150,
        profile_limit_sec=900,
        account_limit_sec=2100,
    )
    assert ok_denied is False
    assert store.account_used[("acc-fam", "2026-11-29")] == 900
    assert store.account_topup_rem["acc-fam"] == 100

    # Adult still has full remaining family plan (2100 - 900 = 1200s)!
    ok_adult, p_adult, t_adult = store.consume(
        account_id="acc-fam",
        profile_id="adult",
        local_date="2026-11-29",
        consumed_sec=1200,
        profile_limit_sec=1200,
        account_limit_sec=2100,
    )
    assert (ok_adult, p_adult, t_adult) == (True, 1200, 0)

    processor = IdempotentPaymentProcessor()
    results = [
        processor.process_topup_webhook(
            idempotency_key="webhook-dup-1", account_id="acc-fam", seconds=3600
        )
        for _ in range(10)
    ]
    assert results == [True] + [False] * 9
    assert processor.credited_topup_sec["acc-fam"] == 3600


async def test_overview_and_self_test_endpoints() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        st_resp = await client.get("/api/system/self-test")
        assert st_resp.status_code == 200
        body = st_resp.json()
        assert body["status"] == "PASS"
        assert body["passed_count"] == body["total_count"] == 8

        html_resp = await client.get("/overview")
        assert html_resp.status_code == 200
        assert "LinguaOS Master Blueprint v2.2" in html_resp.text

        webapp_resp = await client.get("/app")
        assert webapp_resp.status_code == 200
        assert "Hôm nay ai đang học?" in webapp_resp.text
