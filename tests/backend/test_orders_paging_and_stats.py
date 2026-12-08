"""
Tests for order paging, month validation, compression and the dashboard order-stats endpoint.
"""
from datetime import datetime

import pytest

import mock_data


ALL_ORDERS = mock_data.orders


class TestOrdersPaging:
    """Test suite for limit/offset paging on /api/orders."""

    def test_unpaged_sets_total(self, client):
        """Test that without paging params every order is returned and X-Total-Count is set."""
        response = client.get("/api/orders")
        assert response.status_code == 200
        assert len(response.json()) == len(ALL_ORDERS)
        assert response.headers["x-total-count"] == str(len(ALL_ORDERS))

    def test_page_matches_slice(self, client):
        """Test that limit/offset return the same rows as slicing the full list."""
        full = client.get("/api/orders").json()
        response = client.get("/api/orders?limit=10&offset=5")
        assert response.status_code == 200
        assert [o["id"] for o in response.json()] == [o["id"] for o in full[5:15]]
        assert response.headers["x-total-count"] == str(len(full))

    def test_sorted_by_order_date(self, client):
        """Test that orders come oldest first (id breaks ties), so pages are stable."""
        data = client.get("/api/orders").json()
        keys = [(o["order_date"], o["id"]) for o in data]
        assert keys == sorted(keys)

    def test_pages_cover_list_in_order(self, client):
        """Test that consecutive pages concatenate to the full sorted list without gaps or repeats."""
        full = [o["id"] for o in client.get("/api/orders?status=Shipped").json()]
        paged = []
        for offset in range(0, len(full), 7):
            paged += [o["id"] for o in client.get(f"/api/orders?status=Shipped&limit=7&offset={offset}").json()]
        assert paged == full

    def test_offset_only(self, client):
        """Test that an offset without a limit returns the rest of the list."""
        full = client.get("/api/orders").json()
        page = client.get(f"/api/orders?offset={len(full) - 3}").json()
        assert [o["id"] for o in page] == [o["id"] for o in full[-3:]]

    def test_offset_past_end(self, client):
        """Test that an offset past the end is an empty page with the real total."""
        response = client.get("/api/orders?limit=10&offset=100000")
        assert response.json() == []
        assert response.headers["x-total-count"] == str(len(ALL_ORDERS))

    def test_total_counts_filtered_orders(self, client):
        """Test that X-Total-Count is the filtered count before paging."""
        filtered = client.get("/api/orders?warehouse=Tokyo&status=Delivered").json()
        response = client.get("/api/orders?warehouse=Tokyo&status=Delivered&limit=2")
        assert len(response.json()) == min(2, len(filtered))
        assert response.headers["x-total-count"] == str(len(filtered))

    @pytest.mark.parametrize("query", ["limit=0", "limit=501", "offset=-1", "limit=abc"])
    def test_invalid_paging_rejected(self, client, query):
        """Test that out-of-range paging params are 422."""
        assert client.get(f"/api/orders?{query}").status_code == 422

    def test_max_limit_allowed(self, client):
        """Test that limit=500 is accepted."""
        assert client.get("/api/orders?limit=500").status_code == 200


class TestMonthFilter:
    """Test suite for month validation and exact matching."""

    @pytest.mark.parametrize("month", ["2025-1", "2025-13", "2025-00", "-", "2025", "Q5-2025", "2025-01-01", "jan"])
    @pytest.mark.parametrize("path", ["/api/orders", "/api/dashboard/summary", "/api/dashboard/order-stats"])
    def test_invalid_month_rejected(self, client, path, month):
        """Test that anything but YYYY-MM, a quarter or 'all' is 422."""
        assert client.get(f"{path}?month={month}").status_code == 422

    def test_month_matches_exactly(self, client):
        """Test that month=2025-01 matches only January (not 2025-10..12)."""
        data = client.get("/api/orders?month=2025-01").json()
        expected = [o for o in ALL_ORDERS if o["order_date"][:7] == "2025-01"]
        assert len(data) == len(expected) > 0
        assert all(o["order_date"].startswith("2025-01-") for o in data)

    def test_quarter_filter(self, client):
        """Test that a quarter selects its three months."""
        data = client.get("/api/orders?month=Q4-2025").json()
        expected = [o for o in ALL_ORDERS if o["order_date"][:7] in {"2025-10", "2025-11", "2025-12"}]
        assert len(data) == len(expected) > 0

    def test_all_months(self, client):
        """Test that month=all applies no filter."""
        assert len(client.get("/api/orders?month=all").json()) == len(ALL_ORDERS)


