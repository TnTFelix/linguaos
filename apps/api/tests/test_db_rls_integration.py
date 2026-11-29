import socket
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import get_settings


def _postgres_reachable(host: str = "localhost", port: int = 5432) -> bool:
    try:
        with socket.create_connection((host, port), timeout=0.5):
            return True
    except OSError:
        return False


@pytest.mark.skipif(
    not _postgres_reachable(),
    reason="PostgreSQL server not running on localhost:5432 (run via Docker Compose or CI)",
)
async def test_live_rls_isolation_and_constraints() -> None:
    settings = get_settings()
    admin_engine = create_async_engine(settings.database_migration_url)
    app_engine = create_async_engine(settings.database_url)

    acc_a = uuid4()
    acc_b = uuid4()
    prof_a = uuid4()
    prof_b = uuid4()

    try:
        async with admin_engine.begin() as conn:
            await conn.execute(
                text(
                    "INSERT INTO accounts (id, email, password_hash, owner_pin_hash) "
                    "VALUES (:a, :ea, 'h', 'p'), (:b, :eb, 'h', 'p')"
                ),
                {
                    "a": acc_a,
                    "ea": f"a-{acc_a}@example.com",
                    "b": acc_b,
                    "eb": f"b-{acc_b}@example.com",
                },
            )
            await conn.execute(
                text(
                    "INSERT INTO learner_profiles "
                    "(id, account_id, profile_type, display_name, birth_year, birth_month) "
                    "VALUES (:pa, :a, 'kid', 'Be A', 2016, 5), (:pb, :b, 'teen', 'Teen B', 2012, 8)"
                ),
                {"pa": prof_a, "a": acc_a, "pb": prof_b, "b": acc_b},
            )

        # 1. Empty string in app.account_id must return 0 rows, NOT crash UUID cast
        async with app_engine.begin() as conn:
            await conn.execute(text("SELECT set_config('app.account_id', '', true)"))
            rows = (await conn.execute(text("SELECT id FROM learner_profiles"))).fetchall()
            assert rows == []

        # 2. Account A strictly sees only its own profile and cannot update Account B
        async with app_engine.begin() as conn:
            await conn.execute(
                text("SELECT set_config('app.account_id', :aid, true)"), {"aid": str(acc_a)}
            )
            visible = (await conn.execute(text("SELECT id FROM learner_profiles"))).scalars().all()
            assert visible == [prof_a]

            upd = await conn.execute(
                text("UPDATE learner_profiles SET display_name = 'Hacked' WHERE id = :pb"),
                {"pb": prof_b},
            )
            assert upd.rowcount == 0

        # 3. Partial unique index blocks two active subscriptions on the same account
        with pytest.raises(IntegrityError):
            async with admin_engine.begin() as conn:
                await conn.execute(
                    text(
                        "INSERT INTO subscriptions "
                        "(account_id, plan_code, status, current_period_end, provider) VALUES "
                        "(:a, 'individual', 'active', now() + interval '30 days', 'payos'), "
                        "(:a, 'family', 'trial', now() + interval '7 days', 'payos')"
                    ),
                    {"a": acc_a},
                )
    finally:
        async with admin_engine.begin() as conn:
            await conn.execute(
                text("DELETE FROM accounts WHERE id IN (:a, :b)"), {"a": acc_a, "b": acc_b}
            )
        await admin_engine.dispose()
        await app_engine.dispose()
