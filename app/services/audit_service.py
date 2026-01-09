from app.db import SessionLocal
from app.models import Audit


def write_audit(order_id: int, action: str = "ORDER_CREATED") -> None:
    # Separate DB session to mimic async background task behavior.
    db = SessionLocal()
    try:
        # Create an audit record linked to the order.
        audit = Audit(order_id=order_id, action=action)
        db.add(audit)
        db.commit()
    finally:
        # Always close the session to avoid connection leaks.
        db.close()
