"""
Tests for request limits: body size (413), field bounds (422) and list caps (409).
"""
import json

import pytest

import main
import mock_data
from main import MAX_BODY_BYTES, MAX_RESTOCK_BUDGET


@pytest.fixture(autouse=True)
def clear_in_memory_lists():
    """Tasks, purchase orders and restock orders are shared in-memory lists; reset them around each test."""
    for items in (mock_data.tasks, mock_data.purchase_orders, mock_data.restock_orders):
        items.clear()
    yield
    for items in (mock_data.tasks, mock_data.purchase_orders, mock_data.restock_orders):
        items.clear()


def make_task(**overrides):
    return {"title": "Check", "dueDate": "2026-01-10", **overrides}


def make_po(backlog_item_id="1", **overrides):
    return {
        "backlog_item_id": backlog_item_id,
        "supplier_name": "Acme Supply",
        "quantity": 350,
        "unit_cost": 8.2,
        "expected_delivery_date": "2026-01-15",
        **overrides,
    }


def make_restock(quantity=1, budget=100, **overrides):
    return {"items": [{"sku": "GSK-203", "quantity": quantity}], "budget": budget, **overrides}


def post_raw(client, path, raw_json: str):
    return client.post(path, content=raw_json.encode(), headers={"Content-Type": "application/json"})


class TestBodySizeLimit:
    """Test suite for the 64 KB request-body cap."""

    def test_oversized_body_rejected(self, client):
        """Test that a body over the limit (declared Content-Length) is 413 and stores nothing."""
        response = client.post("/api/tasks", json=make_task(title="A" * (MAX_BODY_BYTES + 1)))
        assert response.status_code == 413
        assert mock_data.tasks == []

    def test_oversized_streamed_body_rejected(self, client):
        """Test that a chunked body without Content-Length is counted and rejected too."""
        def chunks():
            yield b'{"title": "'
            for _ in range(80):
                yield b"A" * 1024
            yield b'", "dueDate": "2026-01-10"}'

        response = client.post("/api/tasks", content=chunks(), headers={"Content-Type": "application/json"})
        assert response.status_code == 413
        assert mock_data.tasks == []

    def test_body_under_limit_reaches_validation(self, client):
        """Test that a body under the limit is parsed normally (a long title is then a 422)."""
        response = client.post("/api/tasks", json=make_task(title="A" * 10_000))
        assert response.status_code == 422


class TestTaskValidation:
    """Test suite for task field bounds."""

    def test_title_max_length(self, client):
        """Test that a 200-character title is accepted and 201 is not."""
        assert client.post("/api/tasks", json=make_task(title="A" * 200)).status_code == 201
        assert client.post("/api/tasks", json=make_task(title="A" * 201)).status_code == 422

    def test_title_trimmed_before_length_check(self, client):
        """Test that surrounding whitespace doesn't count toward the limit."""
        response = client.post("/api/tasks", json=make_task(title="  " + "A" * 200 + "  "))
        assert response.status_code == 201
        assert response.json()["title"] == "A" * 200

    @pytest.mark.parametrize("overrides", [
        {"status": "completed"},
        {"id": "task-999"},
        {"dueDate": "2026-02-30"},
        {"dueDate": "2026-01-10" + "x" * 50},
    ])
    def test_invalid_task_rejected(self, client, overrides):
        """Test that unknown fields and impossible dates are 422."""
        assert client.post("/api/tasks", json=make_task(**overrides)).status_code == 422
        assert mock_data.tasks == []


class TestPurchaseOrderValidation:
    """Test suite for purchase order field bounds."""

    @pytest.mark.parametrize("overrides", [
        {"quantity": 1_000_001},
        {"quantity": 10 ** 400},
        {"quantity": 1.5},
        {"unit_cost": 0},
        {"unit_cost": 10_000_000.01},
        {"supplier_name": "S" * 121},
        {"supplier_name": "   "},
        {"notes": "N" * 1001},
        {"backlog_item_id": "1" * 65},
        {"status": "approved"},
        {"id": "PO-HACK"},
    ])
    def test_out_of_range_rejected(self, client, overrides):
        """Test that out-of-range values and server-controlled fields are 422."""
        response = client.post("/api/purchase-orders", json=make_po(**overrides))
        assert response.status_code == 422
        assert mock_data.purchase_orders == []

    @pytest.mark.parametrize("raw_value", ["1e400", "NaN", "Infinity"])
    def test_non_finite_unit_cost_rejected(self, client, raw_value):
        """Test that a non-finite unit_cost is never stored."""
        payload = json.dumps(make_po()).replace('"unit_cost": 8.2', f'"unit_cost": {raw_value}')
        assert post_raw(client, "/api/purchase-orders", payload).status_code == 422
        assert mock_data.purchase_orders == []

    def test_bounds_inclusive(self, client):
        """Test that the maximum quantity, unit cost and text lengths are accepted."""
        response = client.post("/api/purchase-orders", json=make_po(
            quantity=1_000_000, unit_cost=10_000_000, supplier_name="S" * 120, notes="N" * 1000,
        ))
        assert response.status_code == 201

    def test_server_fields_not_overridable(self, client):
        """Test that the PO id, status and created date always come from the server."""
        po = client.post("/api/purchase-orders", json=make_po()).json()
        assert po["id"] == "PO-0001"
        assert po["status"] == "pending"