class TestCompression:
    """Test suite for GZip responses."""

    def test_large_response_gzipped(self, client):
        """Test that the orders list is gzip-encoded when the client accepts it."""
        response = client.get("/api/orders", headers={"Accept-Encoding": "gzip"})
        assert response.headers["content-encoding"] == "gzip"
        assert len(response.json()) == len(ALL_ORDERS)

    def test_small_response_not_gzipped(self, client):
        """Test that responses under 1 KB are sent uncompressed."""
        response = client.get("/", headers={"Accept-Encoding": "gzip"})
        assert "content-encoding" not in response.headers


def expected_order_stats(orders, inventory_skus=None):
    """Independent re-implementation of what Dashboard.vue computed from the order list."""
    counts = {"delivered": 0, "shipped": 0, "processing": 0, "backordered": 0}
    monthly = [0] * 12
    delivered = [o for o in orders if o["status"].lower() == "delivered"]
    on_time = sum(
        1 for o in delivered
        if o.get("actual_delivery") and datetime.fromisoformat(o["actual_delivery"]) <= datetime.fromisoformat(o["expected_delivery"])
    )
    days = [
        int((datetime.fromisoformat(o["actual_delivery"]) - datetime.fromisoformat(o["order_date"])).total_seconds() / 86400 + 0.5)
        for o in delivered if o.get("actual_delivery")
    ]
    products = {}
    for o in orders:
        if o["status"].lower() in counts:
            counts[o["status"].lower()] += 1
        monthly[int(o["order_date"][5:7]) - 1] += 1
        for item in o["items"]:
            if inventory_skus is not None and item["sku"] not in inventory_skus:
                continue
            p = products.setdefault(item["sku"], {"units": 0, "revenue": 0.0, "orders": set(), "dates": []})
            p["units"] += item["quantity"]
            p["revenue"] += item["quantity"] * item["unit_price"]
            p["orders"].add(o["id"])
            p["dates"].append(o["order_date"])
    total_value = sum(o["total_value"] for o in orders)
    return {
        "counts": counts,
        "monthly": monthly,
        "total_value": total_value,
        "avg_order_value": total_value / len(orders) if orders else 0,
        "on_time_rate": on_time / len(delivered) * 100 if delivered else 0,
        "avg_fulfillment_days": sum(days) / len(days) if days else 0,
        "skus": {item["sku"] for o in orders for item in o["items"]},
        "products": products,
    }


