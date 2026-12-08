# Factory Inventory Management System

A full-stack demo application for a Claude Code workshop — inventory management, order tracking, demand forecasting, and analytics for factory operations.

![Dashboard](docs/dashboard-screenshot.png)

## Tech Stack

- **Frontend**: Vue 3 + Vite (port 3000)
- **Backend**: Python FastAPI (port 8001)
- **Data**: In-memory mock data (no database)

## Features

- Dashboard with interactive filtering and key metrics
- Inventory tracking across multiple warehouses
- Order management with status tracking
- Demand forecasting with trend analysis
- Backlog monitoring
- Spending analytics

## Quick Start

**One-command startup:**
```bash
./scripts/start.sh
# Starts both backend and frontend
# Backend: http://localhost:8001
# Frontend: http://localhost:3000
# API Docs: http://localhost:8001/docs
```

**Manual startup:**

Backend:
```bash
cd server
uv venv && uv sync
uv run python main.py
```

Frontend:
```bash
cd client
npm install
npm run dev
```

## Configuration

The backend reads these environment variables. The defaults are safe for local development.

| Variable | Default | Purpose |
|---|---|---|
| `API_TOKEN` | unset | When set, every `POST`/`PATCH`/`DELETE` under `/api` needs `Authorization: Bearer <token>` (otherwise 401). When unset, writes are open and the server logs a warning at startup. |
| `APP_ENV` | `development` | `production` hides `/docs`, `/redoc` and `/openapi.json`, and the server refuses to start if `API_TOKEN` is unset or `CORS_ORIGINS` contains `*`. |
| `HOST` | `127.0.0.1` | Bind address. Use `0.0.0.0` only inside a container or behind a proxy. |
| `PORT` | `8001` | Listen port. |
| `CORS_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Comma-separated list of browser origins allowed to call the API. |

The frontend reads `client/.env` (copy `client/.env.example`):

| Variable | Purpose |
|---|---|
| `VITE_API_BASE_URL` | API base URL, e.g. `http://localhost:8001/api` |
| `VITE_API_TOKEN` | Sent as the bearer token. Must equal the server's `API_TOKEN`. |

`VITE_*` values are compiled into the JavaScript bundle, so anyone who can load the frontend can read `VITE_API_TOKEN`. The token keeps out other machines and other websites. It does not authenticate individual users. Never commit a real token: `.env` files are gitignored.

Example with auth enabled:
```bash
# server
API_TOKEN=change-me uv run python main.py
# client/.env
VITE_API_TOKEN=change-me
```

Built-in limits: request bodies over 64 KB get a 413. Out-of-range fields get a 422 (for example, a task title over 200 characters, a PO quantity outside 1 to 1,000,000, or a restock budget above what the forecast can use). Creating a task, purchase order or restock order when that list is full gets a 409. Responses of 1 KB or more are gzip-compressed.

## API Endpoints

Filterable endpoints take the optional query params `warehouse`, `category`, `status` and `month`. `month` is `YYYY-MM`, a quarter (`Q1-2025`) or `all`. Any other value gets a 422.

- `GET /api/inventory` - Inventory items
- `GET /api/orders` - Orders. Optional paging: `limit` (1-500) and `offset` (>= 0). The `X-Total-Count` header holds the total number of matching orders.
- `GET /api/demand` - Demand forecasts
- `GET /api/backlog` - Backlog items
- `GET /api/dashboard/summary` - Summary statistics
- `GET /api/dashboard/order-stats` - Order aggregates for the dashboard: status counts, on-time rate, monthly counts, per-product totals
- `GET /api/spending/*` - Spending data
- `POST /api/tasks`, `PATCH`/`DELETE /api/tasks/{id}`, `POST /api/purchase-orders`, `POST /api/restock-orders` - Writes (need the bearer token when `API_TOKEN` is set)

## Demo Data

Mock data includes:
- Inventory items (Circuit Boards, Sensors, Actuators, Controllers)
- Orders spanning 12 months (Delivered, Shipped, Processing, Backordered)
- Demand forecasts with trends
- Backlog items
- Spending transactions

Data files: `server/data/*.json`

## Production Build

```bash
cd client
npm run build  # Output: client/dist/
```

## Platform Notes

**macOS/Linux:** The one-command startup script (`./scripts/start.sh`) and stop script (`./scripts/stop.sh`) work out of the box.

**Windows:** The shell scripts in `scripts/` are macOS/Linux only. Use the manual startup commands instead — run each in a separate terminal:

Backend:
```bash
cd server
uv venv && uv sync
uv run python main.py
```

Frontend:
```bash
cd client
npm install
npm run dev
```

To stop the servers, press Ctrl+C in each terminal window.

---

**Note:** Demo application with in-memory data. The shared `API_TOKEN` guards writes, but there are no per-user accounts, no rate limiting and no persistence. Do not run it in production as is.
