import os
import uuid

import pytest
from sqlalchemy import create_engine, text


@pytest.fixture()
def pg_engine():
    db_url = os.getenv("POSTGRES_URL")
    if not db_url:
        pytest.skip("POSTGRES_URL not set; start docker-compose and export POSTGRES_URL")

    engine = create_engine(db_url, pool_pre_ping=True)
    schema = f"test_{uuid.uuid4().hex}"

    with engine.begin() as conn:
        conn.exec_driver_sql(f'CREATE SCHEMA "{schema}"')
        conn.exec_driver_sql(f'SET search_path TO "{schema}"')

        conn.exec_driver_sql(
            """
            CREATE TABLE source_changes (
                account_id INTEGER NOT NULL,
                op_type TEXT NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL
            )
            """
        )
        conn.exec_driver_sql(
            """
            CREATE TABLE target_accounts (
                account_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL
            )
            """
        )
        conn.exec_driver_sql(
            """
            CREATE TABLE dim_accounts (
                account_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                is_current BOOLEAN NOT NULL,
                effective_from TIMESTAMPTZ NOT NULL,
                effective_to TIMESTAMPTZ
            )
            """
        )
        conn.exec_driver_sql(
            """
            CREATE TABLE source_accounts (
                account_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL
            )
            """
        )
        conn.exec_driver_sql(
            """
            CREATE TABLE source_transactions (
                account_id INTEGER NOT NULL,
                amount INTEGER NOT NULL,
                business_date DATE NOT NULL
            )
            """
        )
        conn.exec_driver_sql(
            """
            CREATE TABLE target_transactions (
                account_id INTEGER NOT NULL,
                amount INTEGER NOT NULL,
                business_date DATE NOT NULL
            )
            """
        )

        conn.execute(
            text(
                """
                INSERT INTO source_changes(account_id, op_type, updated_at)
                VALUES (1, 'U', now()), (2, 'D', now()), (3, 'I', now())
                """
            )
        )
        conn.execute(
            text(
                """
                INSERT INTO target_accounts(account_id, name)
                VALUES (1, 'Acme'), (3, 'Beta')
                """
            )
        )
        conn.execute(
            text(
                """
                INSERT INTO dim_accounts(account_id, name, is_current, effective_from, effective_to)
                VALUES
                    (1, 'Acme-Old', false, now() - interval '30 days', now() - interval '1 day'),
                    (1, 'Acme-New', true, now(), NULL),
                    (3, 'Beta', true, now(), NULL)
                """
            )
        )
        conn.execute(
            text(
                """
                INSERT INTO source_accounts(account_id, name)
                VALUES (1, 'Acme'), (3, 'Beta')
                """
            )
        )
        conn.execute(
            text(
                """
                INSERT INTO source_transactions(account_id, amount, business_date)
                VALUES (1, 100, '2024-01-01'), (3, 200, '2024-01-01')
                """
            )
        )
        conn.execute(
            text(
                """
                INSERT INTO target_transactions(account_id, amount, business_date)
                VALUES (1, 100, '2024-01-01'), (3, 200, '2024-01-01')
                """
            )
        )

    try:
        yield engine, schema
    finally:
        with engine.begin() as conn:
            conn.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
        engine.dispose()


def _set_search_path(conn, schema: str) -> None:
    conn.exec_driver_sql(f'SET search_path TO "{schema}"')


@pytest.mark.integration
@pytest.mark.data_quality
@pytest.mark.postgres
def test_cdc_deletes_applied(pg_engine):
    engine, schema = pg_engine
    with engine.connect() as conn:
        _set_search_path(conn, schema)
        row = conn.execute(
            text(
                """
                SELECT s.account_id
                FROM source_changes s
                LEFT JOIN target_accounts t ON s.account_id = t.account_id
                WHERE s.op_type = 'D' AND t.account_id IS NOT NULL
                """
            )
        ).fetchone()
        assert row is None


@pytest.mark.integration
@pytest.mark.data_quality
@pytest.mark.postgres
def test_scd_type2_single_active(pg_engine):
    engine, schema = pg_engine
    with engine.connect() as conn:
        _set_search_path(conn, schema)
        row = conn.execute(
            text(
                """
                SELECT account_id
                FROM dim_accounts
                WHERE is_current = true
                GROUP BY account_id
                HAVING COUNT(*) > 1
                """
            )
        ).fetchone()
        assert row is None


@pytest.mark.integration
@pytest.mark.data_quality
@pytest.mark.postgres
def test_reconciliation_counts(pg_engine):
    engine, schema = pg_engine
    with engine.connect() as conn:
        _set_search_path(conn, schema)
        src = conn.execute(text("SELECT COUNT(*) FROM source_accounts")).fetchone()[0]
        tgt = conn.execute(text("SELECT COUNT(*) FROM target_accounts")).fetchone()[0]
        assert src == tgt


@pytest.mark.integration
@pytest.mark.data_quality
@pytest.mark.postgres
def test_reconciliation_aggregates(pg_engine):
    engine, schema = pg_engine
    with engine.connect() as conn:
        _set_search_path(conn, schema)
        src = conn.execute(
            text("SELECT COUNT(*), SUM(amount) FROM source_transactions")
        ).fetchone()
        tgt = conn.execute(
            text("SELECT COUNT(*), SUM(amount) FROM target_transactions")
        ).fetchone()
        assert src == tgt
