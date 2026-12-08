"""
Tests for API security: bearer-token auth, settings, CORS, security headers and docs exposure.
"""
import pytest

import mock_data
from main import DEFAULT_CORS_ORIGINS, Settings, load_settings

TOKEN = "test-token-123"
TASK = {"title": "Check", "dueDate": "2026-01-10"}


@pytest.fixture(autouse=True)
def clear_in_memory_lists():
    """Tasks live in a shared in-memory list; reset it around each test."""
    mock_data.tasks.clear()
    yield
    mock_data.tasks.clear()


def auth(token=TOKEN, scheme="Bearer"):
    return {"Authorization": f"{scheme} {token}"}


class TestAuthTokenUnset:
    """With API_TOKEN unset (local development), writes are allowed without credentials."""

    def test_write_without_token_allowed(self, client):
        """Test that a task can be created and deleted without a token."""
        created = client.post("/api/tasks", json=TASK)
        assert created.status_code == 201
        assert client.delete(f"/api/tasks/{created.json()['id']}").status_code == 204


class TestAuthTokenSet:
    """With API_TOKEN set, every mutating /api request needs the bearer token."""

    @pytest.fixture
    def secured(self, make_client):
        return make_client(api_token=TOKEN)

    def test_post_without_token_rejected(self, secured):
        """Test that a POST without a token is 401 and creates nothing."""
        response = secured.post("/api/tasks", json=TASK)
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"
        assert mock_data.tasks == []

    @pytest.mark.parametrize("headers", [
        auth("wrong-token"),
        auth(TOKEN + "x"),
        auth(TOKEN, scheme="Basic"),
        {"Authorization": TOKEN},
        {"Authorization": "Bearer "},
    ])
    def test_post_with_bad_credentials_rejected(self, secured, headers):
        """Test that a wrong token or scheme is 401."""
        assert secured.post("/api/tasks", json=TASK, headers=headers).status_code == 401

    def test_post_with_token_allowed(self, secured):
        """Test that the right token is accepted, with a case-insensitive scheme."""
        assert secured.post("/api/tasks", json=TASK, headers=auth()).status_code == 201
        assert secured.post("/api/tasks", json=TASK, headers=auth(scheme="bearer")).status_code == 201

    def test_patch_and_delete_require_token(self, secured):
        """Test that toggling and deleting a task also need the token."""
        task_id = secured.post("/api/tasks", json=TASK, headers=auth()).json()["id"]

        assert secured.patch(f"/api/tasks/{task_id}").status_code == 401
        assert secured.delete(f"/api/tasks/{task_id}").status_code == 401
        assert mock_data.tasks[0]["status"] == "pending"

        assert secured.patch(f"/api/tasks/{task_id}", headers=auth()).status_code == 200
        assert secured.delete(f"/api/tasks/{task_id}", headers=auth()).status_code == 204

    @pytest.mark.parametrize("path, payload", [
        ("/api/purchase-orders", {}),
        ("/api/restock-orders", {}),
    ])
    def test_other_write_endpoints_require_token(self, secured, path, payload):
        """Test that PO and restock creation are protected, before any body validation."""
        assert secured.post(path, json=payload).status_code == 401

    def test_auth_checked_before_body_parsing(self, secured):
        """Test that malformed JSON without a token is 401, not 422."""
        response = secured.post("/api/tasks", content=b"{not json", headers={"Content-Type": "application/json"})
        assert response.status_code == 401

    def test_reads_do_not_require_token(self, secured):
        """Test that GET endpoints stay open."""
        assert secured.get("/api/tasks").status_code == 200
        assert secured.get("/api/inventory").status_code == 200


class TestSettings:
    """Test suite for environment-driven settings."""

    def test_defaults(self):
        """Test the development defaults: localhost bind, port 8001, local CORS origins."""
        settings = load_settings({})
        assert settings == Settings()
        assert settings.host == "127.0.0.1"
        assert settings.port == 8001
        assert settings.cors_origins == DEFAULT_CORS_ORIGINS
        assert settings.api_token is None

    def test_reads_environment(self):
        """Test that HOST, PORT, API_TOKEN and CORS_ORIGINS are read and trimmed."""
        settings = load_settings({
            "HOST": "0.0.0.0",
            "PORT": "9000",
            "API_TOKEN": "  abc  ",
            "CORS_ORIGINS": "https://a.example, https://b.example ,",
        })
        assert settings.host == "0.0.0.0"
        assert settings.port == 9000
        assert settings.api_token == "abc"
        assert settings.cors_origins == ("https://a.example", "https://b.example")

    @pytest.mark.parametrize("env", [
        {"APP_ENV": "production"},
        {"APP_ENV": "production", "API_TOKEN": "   "},
    ])
    def test_production_requires_token(self, env):
        """Test that production refuses to start without API_TOKEN."""
        with pytest.raises(RuntimeError, match="API_TOKEN"):
            load_settings(env)

    def test_production_rejects_wildcard_origin(self):
        """Test that production refuses CORS_ORIGINS=*."""
        with pytest.raises(RuntimeError, match="CORS_ORIGINS"):
            load_settings({"APP_ENV": "production", "API_TOKEN": TOKEN, "CORS_ORIGINS": "*"})

    def test_production_with_token_loads(self):
        """Test that a complete production configuration is accepted."""
        assert load_settings({"APP_ENV": "Production", "API_TOKEN": TOKEN}).is_production


