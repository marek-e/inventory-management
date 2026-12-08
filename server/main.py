import hashlib
import hmac
import logging
import math
import os
import threading
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Annotated, List, Literal, Mapping, Optional

from fastapi import APIRouter, FastAPI, HTTPException, Query, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator
from starlette.responses import JSONResponse

from mock_data import inventory_items, orders, demand_forecasts, backlog_items, spending_summary, monthly_spending, category_spending, recent_transactions, purchase_orders, restock_orders, tasks

logger = logging.getLogger("uvicorn.error")

# ---------------------------------------------------------------------------
# Configuration (environment variables, see README.md)
# ---------------------------------------------------------------------------

DEFAULT_CORS_ORIGINS = ("http://localhost:3000", "http://127.0.0.1:3000")


@dataclass(frozen=True)
class Settings:
    app_env: str = "development"
    api_token: Optional[str] = None
    host: str = "127.0.0.1"
    port: int = 8001
    cors_origins: tuple = DEFAULT_CORS_ORIGINS

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


def load_settings(env: Optional[Mapping[str, str]] = None) -> Settings:
    """Read settings from the environment. Refuses an unsafe production configuration."""
    env = os.environ if env is None else env
    app_env = env.get("APP_ENV", "").strip().lower() or "development"
    api_token = env.get("API_TOKEN", "").strip() or None
    origins = tuple(o.strip() for o in env.get("CORS_ORIGINS", "").split(",") if o.strip())
    settings = Settings(
        app_env=app_env,
        api_token=api_token,
        host=env.get("HOST", "").strip() or "127.0.0.1",
        port=int(env.get("PORT", "").strip() or 8001),
        cors_origins=origins or DEFAULT_CORS_ORIGINS,
    )
    if settings.is_production:
        if not settings.api_token:
            raise RuntimeError("API_TOKEN must be set when APP_ENV=production")
        if "*" in settings.cors_origins:
            raise RuntimeError("CORS_ORIGINS must list explicit origins when APP_ENV=production")
    return settings


# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------

MUTATING_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
MAX_BODY_BYTES = 64 * 1024
DOCS_PATHS = frozenset({"/docs", "/docs/oauth2-redirect", "/redoc"})
API_CSP = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"


def _header(scope, name: bytes) -> Optional[str]:
    for key, value in scope.get("headers", []):
        if key.lower() == name:
            return value.decode("latin-1")
    return None


def _digest(value: str) -> bytes:
    # Hashing first makes the comparison constant-time regardless of token length
    return hashlib.sha256(value.encode("utf-8")).digest()


class ApiGuardMiddleware:
    """Bearer-token auth on mutating /api requests, then a request-body size cap.

    Pure ASGI so the body is checked before FastAPI parses it: Content-Length is
    rejected up front, and the streamed body is counted while it is buffered.
    """

    def __init__(self, app, api_token: Optional[str], max_body_bytes: int = MAX_BODY_BYTES):
        self.app = app
        self.token_digest = _digest(api_token) if api_token else None
        self.max_body_bytes = max_body_bytes

    def _authorized(self, scope) -> bool:
        scheme, _, token = (_header(scope, b"authorization") or "").partition(" ")
        if scheme.lower() != "bearer" or not token.strip():
            return False
        return hmac.compare_digest(_digest(token.strip()), self.token_digest)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        method = scope["method"]
        path = scope["path"]
        is_api = path == "/api" or path.startswith("/api/")
        if self.token_digest and is_api and method in MUTATING_METHODS and not self._authorized(scope):
            await JSONResponse(
                {"detail": "Missing or invalid API token"},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"},
            )(scope, receive, send)
            return

        content_length = _header(scope, b"content-length")
        if content_length is not None:
            try:
                declared = int(content_length)
            except ValueError:
                await JSONResponse({"detail": "Invalid Content-Length"}, status_code=400)(scope, receive, send)
                return
            if declared > self.max_body_bytes:
                await self._too_large(scope, receive, send)
                return

        if method not in MUTATING_METHODS:
            await self.app(scope, receive, send)
            return

        # Buffer the body (at most max_body_bytes) so a chunked upload can't bypass the cap
        chunks, size = [], 0
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            size += len(chunk)
            if size > self.max_body_bytes:
                await self._too_large(scope, receive, send)
                return
            chunks.append(chunk)
            if not message.get("more_body", False):
                break

        body = b"".join(chunks)
        replayed = False

        async def replay():
            nonlocal replayed
            if not replayed:
                replayed = True
                return {"type": "http.request", "body": body, "more_body": False}
            return await receive()

        await self.app(scope, replay, send)

    async def _too_large(self, scope, receive, send):
        await JSONResponse(
            {"detail": f"Request body exceeds {self.max_body_bytes} bytes"}, status_code=413
        )(scope, receive, send)


