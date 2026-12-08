import math
import threading
from datetime import datetime, timedelta
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Literal, Optional
from pydantic import BaseModel, Field
from mock_data import inventory_items, orders, demand_forecasts, backlog_items, spending_summary, monthly_spending, category_spending, recent_transactions, purchase_orders, restock_orders, tasks

app = FastAPI(title="Factory Inventory Management System")

# Quarter mapping for date filtering
QUARTER_MAP = {
    'Q1-2025': ['2025-01', '2025-02', '2025-03'],
    'Q2-2025': ['2025-04', '2025-05', '2025-06'],
    'Q3-2025': ['2025-07', '2025-08', '2025-09'],
    'Q4-2025': ['2025-10', '2025-11', '2025-12']
}

def filter_by_month(items: list, month: Optional[str]) -> list:
    """Filter items by month (YYYY-MM) or quarter (Qn-YYYY) based on order_date field"""
    if not month or month == 'all':
        return items

    if month.startswith('Q'):
        if month in QUARTER_MAP:
            months = tuple(QUARTER_MAP[month])
        else:
            try:
                q, year = month[1:].split('-')
                start = (int(q) - 1) * 3 + 1
                if not 1 <= int(q) <= 4:
                    return items
                months = tuple(f'{int(year):04d}-{m:02d}' for m in range(start, start + 3))
            except ValueError:
                return items
        return [item for item in items if str(item.get('order_date', '')).startswith(months)]

    # Direct month match (prefix, not substring)
    return [item for item in items if str(item.get('order_date', '')).startswith(month)]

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

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Data models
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
    backlog_item_id: str
    supplier_name: str = Field(min_length=1)
    quantity: int = Field(gt=0)
    unit_cost: float = Field(ge=0, allow_inf_nan=False)
    expected_delivery_date: str
    notes: Optional[str] = None

TaskPriority = Literal["high", "medium", "low"]

class Task(BaseModel):
    id: str
    title: str
    priority: TaskPriority
    dueDate: str
    status: Literal["pending", "completed"]

class CreateTaskRequest(BaseModel):
    title: str = Field(min_length=1)
    priority: TaskPriority = "medium"
    dueDate: str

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

class RestockOrderLine(BaseModel):
    sku: str
    quantity: int = Field(gt=0)

class CreateRestockOrderRequest(BaseModel):
    items: List[RestockOrderLine] = Field(min_length=1)
    budget: float = Field(ge=0, allow_inf_nan=False)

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

# Guard ID generation and list mutation: sync endpoints run in a threadpool
restock_orders_lock = threading.Lock()
purchase_orders_lock = threading.Lock()
tasks_lock = threading.Lock()
# Task IDs are never reused, so deleting a task can't make a new one collide with it
_next_task_id = 1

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

def build_recommendations(budget: float) -> dict:
    """Greedily fund the demand gap of each candidate, in priority order, within budget."""
    candidates = restock_candidates()
    max_budget = sum((f["forecasted_demand"] - f["current_demand"]) * f["unit_cost"] for f in candidates)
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

# API endpoints
@app.get("/")
def root():
    return {"message": "Factory Inventory Management System API", "version": "1.0.0"}

@app.get("/api/inventory", response_model=List[InventoryItem])
def get_inventory(
    warehouse: Optional[str] = None,
    category: Optional[str] = None
):
    """Get all inventory items with optional filtering"""
    return apply_filters(inventory_items, warehouse, category)