class TestDocsExposure:
    """Test suite for /docs, /redoc and /openapi.json."""

    @pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
    def test_docs_available_outside_production(self, client, path):
        """Test that docs are served in development."""
        assert client.get(path).status_code == 200

    @pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
    def test_docs_hidden_in_production(self, make_client, path):
        """Test that docs are not served in production."""
        prod = make_client(app_env="production", api_token=TOKEN)
        assert prod.get(path).status_code == 404


class TestSecurityHeaders:
    """Test suite for defense-in-depth response headers."""

    @pytest.mark.parametrize("path", ["/api/inventory", "/api/does-not-exist", "/"])
    def test_api_responses_have_security_headers(self, client, path):
        """Test that API responses, including 404s, carry the security headers and CSP."""
        headers = client.get(path).headers
        assert headers["x-content-type-options"] == "nosniff"
        assert headers["referrer-policy"] == "no-referrer"
        assert headers["x-frame-options"] == "DENY"
        assert "default-src 'none'" in headers["content-security-policy"]

    def test_error_responses_have_security_headers(self, make_client):
        """Test that 401s from the auth guard also carry the headers."""
        response = make_client(api_token=TOKEN).post("/api/tasks", json=TASK)
        assert response.status_code == 401
        assert response.headers["x-content-type-options"] == "nosniff"

    def test_docs_page_not_broken_by_csp(self, client):
        """Test that the Swagger page, which loads scripts from a CDN, gets no strict CSP."""
        response = client.get("/docs")
        assert response.status_code == 200
        assert "content-security-policy" not in response.headers
        assert response.headers["x-content-type-options"] == "nosniff"


class TestCors:
    """Test suite for the CORS allowlist."""

    ALLOWED = "http://localhost:3000"
    EVIL = "https://evil.example"

    def preflight(self, client, origin, method="POST", headers="authorization,content-type"):
        return client.options("/api/tasks", headers={
            "Origin": origin,
            "Access-Control-Request-Method": method,
            "Access-Control-Request-Headers": headers,
        })

    def test_allowed_origin_preflight(self, client):
        """Test that the frontend origin may send Authorization and JSON, without credentials."""
        response = self.preflight(client, self.ALLOWED)
        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == self.ALLOWED
        assert "access-control-allow-credentials" not in response.headers
        allowed_methods = response.headers["access-control-allow-methods"]
        for method in ["GET", "POST", "PATCH", "DELETE"]:
            assert method in allowed_methods
        assert "PUT" not in allowed_methods

    def test_unknown_origin_preflight_rejected(self, client):
        """Test that a preflight from another site is refused."""
        response = self.preflight(client, self.EVIL)
        assert response.status_code == 400
        assert "access-control-allow-origin" not in response.headers

    def test_unknown_origin_gets_no_cors_headers(self, client):
        """Test that a simple GET from another site is not readable cross-origin."""
        response = client.get("/api/tasks", headers={"Origin": self.EVIL, "Cookie": "a=b"})
        assert "access-control-allow-origin" not in response.headers
        assert "access-control-allow-credentials" not in response.headers

    def test_disallowed_method_and_header(self, client):
        """Test that PUT and arbitrary request headers are not allowed."""
        assert self.preflight(client, self.ALLOWED, method="PUT").status_code == 400
        assert self.preflight(client, self.ALLOWED, headers="x-custom").status_code == 400

    def test_total_count_header_exposed(self, client):
        """Test that the frontend can read X-Total-Count."""
        response = client.get("/api/orders?limit=1", headers={"Origin": self.ALLOWED})
        assert response.headers["access-control-allow-origin"] == self.ALLOWED
        assert "x-total-count" in response.headers["access-control-expose-headers"].lower()

    def test_custom_origins(self, make_client):
        """Test that CORS_ORIGINS replaces the default list."""
        custom = make_client(cors_origins=("https://app.example",))
        assert self.preflight(custom, "https://app.example").status_code == 200
        assert self.preflight(custom, self.ALLOWED).status_code == 400

    def test_auth_error_readable_by_frontend(self, make_client):
        """Test that a 401 still has CORS headers so the frontend can show the error."""
        response = make_client(api_token=TOKEN).post("/api/tasks", json=TASK, headers={"Origin": self.ALLOWED})
        assert response.status_code == 401
        assert response.headers["access-control-allow-origin"] == self.ALLOWED