class SecurityHeadersMiddleware:
    """Adds defense-in-depth headers. The strict CSP is skipped on the Swagger/ReDoc pages,
    which load their UI from a CDN and inline scripts."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        extra = [
            (b"x-content-type-options", b"nosniff"),
            (b"referrer-policy", b"no-referrer"),
            (b"x-frame-options", b"DENY"),
        ]
        if scope["path"] not in DOCS_PATHS:
            extra.append((b"content-security-policy", API_CSP.encode()))

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                existing = {k.lower() for k, _ in message.get("headers", [])}
                message["headers"] = list(message.get("headers", [])) + [
                    (k, v) for k, v in extra if k not in existing
                ]
            await send(message)

        await self.app(scope, receive, send_with_headers)


# ---------------------------------------------------------------------------
# Filtering
# ---------------------------------------------------------------------------

# 'all', a month (2025-01) or a quarter (Q1-2025)
MONTH_PATTERN = r"^(all|\d{4}-(0[1-9]|1[0-2])|Q[1-4]-\d{4})$"

FilterParam = Annotated[Optional[str], Query(max_length=64)]
MonthParam = Annotated[Optional[str], Query(pattern=MONTH_PATTERN, max_length=7)]


def months_for(month: Optional[str]) -> Optional[set]:
    """The set of YYYY-MM keys a month/quarter filter selects, or None for no filter."""
    if not month or month == "all":
        return None
    if month.startswith("Q"):
        quarter, year = int(month[1]), month[3:]
        return {f"{year}-{m:02d}" for m in range(3 * quarter - 2, 3 * quarter + 1)}
    return {month}


def filter_by_month(items: list, month: Optional[str]) -> list:
    """Filter items by month/quarter, matching the YYYY-MM prefix of order_date exactly"""
    months = months_for(month)
    if months is None:
        return items
    return [item for item in items if (item.get("order_date") or "")[:7] in months]


def apply_filters(items: list, warehouse: Optional[str] = None, category: Optional[str] = None,
                  status: Optional[str] = None) -> list:
    """Apply common filters to a list of items"""
    filtered = items

    if warehouse and warehouse != 'all':
        filtered = [item for item in filtered if item.get('warehouse') == warehouse]

    if category and category != 'all':
        filtered = [item for item in filtered if item.get('category', '').lower() == category.lower()]

    if status and status != 'all':
        filtered = [item for item in filtered if item.get('status', '').lower() == status.lower()]

    return filtered


# Orders are static, so sort them once: oldest first, id as tiebreaker. Paging relies on a stable order.
ORDERS_BY_DATE = sorted(orders, key=lambda o: (o.get("order_date") or "", o.get("id") or ""))

def select_orders(warehouse=None, category=None, status=None, month=None) -> list:
    """Orders matching the standard filters, sorted by order_date ascending"""
    return filter_by_month(apply_filters(ORDERS_BY_DATE, warehouse, category, status), month)


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

def Text(max_length: int, min_length: int = 1):
    """A trimmed string with length bounds"""
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=min_length, max_length=max_length)]


def _validate_iso_date(value: str) -> str:
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise ValueError("must be a date in YYYY-MM-DD format")
    return value


IsoDate = Annotated[str, StringConstraints(max_length=10)]


class InventoryItem(BaseModel):
    id: str
    sku: str
    name: str
    category: str
    warehouse: str
    quantity_on_hand: int
    reorder_point: int
    unit_cost: float
    location: str
    last_updated: str

class Order(BaseModel):
    id: str
    order_number: str
    customer: str
    items: List[dict]
    status: str
    order_date: str
    expected_delivery: str
    total_value: float
    actual_delivery: Optional[str] = None
    warehouse: Optional[str] = None
    category: Optional[str] = None

class DemandForecast(BaseModel):
    id: str
    item_sku: str
    item_name: str
    current_demand: int
    forecasted_demand: int
    trend: str
    period: str
    unit_cost: float
    lead_time_days: int

class BacklogItem(BaseModel):
    id: str
    order_id: str
    item_sku: str
    item_name: str
    quantity_needed: int
    quantity_available: int
    days_delayed: int
    priority: str
    has_purchase_order: Optional[bool] = False
    purchase_order_id: Optional[str] = None

class PurchaseOrder(BaseModel):
    id: str
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    status: str
    created_date: str
    notes: Optional[str] = None

class CreatePurchaseOrderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    backlog_item_id: Text(64)
    supplier_name: Text(120)
    quantity: int = Field(ge=1, le=1_000_000)
    unit_cost: float = Field(gt=0, le=10_000_000, allow_inf_nan=False)
    expected_delivery_date: IsoDate
    notes: Optional[Text(1000, min_length=0)] = None

    _check_date = field_validator("expected_delivery_date")(_validate_iso_date)

TaskPriority = Literal["high", "medium", "low"]

class Task(BaseModel):
    id: str
    title: str
    priority: TaskPriority
    dueDate: str
    status: Literal["pending", "completed"]

class CreateTaskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Text(200)
    priority: TaskPriority = "medium"
    dueDate: IsoDate

    _check_date = field_validator("dueDate")(_validate_iso_date)

class RestockRecommendationItem(BaseModel):
    sku: str
    name: str
    trend: str
    current_demand: int
    forecasted_demand: int
    gap: int
    unit_cost: float
    lead_time_days: int
    recommended_quantity: int
    line_total: float
    fully_funded: bool

class RestockRecommendation(BaseModel):
    budget: float
    total_cost: float
    remaining_budget: float
    max_budget: float
    items: List[RestockRecommendationItem]

class RestockOrderItem(BaseModel):
    sku: str
    name: str
    quantity: int
    unit_cost: float
    line_total: float
    lead_time_days: int

class RestockOrder(BaseModel):
    id: str
    order_number: str
    items: List[RestockOrderItem]
    total_cost: float
    budget: float
    status: str
    submitted_date: str
    lead_time_days: int
    expected_delivery: str

class ProductOrderStats(BaseModel):
    sku: str
    name: str
    units_ordered: int
    revenue: float
    order_count: int
    first_order_date: str
    last_order_date: str

class OrderStats(BaseModel):
    status_counts: dict
    total_orders: int
    total_value: float
    avg_order_value: float
    on_time_rate: float
    avg_fulfillment_days: float
    monthly_order_counts: List[int]
    ordered_skus: List[str]
    products: List[ProductOrderStats]

# ---------------------------------------------------------------------------
# Restocking
# ---------------------------------------------------------------------------

# Restocking: increasing demand is most urgent, then stable, then decreasing
TREND_PRIORITY = {"increasing": 0, "stable": 1, "decreasing": 2}

def restock_candidates() -> list:
    """Forecasts whose demand is expected to grow, most urgent first.

    Items without a positive unit cost are skipped: they can't be priced against a budget.
    """
    candidates = [
        f for f in demand_forecasts
        if f["forecasted_demand"] > f["current_demand"] and f["unit_cost"] > 0
    ]
    return sorted(
        candidates,
        key=lambda f: (
            TREND_PRIORITY.get(f["trend"], len(TREND_PRIORITY)),
            -(f["forecasted_demand"] - f["current_demand"]),
        ),
    )

def funding_needed(candidates: list) -> float:
    """What it costs to fully fund every demand gap"""
    return sum((f["forecasted_demand"] - f["current_demand"]) * f["unit_cost"] for f in candidates)

def restock_budget_limit(max_budget: float) -> float:
    """The top of the Restocking slider: max_budget rounded up to a whole slider step.

    Mirrors `step`/`sliderMax` in client/src/views/Restocking.vue so every budget the
    UI can send is accepted, and nothing above it is.
    """
    raw = max_budget / 100
    if raw <= 1:
        step = 1
    else:
        magnitude = 10 ** math.floor(math.log10(raw))
        step = max(1, math.floor(raw / magnitude + 0.5) * magnitude)
    return math.ceil(max_budget / step) * step

# Server-side spending cap: requests can't raise the budget past what the forecast justifies.
# Forecasts are static, so this is fixed at startup.
MAX_RESTOCK_BUDGET = restock_budget_limit(funding_needed(restock_candidates()))

# Caps on the in-memory lists that clients can grow (409 when full)
MAX_TASKS = 500
MAX_RESTOCK_ORDERS = 1000
MAX_PURCHASE_ORDERS = 1000

def build_recommendations(budget: float) -> dict:
    """Greedily fund the demand gap of each candidate, in priority order, within budget."""
    candidates = restock_candidates()
    max_budget = funding_needed(candidates)
    remaining = budget
    items = []
    for f in candidates:
        gap = f["forecasted_demand"] - f["current_demand"]
        # Small epsilon guards against float error right at the budget boundary
        quantity = min(gap, math.floor(remaining / f["unit_cost"] + 1e-9))
        if quantity <= 0:
            continue
        line_total = round(quantity * f["unit_cost"], 2)
        remaining -= line_total
        items.append({
            "sku": f["item_sku"],
            "name": f["item_name"],
            "trend": f["trend"],
            "current_demand": f["current_demand"],
            "forecasted_demand": f["forecasted_demand"],
            "gap": gap,
            "unit_cost": f["unit_cost"],
            "lead_time_days": f["lead_time_days"],
            "recommended_quantity": quantity,
            "line_total": line_total,
            "fully_funded": quantity == gap,
        })
    total_cost = round(sum(i["line_total"] for i in items), 2)
    return {
        "budget": budget,
        "total_cost": total_cost,
        "remaining_budget": round(budget - total_cost, 2),
        "max_budget": round(max_budget, 2),
        "items": items,
    }

class RestockOrderLine(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku: Text(64)
    quantity: int = Field(ge=1, le=1_000_000)

class CreateRestockOrderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: List[RestockOrderLine] = Field(min_length=1, max_length=200)
    budget: float = Field(ge=0, le=MAX_RESTOCK_BUDGET, allow_inf_nan=False)

# ---------------------------------------------------------------------------
# Aggregates
# ---------------------------------------------------------------------------

ORDER_STATUSES = ("delivered", "shipped", "processing", "backordered")

def _parse_datetime(value) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None

def compute_order_stats(filtered_orders: list, inventory_skus: Optional[set] = None) -> dict:
    """Dashboard order aggregates, matching what Dashboard.vue used to compute client-side.

    inventory_skus: when the warehouse/category filters are active, products whose SKU is
    not in the filtered inventory are left out of `products` (ordered_skus keeps them).
    """
    status_counts = dict.fromkeys(ORDER_STATUSES, 0)
    monthly_order_counts = [0] * 12
    total_value = 0.0
    delivered = on_time = 0
    fulfillment_days_total = fulfillment_count = 0
    ordered_skus = {}
    products = {}

    for order in filtered_orders:
        status = (order.get("status") or "").lower()
        if status in status_counts:
            status_counts[status] += 1
        total_value += order.get("total_value") or 0

        order_date = order.get("order_date") or ""
        month = order_date[5:7]
        if month.isdigit() and 1 <= int(month) <= 12:
            monthly_order_counts[int(month) - 1] += 1

        if status == "delivered":
            delivered += 1
            placed = _parse_datetime(order_date)
            actual = _parse_datetime(order.get("actual_delivery"))
            expected = _parse_datetime(order.get("expected_delivery"))
            if actual and expected and actual <= expected:
                on_time += 1
            if placed and actual:
                days = (actual - placed).total_seconds() / 86400
                fulfillment_days_total += math.floor(days + 0.5)  # Math.round semantics
                fulfillment_count += 1

        for item in order.get("items") or []:
            sku = item.get("sku")
            ordered_skus[sku] = True
            if inventory_skus is not None and sku not in inventory_skus:
                continue
            product = products.get(sku)
            if product is None:
                product = products[sku] = {
                    "sku": sku,
                    "name": item.get("name", ""),
                    "units_ordered": 0,
                    "revenue": 0.0,
                    "order_count": 0,
                    "first_order_date": order_date,
                    "last_order_date": order_date,
                    "_last_order": None,
                }
            product["units_ordered"] += item.get("quantity", 0)
            product["revenue"] += item.get("quantity", 0) * item.get("unit_price", 0)
            if product["_last_order"] is not order:
                product["_last_order"] = order
                product["order_count"] += 1
            if order_date and order_date < product["first_order_date"]:
                product["first_order_date"] = order_date
            if order_date > product["last_order_date"]:
                product["last_order_date"] = order_date

    total_orders = len(filtered_orders)
    product_list = []
    for product in products.values():
        product.pop("_last_order")
        product["revenue"] = round(product["revenue"], 2)
        product_list.append(product)
    product_list.sort(key=lambda p: (-p["revenue"], p["sku"]))

    return {
        "status_counts": status_counts,
        "total_orders": total_orders,
        "total_value": round(total_value, 2),
        "avg_order_value": round(total_value / total_orders, 2) if total_orders else 0.0,
        "on_time_rate": on_time / delivered * 100 if delivered else 0.0,
        "avg_fulfillment_days": fulfillment_days_total / fulfillment_count if fulfillment_count else 0.0,
        "monthly_order_counts": monthly_order_counts,
        "ordered_skus": list(ordered_skus),
        "products": product_list,
    }

def _parse_order_month(order: dict):
    """Return (year, month) parsed from order_date, or None if missing/invalid."""
    try:
        dt = datetime.fromisoformat(str(order.get('order_date', '')))
    except ValueError:
        return None
    return dt.year, dt.month

def _is_delivered(order: dict) -> bool:
    return str(order.get('status', '')).lower() == 'delivered'

def _report_orders(warehouse, category, status, month) -> list:
    # Reads the module-level `orders` at call time (reports are cheap at this
    # data size, and tests substitute the dataset).
    return filter_by_month(apply_filters(orders, warehouse, category, status), month)

def compute_quarterly_reports(selected_orders: list) -> list:
    quarters = {}
    for order in selected_orders:
        parsed = _parse_order_month(order)
        if parsed is None:
            continue
        year, mon = parsed
        key = (year, (mon - 1) // 3 + 1)
        data = quarters.setdefault(key, {
            'quarter': f'Q{key[1]}-{year}',
            'total_orders': 0,
            'total_revenue': 0.0,
            'delivered_orders': 0,
            'avg_order_value': 0.0,
            'fulfillment_rate': 0.0,
        })
        data['total_orders'] += 1
        data['total_revenue'] += order.get('total_value', 0) or 0
        if _is_delivered(order):
            data['delivered_orders'] += 1

    result = []
    for key in sorted(quarters):  # chronological by (year, quarter)
        data = quarters[key]
        data['total_revenue'] = round(data['total_revenue'], 2)
        data['avg_order_value'] = round(data['total_revenue'] / data['total_orders'], 2)
        data['fulfillment_rate'] = round(data['delivered_orders'] / data['total_orders'] * 100, 1)
        result.append(data)
    return result

def compute_monthly_trends(selected_orders: list) -> list:
    months = {}
    for order in selected_orders:
        parsed = _parse_order_month(order)
        if parsed is None:
            continue
        data = months.setdefault(parsed, {
            'month': f'{parsed[0]:04d}-{parsed[1]:02d}',
            'order_count': 0,
            'revenue': 0.0,
            'delivered_count': 0,
        })
        data['order_count'] += 1
        data['revenue'] += order.get('total_value', 0) or 0
        if _is_delivered(order):
            data['delivered_count'] += 1

    if not months:
        return []

    # Fill every calendar month between first and last present with zero rows
    (y, m), (last_y, last_m) = min(months), max(months)
    result = []
    while (y, m) <= (last_y, last_m):
        row = months.get((y, m)) or {
            'month': f'{y:04d}-{m:02d}',
            'order_count': 0,
            'revenue': 0.0,
            'delivered_count': 0,
        }
        row['revenue'] = round(row['revenue'], 2)
        result.append(row)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return result


# ---------------------------------------------------------------------------
# API endpoints
# ---------------------------------------------------------------------------

# Guard ID generation and list mutation: sync endpoints run in a threadpool
restock_orders_lock = threading.Lock()
purchase_orders_lock = threading.Lock()
tasks_lock = threading.Lock()
# Task IDs are never reused, so deleting a task can't make a new one collide with it
_next_task_id = 1

router = APIRouter()

@router.get("/")
def root():
    return {"message": "Factory Inventory Management System API", "version": "1.0.0"}

@router.get("/api/inventory", response_model=List[InventoryItem])
def get_inventory(warehouse: FilterParam = None, category: FilterParam = None):
    """Get all inventory items with optional filtering"""
    return apply_filters(inventory_items, warehouse, category)

@router.get("/api/inventory/{item_id}", response_model=InventoryItem)
def get_inventory_item(item_id: str):
    """Get a specific inventory item"""
    item = next((item for item in inventory_items if item["id"] == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item

@router.get("/api/orders", response_model=List[Order])
def get_orders(
    response: Response,
    warehouse: FilterParam = None,
    category: FilterParam = None,
    status: FilterParam = None,
    month: MonthParam = None,
    limit: Optional[int] = Query(None, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    """Get orders sorted by order_date (then id), with optional filtering and paging.

    X-Total-Count is the number of matching orders before paging.
    """
    filtered_orders = select_orders(warehouse, category, status, month)
    response.headers["X-Total-Count"] = str(len(filtered_orders))
    if limit is None and offset == 0:
        return filtered_orders
    return filtered_orders[offset:offset + limit if limit is not None else None]

@router.get("/api/orders/{order_id}", response_model=Order)
def get_order(order_id: str):
    """Get a specific order"""
    order = next((order for order in orders if order["id"] == order_id), None)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

@router.get("/api/demand", response_model=List[DemandForecast])
def get_demand_forecasts():
    """Get demand forecasts"""
    return demand_forecasts

@router.get("/api/restocking/recommendations", response_model=RestockRecommendation)
def get_restock_recommendations(
    budget: float = Query(0, ge=0, le=MAX_RESTOCK_BUDGET, allow_inf_nan=False),
):
    """Recommend items from the demand forecast to restock within the given budget"""
    return build_recommendations(budget)

@router.get("/api/restock-orders", response_model=List[RestockOrder])
def get_restock_orders():
    """Get submitted restocking orders, newest first"""
    return list(reversed(restock_orders))

@router.post("/api/restock-orders", response_model=RestockOrder, status_code=201)
def create_restock_order(request: CreateRestockOrderRequest):
    """Submit a restocking order. Unit cost and lead time come from the demand forecast."""
    skus = [line.sku for line in request.items]
    if len(skus) != len(set(skus)):
        raise HTTPException(status_code=400, detail="Each SKU may appear only once per order")

    forecasts_by_sku = {f["item_sku"]: f for f in demand_forecasts}
    items = []
    for line in request.items:
        forecast = forecasts_by_sku.get(line.sku)
        if not forecast:
            raise HTTPException(status_code=400, detail=f"Unknown SKU {line.sku}")
        if forecast["unit_cost"] <= 0:
            raise HTTPException(status_code=400, detail=f"SKU {line.sku} has no unit cost")
        items.append({
            "sku": line.sku,
            "name": forecast["item_name"],
            "quantity": line.quantity,
            "unit_cost": forecast["unit_cost"],
            "line_total": round(line.quantity * forecast["unit_cost"], 2),
            "lead_time_days": forecast["lead_time_days"],
        })

    total_cost = round(sum(i["line_total"] for i in items), 2)
    # request.budget is itself capped at MAX_RESTOCK_BUDGET by the request model
    if total_cost > request.budget + 0.005:
        raise HTTPException(
            status_code=400,
            detail=f"Order total {total_cost:.2f} exceeds budget {request.budget:.2f}",
        )

    submitted = datetime.now().replace(microsecond=0)
    lead_time_days = max(i["lead_time_days"] for i in items)
    with restock_orders_lock:
        if len(restock_orders) >= MAX_RESTOCK_ORDERS:
            raise HTTPException(status_code=409, detail="Restock order limit reached")
        sequence = len(restock_orders) + 1
        order = {
            "id": f"restock-{sequence}",
            "order_number": f"RST-{sequence:04d}",
            "items": items,
            "total_cost": total_cost,
            "budget": request.budget,
            "status": "Submitted",
            "submitted_date": submitted.isoformat(),
            "lead_time_days": lead_time_days,
            "expected_delivery": (submitted + timedelta(days=lead_time_days)).isoformat(),
        }
        restock_orders.append(order)
    return order

def _purchase_orders_by_backlog_item() -> dict:
    return {po["backlog_item_id"]: po for po in purchase_orders}

@router.get("/api/backlog", response_model=List[BacklogItem])
def get_backlog():
    """Get backlog items with purchase order status"""
    po_by_item = _purchase_orders_by_backlog_item()
    result = []
    for item in backlog_items:
        po = po_by_item.get(item["id"])
        result.append({**item, "has_purchase_order": po is not None, "purchase_order_id": po["id"] if po else None})
    return result

@router.post("/api/purchase-orders", response_model=PurchaseOrder, status_code=201)
def create_purchase_order(request: CreatePurchaseOrderRequest):
    """Create a purchase order for a backlog item (one per item, in-memory only)"""
    if not any(b["id"] == request.backlog_item_id for b in backlog_items):
        raise HTTPException(status_code=404, detail="Backlog item not found")

    with purchase_orders_lock:
        if request.backlog_item_id in _purchase_orders_by_backlog_item():
            raise HTTPException(status_code=409, detail="Backlog item already has a purchase order")
        if len(purchase_orders) >= MAX_PURCHASE_ORDERS:
            raise HTTPException(status_code=409, detail="Purchase order limit reached")
        sequence = len(purchase_orders) + 1
        # Built field by field: request data can never override server-controlled fields
        po = {
            "id": f"PO-{sequence:04d}",
            "backlog_item_id": request.backlog_item_id,
            "supplier_name": request.supplier_name,
            "quantity": request.quantity,
            "unit_cost": request.unit_cost,
            "expected_delivery_date": request.expected_delivery_date,
            "notes": request.notes or None,
            "status": "pending",
            "created_date": datetime.now().date().isoformat(),
        }
        purchase_orders.append(po)
    return po

@router.get("/api/purchase-orders/{backlog_item_id}", response_model=PurchaseOrder)
def get_purchase_order_by_backlog_item(backlog_item_id: str):
    """Get the purchase order attached to a backlog item"""
    po = _purchase_orders_by_backlog_item().get(backlog_item_id)
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    return po

@router.get("/api/tasks", response_model=List[Task])
def get_tasks():
    """Get user-created tasks, newest first"""
    return list(reversed(tasks))

@router.post("/api/tasks", response_model=Task, status_code=201)
def create_task(request: CreateTaskRequest):
    """Create a task (in-memory only, reset on restart)"""
    global _next_task_id
    with tasks_lock:
        if len(tasks) >= MAX_TASKS:
            raise HTTPException(status_code=409, detail="Task limit reached")
        task = {
            "id": f"task-{_next_task_id}",
            "title": request.title,
            "priority": request.priority,
            "dueDate": request.dueDate,
            "status": "pending",
        }
        _next_task_id += 1
        tasks.append(task)
    return task

def _find_task(task_id: str) -> dict:
    task = next((t for t in tasks if t["id"] == task_id), None)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@router.patch("/api/tasks/{task_id}", response_model=Task)
def toggle_task(task_id: str):
    """Toggle a task between pending and completed"""
    with tasks_lock:
        task = _find_task(task_id)
        task["status"] = "completed" if task["status"] == "pending" else "pending"
    return task

@router.delete("/api/tasks/{task_id}", status_code=204)
def delete_task(task_id: str):
    """Delete a task"""
    with tasks_lock:
        tasks.remove(_find_task(task_id))

@router.get("/api/dashboard/summary")
def get_dashboard_summary(
    warehouse: FilterParam = None,
    category: FilterParam = None,
    status: FilterParam = None,
    month: MonthParam = None,
):
    """Get summary statistics for dashboard with optional filtering"""
    filtered_inventory = apply_filters(inventory_items, warehouse, category)
    filtered_orders = select_orders(warehouse, category, status, month)

    total_inventory_value = sum(item["quantity_on_hand"] * item["unit_cost"] for item in filtered_inventory)
    low_stock_items = len([item for item in filtered_inventory if item["quantity_on_hand"] <= item["reorder_point"]])
    pending_orders = len([order for order in filtered_orders if order["status"] in ["Processing", "Backordered"]])
    total_backlog_items = len(backlog_items)

    return {
        "total_inventory_value": round(total_inventory_value, 2),
        "low_stock_items": low_stock_items,
        "pending_orders": pending_orders,
        "total_backlog_items": total_backlog_items,
        "total_orders_value": sum(order["total_value"] for order in filtered_orders)
    }

@router.get("/api/dashboard/order-stats", response_model=OrderStats)
def get_dashboard_order_stats(
    warehouse: FilterParam = None,
    category: FilterParam = None,
    status: FilterParam = None,
    month: MonthParam = None,
):
    """Order aggregates for the dashboard, so it doesn't have to download every order"""
    filtered_orders = select_orders(warehouse, category, status, month)
    inventory_filtered = (warehouse and warehouse != 'all') or (category and category != 'all')
    inventory_skus = (
        {item["sku"] for item in apply_filters(inventory_items, warehouse, category)}
        if inventory_filtered else None
    )
    return compute_order_stats(filtered_orders, inventory_skus)

