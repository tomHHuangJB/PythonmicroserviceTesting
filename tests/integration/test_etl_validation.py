import pytest
from sqlalchemy import create_engine, text


@pytest.fixture()
def etl_engine(tmp_path):
    db_path = tmp_path / "etl.db"
    engine = create_engine(f"sqlite:///{db_path}")

    with engine.begin() as conn:
        conn.exec_driver_sql(
            """
            CREATE TABLE source_changes (
                account_id INTEGER NOT NULL,
                op_type TEXT NOT NULL,
                updated_at TEXT NOT NULL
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
                is_current INTEGER NOT NULL,
                effective_from TEXT NOT NULL,
                effective_to TEXT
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
                business_date TEXT NOT NULL
            )
            """
        )
        conn.exec_driver_sql(
            """
            CREATE TABLE target_transactions (
                account_id INTEGER NOT NULL,
                amount INTEGER NOT NULL,
                business_date TEXT NOT NULL
            )
            """
        )

        conn.execute(
            text(
                """
                INSERT INTO source_changes(account_id, op_type, updated_at)
                VALUES (1, 'U', '2024-01-01'), (2, 'D', '2024-01-02'), (3, 'I', '2024-01-03')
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
                    (1, 'Acme-Old', 0, '2023-01-01', '2023-12-31'),
                    (1, 'Acme-New', 1, '2024-01-01', NULL),
                    (3, 'Beta', 1, '2024-01-01', NULL)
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

    yield engine
    engine.dispose()


@pytest.mark.integration
@pytest.mark.data_quality
def test_cdc_deletes_applied(etl_engine):
    with etl_engine.connect() as conn:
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
def test_scd_type2_single_active(etl_engine):
    with etl_engine.connect() as conn:
        row = conn.execute(
            text(
                """
                SELECT account_id
                FROM dim_accounts
                WHERE is_current = 1
                GROUP BY account_id
                HAVING COUNT(*) > 1
                """
            )
        ).fetchone()
        assert row is None


@pytest.mark.integration
@pytest.mark.data_quality
def test_reconciliation_counts(etl_engine):
    with etl_engine.connect() as conn:
        src = conn.execute(text("SELECT COUNT(*) FROM source_accounts")).fetchone()[0]
        tgt = conn.execute(text("SELECT COUNT(*) FROM target_accounts")).fetchone()[0]
        assert src == tgt


@pytest.mark.integration
@pytest.mark.data_quality
def test_reconciliation_aggregates(etl_engine):
    with etl_engine.connect() as conn:
        src = conn.execute(
            text("SELECT COUNT(*), SUM(amount) FROM source_transactions")
        ).fetchone()
        tgt = conn.execute(
            text("SELECT COUNT(*), SUM(amount) FROM target_transactions")
        ).fetchone()
        assert src == tgt
