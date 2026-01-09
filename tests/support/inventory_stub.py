from fastapi import FastAPI


# This is a tiny stub service used for local/CI E2E tests.
# It pretends to be the external inventory system and always
# returns success so the orders service can create orders.
app = FastAPI(title="inventory-stub")


@app.post("/reserve")
def reserve() -> dict:
    # In a real service, we'd validate items and reserve stock.
    # For E2E tests we simply return OK.
    return {"status": "reserved"}