@app.get("/api/inventory/{item_id}", response_model=InventoryItem)
def get_inventory_item(item_id: str):
    """Get a specific inventory item"""
    item = next((item for item in inventory_items if item["id"] == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item

@app.get("/api/orders", response_model=List[Order])
def get_orders(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get all orders with optional filtering"""
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)
    return filtered_orders

@app.get("/api/orders/{order_id}", response_model=Order)
def get_order(order_id: str):
    """Get a specific order"""
    order = next((order for order in orders if order["id"] == order_id), None)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

@app.get("/api/demand", response_model=List[DemandForecast])
def get_demand_forecasts():
    """Get demand forecasts"""
    return demand_forecasts

@app.get("/api/restocking/recommendations", response_model=RestockRecommendation)
def get_restock_recommendations(budget: float = Query(0, ge=0, allow_inf_nan=False)):
    """Recommend items from the demand forecast to restock within the given budget"""
    return build_recommendations(budget)

@app.get("/api/restock-orders", response_model=List[RestockOrder])
def get_restock_orders():
    """Get submitted restocking orders, newest first"""
    return list(reversed(restock_orders))

@app.post("/api/restock-orders", response_model=RestockOrder, status_code=201)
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
    if total_cost > request.budget + 0.005:
        raise HTTPException(
            status_code=400,
            detail=f"Order total {total_cost:.2f} exceeds budget {request.budget:.2f}",
        )

    submitted = datetime.now().replace(microsecond=0)
    lead_time_days = max(i["lead_time_days"] for i in items)
    with restock_orders_lock:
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

@app.get("/api/backlog", response_model=List[BacklogItem])
def get_backlog():
    """Get backlog items with purchase order status"""
    # Add has_purchase_order flag to each backlog item
    result = []
    for item in backlog_items:
        item_dict = dict(item)
        # Check if this backlog item has a purchase order
        po = next((po for po in purchase_orders if po["backlog_item_id"] == item["id"]), None)
        item_dict["has_purchase_order"] = po is not None
        item_dict["purchase_order_id"] = po["id"] if po else None
        result.append(item_dict)
    return result

@app.post("/api/purchase-orders", response_model=PurchaseOrder, status_code=201)
def create_purchase_order(request: CreatePurchaseOrderRequest):
    """Create a purchase order for a backlog item (one per item, in-memory only)"""
    if not any(b["id"] == request.backlog_item_id for b in backlog_items):
        raise HTTPException(status_code=404, detail="Backlog item not found")
    try:
        datetime.strptime(request.expected_delivery_date, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(status_code=422, detail="expected_delivery_date must be YYYY-MM-DD")

    with purchase_orders_lock:
        if any(po["backlog_item_id"] == request.backlog_item_id for po in purchase_orders):
            raise HTTPException(status_code=409, detail="Backlog item already has a purchase order")
        sequence = len(purchase_orders) + 1
        po = {
            "id": f"PO-{sequence:04d}",
            "status": "pending",
            "created_date": datetime.now().date().isoformat(),
            **request.model_dump(),
        }
        purchase_orders.append(po)
    return po

@app.get("/api/purchase-orders/{backlog_item_id}", response_model=PurchaseOrder)
def get_purchase_order_by_backlog_item(backlog_item_id: str):
    """Get the purchase order attached to a backlog item"""
    po = next((po for po in purchase_orders if po["backlog_item_id"] == backlog_item_id), None)
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    return po

@app.get("/api/tasks", response_model=List[Task])
def get_tasks():
    """Get user-created tasks, newest first"""
    return list(reversed(tasks))

@app.post("/api/tasks", response_model=Task, status_code=201)
def create_task(request: CreateTaskRequest):
    """Create a task (in-memory only, reset on restart)"""
    title = request.title.strip()
    if not title:
        raise HTTPException(status_code=422, detail="Title must not be blank")
    try:
        datetime.strptime(request.dueDate, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(status_code=422, detail="dueDate must be YYYY-MM-DD")

    global _next_task_id
    with tasks_lock:
        task = {
            "id": f"task-{_next_task_id}",
            "title": title,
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

@app.patch("/api/tasks/{task_id}", response_model=Task)
def toggle_task(task_id: str):
    """Toggle a task between pending and completed"""
    with tasks_lock:
        task = _find_task(task_id)
        task["status"] = "completed" if task["status"] == "pending" else "pending"
    return task

@app.delete("/api/tasks/{task_id}", status_code=204)
def delete_task(task_id: str):
    """Delete a task"""
    with tasks_lock:
        tasks.remove(_find_task(task_id))

@app.get("/api/dashboard/summary")
def get_dashboard_summary(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get summary statistics for dashboard with optional filtering"""
    # Filter inventory
    filtered_inventory = apply_filters(inventory_items, warehouse, category)

    # Filter orders
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)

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

@app.get("/api/spending/summary")
def get_spending_summary():
    """Get spending summary statistics"""
    return spending_summary

@app.get("/api/spending/monthly")
def get_monthly_spending():
    """Get monthly spending breakdown"""
    return monthly_spending

@app.get("/api/spending/categories")
def get_category_spending():
    """Get spending by category"""
    return category_spending

@app.get("/api/spending/transactions")
def get_recent_transactions():
    """Get recent transactions"""
    return recent_transactions

def _parse_order_month(order: dict):
    """Return (year, month) parsed from order_date, or None if missing/invalid."""
    try:
        dt = datetime.fromisoformat(str(order.get('order_date', '')))
    except ValueError:
        return None
    return dt.year, dt.month

def _is_delivered(order: dict) -> bool:
    return str(order.get('status', '')).lower() == 'delivered'

def _filtered_orders(warehouse, category, status, month) -> list:
    filtered = apply_filters(orders, warehouse, category, status)
    return filter_by_month(filtered, month)

@app.get("/api/reports/quarterly")
def get_quarterly_reports(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get quarterly performance reports (supports the global filters)"""
    quarters = {}

    for order in _filtered_orders(warehouse, category, status, month):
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

@app.get("/api/reports/monthly-trends")
def get_monthly_trends(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get month-over-month trends (supports the global filters)"""
    months = {}

    for order in _filtered_orders(warehouse, category, status, month):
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

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