class TestRestockValidation:
    """Test suite for restock order bounds and the server-side budget cap."""

    def test_budget_cap_matches_slider_max(self, client):
        """Test that the cap is max_budget rounded up to the Restocking slider step."""
        max_budget = client.get("/api/restocking/recommendations").json()["max_budget"]
        assert max_budget <= MAX_RESTOCK_BUDGET < max_budget * 1.02

    def test_budget_over_cap_rejected(self, client):
        """Test that a caller can't raise the budget past the server cap."""
        assert client.post("/api/restock-orders", json=make_restock(budget=MAX_RESTOCK_BUDGET)).status_code == 201
        assert client.post("/api/restock-orders", json=make_restock(budget=MAX_RESTOCK_BUDGET + 1)).status_code == 422
        assert client.post("/api/restock-orders", json=make_restock(budget=1e308)).status_code == 422

    def test_recommendation_budget_over_cap_rejected(self, client):
        """Test that the recommendations endpoint applies the same cap."""
        assert client.get(f"/api/restocking/recommendations?budget={MAX_RESTOCK_BUDGET}").status_code == 200
        assert client.get(f"/api/restocking/recommendations?budget={MAX_RESTOCK_BUDGET + 1}").status_code == 422

    def test_order_total_cannot_exceed_cap(self, client):
        """Test that a large quantity within the per-line bound is rejected against the capped budget."""
        response = client.post("/api/restock-orders", json=make_restock(quantity=1_000_000, budget=MAX_RESTOCK_BUDGET))
        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()

    @pytest.mark.parametrize("quantity", [1_000_001, 10 ** 400])
    def test_huge_quantity_is_422_not_500(self, client, quantity):
        """Test that an overflowing quantity is a validation error, not a server error."""
        assert client.post("/api/restock-orders", json=make_restock(quantity=quantity)).status_code == 422

    def test_too_many_lines_rejected(self, client):
        """Test that more than 200 lines is 422."""
        payload = {"items": [{"sku": f"SKU-{i}", "quantity": 1} for i in range(201)], "budget": 100}
        assert client.post("/api/restock-orders", json=payload).status_code == 422

    def test_unknown_field_rejected(self, client):
        """Test that extra fields are 422."""
        assert client.post("/api/restock-orders", json=make_restock(status="Approved")).status_code == 422


class TestListCaps:
    """Test suite for the caps on client-growable lists (409 when full)."""

    def test_task_cap(self, client, monkeypatch):
        """Test that creating a task when the list is full is 409, and deleting frees a slot."""
        monkeypatch.setattr(main, "MAX_TASKS", 2)
        first = client.post("/api/tasks", json=make_task()).json()
        client.post("/api/tasks", json=make_task())

        response = client.post("/api/tasks", json=make_task())
        assert response.status_code == 409
        assert len(mock_data.tasks) == 2

        client.delete(f"/api/tasks/{first['id']}")
        assert client.post("/api/tasks", json=make_task()).status_code == 201

    def test_restock_order_cap(self, client, monkeypatch):
        """Test that the restock order list is capped."""
        monkeypatch.setattr(main, "MAX_RESTOCK_ORDERS", 1)
        assert client.post("/api/restock-orders", json=make_restock()).status_code == 201
        assert client.post("/api/restock-orders", json=make_restock()).status_code == 409
        assert len(mock_data.restock_orders) == 1

    def test_purchase_order_cap(self, client, monkeypatch):
        """Test that the purchase order list is capped."""
        monkeypatch.setattr(main, "MAX_PURCHASE_ORDERS", 1)
        assert client.post("/api/purchase-orders", json=make_po("1")).status_code == 201
        assert client.post("/api/purchase-orders", json=make_po("2")).status_code == 409
        assert len(mock_data.purchase_orders) == 1
