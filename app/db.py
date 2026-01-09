from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.models import Base


# For SQLite we must disable same-thread checks because the test client
# uses a different thread to execute requests.
connect_args = {}
if settings.database_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

# Create the SQLAlchemy engine (database connection factory).
engine = create_engine(settings.database_url, connect_args=connect_args, pool_pre_ping=True)

# SessionLocal will be used by FastAPI dependencies to get a DB session.
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def init_db() -> None:
    # Create tables if they don't exist (simple demo setup).
    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_columns()


def _ensure_sqlite_columns() -> None:
    # Lightweight SQLite "migration" for local dev.
    if not settings.database_url.startswith("sqlite"):
        return

    with engine.begin() as conn:
        columns = {
            row[1]
            for row in conn.execute(text("PRAGMA table_info(orders)")).fetchall()
        }
        if "idempotency_key" not in columns:
            conn.execute(text("ALTER TABLE orders ADD COLUMN idempotency_key VARCHAR"))
        if "updated_at" not in columns:
            conn.execute(text("ALTER TABLE orders ADD COLUMN updated_at DATETIME"))
            conn.execute(text("UPDATE orders SET updated_at = created_at WHERE updated_at IS NULL"))


def get_db():
    # Dependency generator for FastAPI to provide a DB session per request.
    db = SessionLocal()
    try:
        yield db
    finally:
        # Always close the session so connections return to the pool.
        db.close()
