import io
from contextlib import redirect_stdout
from pathlib import Path

import httpx
from alembic import command
from alembic.config import Config
from sqlalchemy import Column

from app.db import models  # noqa: F401
from app.db.base import Base
from app.main import app

EXPECTED_TABLES: set[str] = {
    "plans",
    "accounts",
    "subscriptions",
    "payments",
    "voice_topup_packs",
    "learner_profiles",
    "consents",
    "devices",
    "nudge_schedules",
    "voice_sessions",
    "voice_usage_daily",
    "coaches",
    "coach_grants",
    "coach_credit_packs",
    "placement_sessions",
    "vocab_items",
    "fsrs_cards",
    "fsrs_review_logs",
    "skill_nodes",
    "learner_skill_state",
    "daily_tasks",
    "test_form_conversions",
    "assessments",
    "audit_logs",
    "deletion_requests",
}


def test_sqlalchemy_metadata_completeness() -> None:
    registered = set(Base.metadata.tables.keys())
    assert registered == EXPECTED_TABLES

    fsrs_fks: list[tuple[str, ...]] = []
    for fk in Base.metadata.tables["fsrs_cards"].foreign_keys:
        if fk.constraint is not None:
            cols: list[Column[object]] = list(fk.constraint.columns)
            fsrs_fks.append(tuple(col.name for col in cols))
    assert ("learner_profile_id", "account_id") in fsrs_fks


def test_alembic_bidirectional_offline_sql_generation() -> None:
    api_root = Path(__file__).resolve().parents[1]
    alembic_cfg = Config(str(api_root / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(api_root / "alembic"))

    up_buf = io.StringIO()
    with redirect_stdout(up_buf):
        command.upgrade(alembic_cfg, "head", sql=True)
    up_sql = up_buf.getvalue()

    assert "CREATE OR REPLACE FUNCTION app_current_account_id()" in up_sql
    assert "ALTER TABLE learner_profiles FORCE ROW LEVEL SECURITY;" in up_sql
    assert "ALTER TABLE fsrs_cards FORCE ROW LEVEL SECURITY;" in up_sql
    assert "INSERT INTO plans" in up_sql
    assert "'ielts_sprint'" in up_sql

    down_buf = io.StringIO()
    with redirect_stdout(down_buf):
        command.downgrade(alembic_cfg, "0001_initial_schema_v2_2:base", sql=True)
    down_sql = down_buf.getvalue()

    assert "DROP TABLE deletion_requests;" in down_sql
    assert "DROP TABLE plans;" in down_sql
    assert "DROP FUNCTION IF EXISTS app_current_account_id();" in down_sql


async def test_health_endpoint_and_request_id_header() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/health", headers={"X-Request-ID": "req-test-001"})
    assert resp.status_code == 200
    assert resp.headers["X-Request-ID"] == "req-test-001"
    assert resp.json()["status"] == "ok"
