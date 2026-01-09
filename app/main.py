from contextlib import asynccontextmanager
from uuid import uuid4

import httpx
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    FastAPI,
    Header,
    HTTPException,
    Query,
    Request,
)
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.auth import require_scopes
from app.config import settings
from app.db import get_db, init_db
from app.schemas import OrderCreate, OrderListResponse, OrderResponse, OrderStatus, OrderUpdate
from app.services.audit_service import write_audit
from app.services.event_service import publish_event
from app.services.exceptions import InventoryOutOfStock, InventoryUnavailable
from app.services.inventory_client import InventoryClient
from app.services.order_service import OrderService


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Lifespan runs once at startup/shutdown; good place to init DB.
    init_db()

    # Create a shared HTTP client for inventory calls.
    # This avoids creating a new socket per request under load.
    limits = httpx.Limits(max_connections=200, max_keepalive_connections=50)
    client = httpx.AsyncClient(timeout=5.0, limits=limits)
    app.state.inventory_client = InventoryClient(
        settings.inventory_url,
        client=client,
        retry_attempts=settings.inventory_retry_attempts,
        retry_base_delay=settings.inventory_retry_base_delay,
    )

    try:
        yield
    finally:
        # Close the shared client to release sockets.
        await client.aclose()


# Create the FastAPI app with a lifespan hook.
app = FastAPI(title=settings.app_name, version=settings.app_version, lifespan=lifespan)

if settings.cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["*"],
    )


def _problem_detail(
    request: Request,
    status_code: int,
    title: str,
    detail: str,
    errors: list[dict] | None = None,
) -> JSONResponse:
    payload = {
        "type": "about:blank",
        "title": title,
        "status": status_code,
        "detail": detail,
        "instance": str(request.url.path),
        "request_id": getattr(request.state, "request_id", None),
    }
    if errors:
        payload["errors"] = errors
    return JSONResponse(
        status_code=status_code,
        content=payload,
        media_type="application/problem+json",
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    return _problem_detail(
        request,
        status_code=exc.status_code,
        title="request failed",
        detail=str(exc.detail),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    return _problem_detail(
        request,
        status_code=400,
        title="validation error",
        detail="request validation failed",
        errors=jsonable_encoder(exc.errors()),
    )


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = request.headers.get("X-Request-Id", str(uuid4()))
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-Id"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


def _order_to_response(order) -> OrderResponse:
    updated_at = order.updated_at or order.created_at
    return OrderResponse(
        id=order.id,
        customer_id=order.customer_id,
        status=order.status,
        created_at=order.created_at,
        updated_at=updated_at,
        items=[{"sku": item.sku, "qty": item.qty} for item in order.items],
    )


router = APIRouter(prefix="/v1")


@app.get("/health")
def health(_auth: dict = Depends(require_scopes("health:read"))) -> dict:
    # Simple health endpoint for smoke checks.
    return {"status": "ok", "service": settings.app_name, "version": settings.app_version}

@router.get("/health")
def health_v1(_auth: dict = Depends(require_scopes("health:read"))) -> dict:
    return {"status": "ok", "service": settings.app_name, "version": settings.app_version}


@router.post("/orders", response_model=OrderResponse, status_code=201)
async def create_order(
    order_in: OrderCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    _auth: dict = Depends(require_scopes("orders:write")),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> OrderResponse:
    # Create a service instance per request (simple for this demo).
    # Reuse the shared inventory client for connection pooling.
    service = OrderService(app.state.inventory_client)

    # Call the service to create the order and map errors to HTTP codes.
    try:
        order = await service.create_order(db, order_in, idempotency_key=idempotency_key)
    except InventoryOutOfStock as exc:
        # Inventory said "no stock".
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except InventoryUnavailable as exc:
        # Inventory is down or timed out.
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    # Background task writes audit record after response is sent.
    background_tasks.add_task(write_audit, order.id)
    background_tasks.add_task(
        publish_event,
        "order.created",
        {"order_id": order.id, "customer_id": order.customer_id},
    )

    # Build response payload (explicit fields for clarity).
    return _order_to_response(order)


@router.get("/orders/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    _auth: dict = Depends(require_scopes("orders:read")),
) -> OrderResponse:
    # Simple read: fetch by primary key.
    service = OrderService(app.state.inventory_client)
    order = service.get_order(db, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="order not found")
    return _order_to_response(order)


@router.get("/orders", response_model=OrderListResponse)
def list_orders(
    db: Session = Depends(get_db),
    _auth: dict = Depends(require_scopes("orders:read")),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    status: OrderStatus | None = None,
    customer_id: str | None = None,
) -> OrderListResponse:
    service = OrderService(app.state.inventory_client)
    orders, total = service.list_orders(
        db,
        limit=limit,
        offset=offset,
        status=status.value if status else None,
        customer_id=customer_id,
    )
    return OrderListResponse(
        items=[_order_to_response(order) for order in orders],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.patch("/orders/{order_id}", response_model=OrderResponse)
def update_order_status(
    order_id: int,
    payload: OrderUpdate,
    db: Session = Depends(get_db),
    _auth: dict = Depends(require_scopes("orders:write")),
) -> OrderResponse:
    service = OrderService(app.state.inventory_client)
    try:
        order = service.update_status(db, order_id, payload.status.value)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if not order:
        raise HTTPException(status_code=404, detail="order not found")
    return _order_to_response(order)


@router.put("/orders/{order_id}", response_model=OrderResponse)
async def replace_order(
    order_id: int,
    payload: OrderCreate,
    db: Session = Depends(get_db),
    _auth: dict = Depends(require_scopes("orders:write")),
) -> OrderResponse:
    service = OrderService(app.state.inventory_client)
    try:
        order = await service.replace_order(db, order_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if not order:
        raise HTTPException(status_code=404, detail="order not found")
    return _order_to_response(order)


@router.delete("/orders/{order_id}", response_model=OrderResponse)
def cancel_order(
    order_id: int,
    db: Session = Depends(get_db),
    _auth: dict = Depends(require_scopes("orders:write")),
) -> OrderResponse:
    service = OrderService(app.state.inventory_client)
    try:
        order = service.update_status(db, order_id, OrderStatus.cancelled.value)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if not order:
        raise HTTPException(status_code=404, detail="order not found")
    return _order_to_response(order)


app.include_router(router)
