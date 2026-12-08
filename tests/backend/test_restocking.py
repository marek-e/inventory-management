"""
Tests for restocking API endpoints.
"""
from datetime import datetime, timedelta

import pytest

import mock_data
from main import MAX_RESTOCK_BUDGET


@pytest.fixture(autouse=True)
def clear_restock_orders():
    """Restock orders live in a shared in-memory list; reset it around each test."""
    mock_data.restock_orders.clear()
    yield
    mock_data.restock_orders.clear()


class TestRestockRecommendations:
    """Test suite for the restocking recommendations endpoint."""

    def test_recommendations_structure(self, client):
        """Test the response shape of recommendations."""
        response = client.get("/api/restocking/recommendations?budget=1000")
        assert response.status_code == 200

        data = response.json()
        for field in ["budget", "total_cost", "remaining_budget", "max_budget", "items"]:
            assert field in data
        assert len(data["items"]) > 0

        for item in data["items"]:
            for field in ["sku", "name", "trend", "gap", "unit_cost", "lead_time_days",
                          "recommended_quantity", "line_total", "fully_funded"]:
                assert field in item
            assert isinstance(item["recommended_quantity"], int)
            assert 0 < item["recommended_quantity"] <= item["gap"]
            assert abs(item["line_total"] - item["recommended_quantity"] * item["unit_cost"]) < 0.01

    def test_zero_budget_recommends_nothing(self, client):
        """Test that a zero budget yields no recommendations but still reports max_budget."""
        response = client.get("/api/restocking/recommendations?budget=0")
        assert response.status_code == 200

        data = response.json()
        assert data["items"] == []
        assert data["total_cost"] == 0
        assert data["max_budget"] > 0

    def test_full_budget_funds_every_gap(self, client):
        """Test that a budget of max_budget fully funds every item with a positive gap."""
        max_budget = client.get("/api/restocking/recommendations").json()["max_budget"]
        data = client.get(f"/api/restocking/recommendations?budget={max_budget}").json()

        demand = client.get("/api/demand").json()
        growing = {d["item_sku"] for d in demand if d["forecasted_demand"] > d["current_demand"]}

        assert {i["sku"] for i in data["items"]} == growing
        assert all(i["fully_funded"] for i in data["items"])
        assert abs(data["total_cost"] - max_budget) < 0.01
        assert abs(data["remaining_budget"]) < 0.01

    def test_items_never_include_shrinking_demand(self, client):
        """Test that items whose demand is not growing are never recommended."""
        data = client.get(f"/api/restocking/recommendations?budget={MAX_RESTOCK_BUDGET}").json()
        for item in data["items"]:
            assert item["forecasted_demand"] > item["current_demand"]

    def test_partial_budget_stays_within_budget(self, client):
        """Test that the recommended total never exceeds the budget."""
        for budget in [50, 500, 1234.56, 3000]:
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            assert data["total_cost"] <= budget + 0.005
            assert abs(data["remaining_budget"] - (budget - data["total_cost"])) < 0.01

    def test_increasing_trend_prioritised(self, client):
        """Test that increasing-trend items come before stable ones."""
        data = client.get(f"/api/restocking/recommendations?budget={MAX_RESTOCK_BUDGET}").json()
        trends = [i["trend"] for i in data["items"]]
        assert trends == sorted(trends, key=lambda t: {"increasing": 0, "stable": 1}.get(t, 2))

        # A small budget is spent on the most urgent item first
        small = client.get("/api/restocking/recommendations?budget=100").json()
        assert small["items"][0]["trend"] == "increasing"

    def test_greedy_partially_funds_next_item(self, client):
        """Test that the budget fully funds the top item, then partially funds the next one."""
        data = client.get("/api/restocking/recommendations?budget=2000").json()
        # WDG-001: 150 x 12.50 = 1875 (full); FLT-405: floor(125 / 8.20) = 15 (partial)
        assert [(i["sku"], i["recommended_quantity"], i["fully_funded"]) for i in data["items"]] == [
            ("WDG-001", 150, True),
            ("FLT-405", 15, False),
        ]

    def test_greedy_skips_unaffordable_item(self, client):
        """Test that an item the remainder cannot afford is skipped while a cheaper one is funded."""
        data = client.get("/api/restocking/recommendations?budget=3520").json()
        # After the increasing items (3480), 40 remains: BRG-102 (45.00) is skipped, PSU-501 gets 2 x 18.99
        assert [(i["sku"], i["recommended_quantity"]) for i in data["items"]] == [
            ("WDG-001", 150),
            ("FLT-405", 150),
            ("GSK-203", 100),
            ("PSU-501", 2),
        ]

    def test_zero_cost_item_skipped(self, client, monkeypatch):
        """Test that a growing item with no unit cost is skipped instead of crashing."""
        widget = next(f for f in mock_data.demand_forecasts if f["item_sku"] == "WDG-001")
        monkeypatch.setitem(widget, "unit_cost", 0)

        response = client.get(f"/api/restocking/recommendations?budget={MAX_RESTOCK_BUDGET}")
        assert response.status_code == 200
        assert "WDG-001" not in [i["sku"] for i in response.json()["items"]]

    def test_infinite_budget_rejected(self, client):
        """Test that a non-finite budget is a validation error, not a server error."""
        response = client.get("/api/restocking/recommendations?budget=inf")
        assert response.status_code == 422

    def test_negative_budget_rejected(self, client):
        """Test that a negative budget is a validation error."""
        response = client.get("/api/restocking/recommendations?budget=-5")
        assert response.status_code == 422