@router.get("/api/spending/summary")
def get_spending_summary():
    """Get spending summary statistics"""
    return spending_summary

@router.get("/api/spending/monthly")
def get_monthly_spending():
    """Get monthly spending breakdown"""
    return monthly_spending

@router.get("/api/spending/categories")
def get_category_spending():
    """Get spending by category"""
    return category_spending

@router.get("/api/spending/transactions")
def get_recent_transactions():
    """Get recent transactions"""
    return recent_transactions

@router.get("/api/reports/quarterly")
def get_quarterly_reports(
    warehouse: FilterParam = None,
    category: FilterParam = None,
    status: FilterParam = None,
    month: MonthParam = None,
):
    """Get quarterly performance reports (supports the global filters)"""
    return compute_quarterly_reports(_report_orders(warehouse, category, status, month))


@router.get("/api/reports/monthly-trends")
def get_monthly_trends(
    warehouse: FilterParam = None,
    category: FilterParam = None,
    status: FilterParam = None,
    month: MonthParam = None,
):
    """Get month-over-month trends (supports the global filters)"""
    return compute_monthly_trends(_report_orders(warehouse, category, status, month))

# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------

def _json_safe(value):
    """Replace non-finite floats, which JSON can't encode, with their string form"""
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if isinstance(value, dict):
        return {k: _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    return value

async def validation_error_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    # FastAPI's default handler echoes the rejected input; a NaN/Infinity input would
    # make that echo unserializable and turn the 422 into a 500.
    return JSONResponse(status_code=422, content={"detail": _json_safe(jsonable_encoder(exc.errors()))})

def create_app(settings: Settings) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_app):
        if not settings.api_token:
            logger.warning("API_TOKEN is not set: write endpoints accept unauthenticated requests. "
                           "Set API_TOKEN for anything but local development.")
        yield

    docs_enabled = not settings.is_production
    app = FastAPI(
        title="Factory Inventory Management System",
        docs_url="/docs" if docs_enabled else None,
        redoc_url="/redoc" if docs_enabled else None,
        openapi_url="/openapi.json" if docs_enabled else None,
        lifespan=lifespan,
    )
    app.include_router(router)
    app.add_exception_handler(RequestValidationError, validation_error_handler)

    # Added innermost first: SecurityHeaders -> CORS -> GZip -> ApiGuard -> routes.
    # CORS wraps the guard so 401/413 responses stay readable by the allowed frontend.
    app.add_middleware(ApiGuardMiddleware, api_token=settings.api_token)
    app.add_middleware(GZipMiddleware, minimum_size=1024)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
        expose_headers=["X-Total-Count"],
    )
    app.add_middleware(SecurityHeadersMiddleware)
    return app

settings = load_settings()
app = create_app(settings)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.host, port=settings.port)
