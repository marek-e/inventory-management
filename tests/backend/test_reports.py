"""
Tests for reports API endpoints.
"""
import pytest

PATHS = ["/api/reports/quarterly", "/api/reports/monthly-trends"]


class TestQuarterlyReports:
    def test_structure_and_order(self, client):
        data = client.get("/api/reports/quarterly").json()
        assert len(data) > 0
        keys = {"quarter", "total_orders", "total_revenue", "delivered_orders",
                "avg_order_value", "fulfillment_rate"}
        for q in data:
            assert keys <= set(q)
        keyfn = lambda q: (int(q["quarter"].split("-")[1]), int(q["quarter"][1]))
        assert [keyfn(q) for q in data] == sorted(keyfn(q) for q in data)

    def test_totals_match_orders(self, client):
        orders = client.get("/api/orders").json()
        data = client.get("/api/reports/quarterly").json()
        assert sum(q["total_orders"] for q in data) == len(orders)
        assert abs(sum(q["total_revenue"] for q in data) - sum(o["total_value"] for o in orders)) < 0.1
        for q in data:
            assert q["fulfillment_rate"] == round(q["delivered_orders"] / q["total_orders"] * 100, 1)

    def test_by_warehouse(self, client):
        orders = client.get("/api/orders?warehouse=Tokyo").json()
        data = client.get("/api/reports/quarterly?warehouse=Tokyo").json()
        assert sum(q["total_orders"] for q in data) == len(orders)

    def test_by_category(self, client):
        orders = client.get("/api/orders?category=Sensors").json()
        data = client.get("/api/reports/quarterly?category=Sensors").json()
        assert sum(q["total_orders"] for q in data) == len(orders)

    def test_by_status(self, client):
        orders = client.get("/api/orders?status=Delivered").json()
        data = client.get("/api/reports/quarterly?status=Delivered").json()
        assert sum(q["total_orders"] for q in data) == len(orders)
        assert all(q["fulfillment_rate"] == 100.0 for q in data)

    def test_by_quarter(self, client):
        data = client.get("/api/reports/quarterly?month=Q2-2025").json()
        assert [q["quarter"] for q in data] == ["Q2-2025"]

    def test_by_month(self, client):
        orders = client.get("/api/orders?month=2025-03").json()
        data = client.get("/api/reports/quarterly?month=2025-03").json()
        assert [q["quarter"] for q in data] == ["Q1-2025"]
        assert data[0]["total_orders"] == len(orders)

    def test_all_values_equal_no_filter(self, client):
        base = client.get("/api/reports/quarterly").json()
        assert client.get("/api/reports/quarterly?warehouse=all&category=all&status=all&month=all").json() == base

    def test_multiple_filters(self, client):
        orders = client.get("/api/orders?warehouse=Tokyo&category=Sensors&month=Q1-2025").json()
        data = client.get("/api/reports/quarterly?warehouse=Tokyo&category=Sensors&month=Q1-2025").json()
        assert sum(q["total_orders"] for q in data) == len(orders)

    def test_no_matches_returns_empty_list(self, client):
        assert client.get("/api/reports/quarterly?warehouse=Nowhere").json() == []

    def test_other_year_not_dropped(self, client, monkeypatch):
        import main
        monkeypatch.setattr(main, "orders", [
            {"order_date": "2026-05-02T10:00:00", "status": "Delivered", "total_value": 100.0},
            {"order_date": "2025-11-02T10:00:00", "status": "Shipped", "total_value": 50.0},
        ])
        data = client.get("/api/reports/quarterly").json()
        assert [q["quarter"] for q in data] == ["Q4-2025", "Q2-2026"]
        assert data[1]["fulfillment_rate"] == 100.0
        data = client.get("/api/reports/quarterly?month=Q2-2026").json()
        assert [q["quarter"] for q in data] == ["Q2-2026"]


class TestMonthlyTrends:
    def test_structure_and_order(self, client):
        data = client.get("/api/reports/monthly-trends").json()
        assert len(data) > 0
        for m in data:
            assert {"month", "order_count", "revenue", "delivered_count"} <= set(m)
        months = [m["month"] for m in data]
        assert months == sorted(months)

    def test_totals_match_orders(self, client):
        orders = client.get("/api/orders").json()
        data = client.get("/api/reports/monthly-trends").json()
        assert sum(m["order_count"] for m in data) == len(orders)

    @pytest.mark.parametrize("qs,url", [
        ("warehouse=London", "/api/orders?warehouse=London"),
        ("category=Connectors", "/api/orders?category=Connectors"),
        ("status=Shipped", "/api/orders?status=Shipped"),
        ("month=2025-02", "/api/orders?month=2025-02"),
        ("month=Q3-2025", "/api/orders?month=Q3-2025"),
        ("warehouse=Tokyo&status=Delivered&month=Q1-2025",
         "/api/orders?warehouse=Tokyo&status=Delivered&month=Q1-2025"),
    ])
    def test_filters_match_orders(self, client, qs, url):
        orders = client.get(url).json()
        data = client.get(f"/api/reports/monthly-trends?{qs}").json()
        assert sum(m["order_count"] for m in data) == len(orders)
        assert sum(m["delivered_count"] for m in data) == sum(
            1 for o in orders if o["status"].lower() == "delivered")

    def test_single_month(self, client):
        data = client.get("/api/reports/monthly-trends?month=2025-02").json()
        assert [m["month"] for m in data] == ["2025-02"]

    def test_no_matches_returns_empty_list(self, client):
        assert client.get("/api/reports/monthly-trends?category=Nope").json() == []

    def test_gaps_filled_with_zero_months(self, client, monkeypatch):
        import main
        monkeypatch.setattr(main, "orders", [
            {"order_date": "2025-11-02T10:00:00", "status": "Delivered", "total_value": 50.0},
            {"order_date": "2026-02-10T10:00:00", "status": "Shipped", "total_value": 100.0},
        ])
        data = client.get("/api/reports/monthly-trends").json()
        assert [m["month"] for m in data] == ["2025-11", "2025-12", "2026-01", "2026-02"]
        for m in data[1:3]:
            assert m["order_count"] == 0 and m["revenue"] == 0.0 and m["delivered_count"] == 0
        assert data[0]["order_count"] == 1 and data[3]["revenue"] == 100.0

    def test_narrow_filter_has_contiguous_months(self, client):
        data = client.get("/api/reports/monthly-trends?warehouse=Tokyo&category=Sensors&status=Delivered").json()
        months = [m["month"] for m in data]
        expected = []
        y, mo = map(int, months[0].split("-"))
        while f"{y:04d}-{mo:02d}" <= months[-1]:
            expected.append(f"{y:04d}-{mo:02d}")
            y, mo = (y + 1, 1) if mo == 12 else (y, mo + 1)
        assert months == expected
