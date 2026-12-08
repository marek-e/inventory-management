"""
Tests for task and purchase order API endpoints.
"""
import pytest

import mock_data


@pytest.fixture(autouse=True)
def clear_in_memory_lists():
    """Tasks and purchase orders live in shared in-memory lists; reset them around each test."""
    mock_data.tasks.clear()
    mock_data.purchase_orders.clear()
    yield
    mock_data.tasks.clear()
    mock_data.purchase_orders.clear()


def make_po(backlog_item_id="1", **overrides):
    payload = {
        "backlog_item_id": backlog_item_id,
        "supplier_name": "Acme Supply",
        "quantity": 350,
        "unit_cost": 8.2,
        "expected_delivery_date": "2026-01-15",
        "notes": "Rush order",
    }
    payload.update(overrides)
    return payload


class TestTaskEndpoints:
    """Test suite for task endpoints."""

    def test_get_all_tasks_empty(self, client):
        """Test that the task list starts empty."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_task(self, client):
        """Test creating a task returns it as pending."""
        response = client.post("/api/tasks", json={"title": "  Count stock  ", "priority": "high", "dueDate": "2026-01-10"})
        assert response.status_code == 201

        task = response.json()
        assert task["title"] == "Count stock"
        assert task["priority"] == "high"
        assert task["dueDate"] == "2026-01-10"
        assert task["status"] == "pending"
        assert isinstance(task["id"], str)

    def test_get_tasks_newest_first(self, client):
        """Test that tasks are listed newest first."""
        first = client.post("/api/tasks", json={"title": "First", "dueDate": "2026-01-10"}).json()
        second = client.post("/api/tasks", json={"title": "Second", "dueDate": "2026-01-11"}).json()

        data = client.get("/api/tasks").json()
        assert [t["id"] for t in data] == [second["id"], first["id"]]

    def test_create_task_defaults_priority_to_medium(self, client):
        """Test that priority defaults to medium."""
        response = client.post("/api/tasks", json={"title": "Check", "dueDate": "2026-01-10"})
        assert response.status_code == 201
        assert response.json()["priority"] == "medium"

    @pytest.mark.parametrize("payload", [
        {"title": "", "dueDate": "2026-01-10"},
        {"title": "   ", "dueDate": "2026-01-10"},
        {"title": "Check", "dueDate": "next week"},
        {"title": "Check", "dueDate": "2026-01-10", "priority": "urgent"},
        {"title": "Check"},
    ])
    def test_create_task_invalid(self, client, payload):
        """Test that invalid task payloads are rejected."""
        response = client.post("/api/tasks", json=payload)
        assert response.status_code == 422

    def test_toggle_task(self, client):
        """Test toggling a task to completed and back."""
        task = client.post("/api/tasks", json={"title": "Check", "dueDate": "2026-01-10"}).json()

        response = client.patch(f"/api/tasks/{task['id']}")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"

        response = client.patch(f"/api/tasks/{task['id']}")
        assert response.json()["status"] == "pending"

    def test_delete_task(self, client):
        """Test deleting a task removes it from the list."""
        task = client.post("/api/tasks", json={"title": "Check", "dueDate": "2026-01-10"}).json()

        response = client.delete(f"/api/tasks/{task['id']}")
        assert response.status_code == 204
        assert client.get("/api/tasks").json() == []

    def test_task_ids_not_reused_after_delete(self, client):
        """Test that a new task never takes the ID of a deleted one."""
        first = client.post("/api/tasks", json={"title": "A", "dueDate": "2026-01-10"}).json()
        client.delete(f"/api/tasks/{first['id']}")
        second = client.post("/api/tasks", json={"title": "B", "dueDate": "2026-01-10"}).json()
        assert second["id"] != first["id"]

    @pytest.mark.parametrize("method", ["patch", "delete"])
    def test_nonexistent_task(self, client, method):
        """Test toggling or deleting a task that doesn't exist."""
        response = getattr(client, method)("/api/tasks/task-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()


class TestPurchaseOrderEndpoints:
    """Test suite for purchase order endpoints."""

    def test_create_purchase_order(self, client):
        """Test creating a purchase order for a backlog item."""
        response = client.post("/api/purchase-orders", json=make_po())
        assert response.status_code == 201

        po = response.json()
        for field in ["id", "backlog_item_id", "supplier_name", "quantity", "unit_cost",
                      "expected_delivery_date", "status", "created_date", "notes"]:
            assert field in po
        assert po["backlog_item_id"] == "1"
        assert po["quantity"] == 350
        assert po["status"] == "pending"

    def test_get_purchase_order_by_backlog_item(self, client):
        """Test fetching the purchase order attached to a backlog item."""
        created = client.post("/api/purchase-orders", json=make_po()).json()

        response = client.get("/api/purchase-orders/1")
        assert response.status_code == 200
        assert response.json() == created

    def test_get_nonexistent_purchase_order(self, client):
        """Test fetching a purchase order for an item that has none."""
        response = client.get("/api/purchase-orders/1")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_backlog_reflects_purchase_order(self, client):
        """Test that the backlog reports the purchase order ID once one exists."""
        before = {b["id"]: b for b in client.get("/api/backlog").json()}
        assert before["1"]["has_purchase_order"] is False
        assert before["1"]["purchase_order_id"] is None

        created = client.post("/api/purchase-orders", json=make_po()).json()

        after = {b["id"]: b for b in client.get("/api/backlog").json()}
        assert after["1"]["has_purchase_order"] is True
        assert after["1"]["purchase_order_id"] == created["id"]
        assert after["2"]["purchase_order_id"] is None

    def test_duplicate_purchase_order_rejected(self, client):
        """Test that a backlog item can only have one purchase order."""
        client.post("/api/purchase-orders", json=make_po())
        response = client.post("/api/purchase-orders", json=make_po())
        assert response.status_code == 409

    def test_purchase_order_unknown_backlog_item(self, client):
        """Test creating a purchase order for a backlog item that doesn't exist."""
        response = client.post("/api/purchase-orders", json=make_po(backlog_item_id="999"))
        assert response.status_code == 404

    @pytest.mark.parametrize("overrides", [
        {"quantity": 0},
        {"unit_cost": -1},
        {"supplier_name": ""},
        {"expected_delivery_date": "15/01/2026"},
    ])
    def test_create_purchase_order_invalid(self, client, overrides):
        """Test that invalid purchase order payloads are rejected."""
        response = client.post("/api/purchase-orders", json=make_po(**overrides))
        assert response.status_code == 422