class TestRestockOrders:
    """Test suite for submitting and listing restock orders."""

    def test_list_empty_initially(self, client):
        """Test that no restock orders exist before any are submitted."""
        response = client.get("/api/restock-orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_restock_order(self, client):
        """Test submitting a restock order computes totals and lead time from the forecast."""
        demand = {d["item_sku"]: d for d in client.get("/api/demand").json()}
        payload = {
            "items": [{"sku": "WDG-001", "quantity": 10}, {"sku": "CTL-330", "quantity": 1}],
            "budget": MAX_RESTOCK_BUDGET,
        }
        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["status"] == "Submitted"
        assert order["order_number"].startswith("RST-")
        expected_total = 10 * demand["WDG-001"]["unit_cost"] + 1 * demand["CTL-330"]["unit_cost"]
        assert abs(order["total_cost"] - expected_total) < 0.01

        expected_lead = max(demand["WDG-001"]["lead_time_days"], demand["CTL-330"]["lead_time_days"])
        assert order["lead_time_days"] == expected_lead

        submitted = datetime.fromisoformat(order["submitted_date"])
        delivery = datetime.fromisoformat(order["expected_delivery"])
        assert delivery - submitted == timedelta(days=expected_lead)

    def test_recommendation_can_be_ordered(self, client):
        """Test that a recommendation submitted as-is is accepted and listed."""
        rec = client.get("/api/restocking/recommendations?budget=1500").json()
        payload = {
            "items": [{"sku": i["sku"], "quantity": i["recommended_quantity"]} for i in rec["items"]],
            "budget": rec["budget"],
        }
        created = client.post("/api/restock-orders", json=payload)
        assert created.status_code == 201
        assert abs(created.json()["total_cost"] - rec["total_cost"]) < 0.01

        listed = client.get("/api/restock-orders").json()
        assert [o["id"] for o in listed] == [created.json()["id"]]

    def test_orders_listed_newest_first(self, client):
        """Test that the most recently submitted order is listed first."""
        first = client.post("/api/restock-orders", json={"items": [{"sku": "GSK-203", "quantity": 1}], "budget": 100}).json()
        second = client.post("/api/restock-orders", json={"items": [{"sku": "FLT-405", "quantity": 1}], "budget": 100}).json()

        listed = client.get("/api/restock-orders").json()
        assert [o["id"] for o in listed] == [second["id"], first["id"]]

    def test_unknown_sku_rejected(self, client):
        """Test that ordering an SKU not in the forecast fails."""
        response = client.post("/api/restock-orders", json={"items": [{"sku": "NOPE-000", "quantity": 1}], "budget": 100})
        assert response.status_code == 400
        assert "NOPE-000" in response.json()["detail"]

    def test_over_budget_rejected(self, client):
        """Test that an order costing more than the budget fails and is not stored."""
        response = client.post("/api/restock-orders", json={"items": [{"sku": "MTR-304", "quantity": 1}], "budget": 10})
        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()
        assert client.get("/api/restock-orders").json() == []

    def test_duplicate_sku_rejected(self, client):
        """Test that an order listing the same SKU twice fails."""
        payload = {"items": [{"sku": "GSK-203", "quantity": 1}, {"sku": "GSK-203", "quantity": 2}], "budget": 100}
        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 400
        assert client.get("/api/restock-orders").json() == []

    @pytest.mark.parametrize("payload", [
        {"items": [], "budget": 100},
        {"items": [{"sku": "WDG-001", "quantity": 0}], "budget": 100},
        {"items": [{"sku": "WDG-001", "quantity": 1}], "budget": -1},
        {"items": [{"sku": "WDG-001", "quantity": 1}], "budget": "Infinity"},
    ])
    def test_invalid_payload_rejected(self, client, payload):
        """Test that empty, zero-quantity and negative-budget orders are validation errors."""
        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 422