class TestDashboardOrderStats:
    """Test suite for /api/dashboard/order-stats."""

    @pytest.mark.parametrize("query", [
        "",
        "month=2025-03",
        "status=Delivered",
        "warehouse=London",
        "category=Sensors&month=Q2-2025",
        "warehouse=Tokyo&category=Circuit Boards&status=Shipped&month=2025-06",
    ])
    def test_matches_direct_computation(self, client, query):
        """Test that every aggregate matches a direct computation over /api/orders."""
        orders = client.get(f"/api/orders?{query}").json()
        stats = client.get(f"/api/dashboard/order-stats?{query}").json()

        params = dict(p.split("=") for p in query.split("&") if p)
        inventory_skus = None
        if "warehouse" in params or "category" in params:
            inv_query = "&".join(f"{k}={v}" for k, v in params.items() if k in ("warehouse", "category"))
            inventory_skus = {i["sku"] for i in client.get(f"/api/inventory?{inv_query}").json()}
        expected = expected_order_stats(orders, inventory_skus)

        assert stats["status_counts"] == expected["counts"]
        assert stats["total_orders"] == len(orders)
        assert stats["total_value"] == pytest.approx(expected["total_value"], abs=0.01)
        assert stats["avg_order_value"] == pytest.approx(expected["avg_order_value"], abs=0.01)
        assert stats["on_time_rate"] == pytest.approx(expected["on_time_rate"])
        assert stats["avg_fulfillment_days"] == pytest.approx(expected["avg_fulfillment_days"])
        assert stats["monthly_order_counts"] == expected["monthly"]
        assert set(stats["ordered_skus"]) == expected["skus"]
        assert len(stats["ordered_skus"]) == len(expected["skus"])

        assert {p["sku"] for p in stats["products"]} == set(expected["products"])
        for product in stats["products"]:
            exp = expected["products"][product["sku"]]
            assert product["units_ordered"] == exp["units"]
            assert product["revenue"] == pytest.approx(exp["revenue"], abs=0.01)
            assert product["order_count"] == len(exp["orders"])
            assert product["first_order_date"] == min(exp["dates"])
            assert product["last_order_date"] == max(exp["dates"])
            assert product["name"]

    def test_full_dataset_has_data(self, client):
        """Test the unfiltered response shape on real data."""
        stats = client.get("/api/dashboard/order-stats").json()
        assert stats["total_orders"] == len(ALL_ORDERS)
        assert len(stats["monthly_order_counts"]) == 12
        assert sum(stats["monthly_order_counts"]) == len(ALL_ORDERS)
        assert sum(stats["status_counts"].values()) == len(ALL_ORDERS)
        assert 0 < stats["on_time_rate"] <= 100
        assert stats["avg_fulfillment_days"] > 0
        assert len(stats["products"]) > 0

    def test_products_sorted_by_revenue(self, client):
        """Test that products come highest revenue first."""
        revenues = [p["revenue"] for p in client.get("/api/dashboard/order-stats").json()["products"]]
        assert revenues == sorted(revenues, reverse=True)

    def test_total_value_matches_summary(self, client):
        """Test that total_value agrees with the dashboard summary."""
        stats = client.get("/api/dashboard/order-stats?month=2025-05").json()
        summary = client.get("/api/dashboard/summary?month=2025-05").json()
        assert stats["total_value"] == pytest.approx(summary["total_orders_value"], abs=0.01)

    def test_empty_selection(self, client):
        """Test that a filter matching nothing returns zeros, not an error."""
        stats = client.get("/api/dashboard/order-stats?warehouse=Nowhere").json()
        assert stats["total_orders"] == 0
        assert stats["avg_order_value"] == 0
        assert stats["on_time_rate"] == 0
        assert stats["monthly_order_counts"] == [0] * 12
        assert stats["products"] == []


class TestStaticReports:
    """Test suite for the precomputed report aggregates."""

    def test_quarterly_totals_cover_all_orders(self, client):
        """Test that quarterly order counts and revenue add up to the full order list."""
        data = client.get("/api/reports/quarterly").json()
        assert [q["quarter"] for q in data] == ["Q1-2025", "Q2-2025", "Q3-2025", "Q4-2025"]
        assert sum(q["total_orders"] for q in data) == len(ALL_ORDERS)
        assert sum(q["total_revenue"] for q in data) == pytest.approx(sum(o["total_value"] for o in ALL_ORDERS))

    def test_monthly_trends_cover_all_orders(self, client):
        """Test that monthly trend counts add up to the full order list."""
        data = client.get("/api/reports/monthly-trends").json()
        assert [m["month"] for m in data] == sorted(m["month"] for m in data)
        assert sum(m["order_count"] for m in data) == len(ALL_ORDERS)


class TestBacklogPurchaseOrderIndex:
    """Test suite for backlog purchase-order flags."""

    @pytest.fixture(autouse=True)
    def clear_purchase_orders(self):
        mock_data.purchase_orders.clear()
        yield
        mock_data.purchase_orders.clear()

    def test_backlog_flags_follow_purchase_orders(self, client):
        """Test that only the backlog item with a PO is flagged, with its PO id."""
        po = client.post("/api/purchase-orders", json={
            "backlog_item_id": "2", "supplier_name": "Acme", "quantity": 5,
            "unit_cost": 1.5, "expected_delivery_date": "2026-03-01",
        }).json()
        backlog = {b["id"]: b for b in client.get("/api/backlog").json()}
        assert backlog["2"]["has_purchase_order"] is True
        assert backlog["2"]["purchase_order_id"] == po["id"]
        assert all(not b["has_purchase_order"] for k, b in backlog.items() if k != "2")
