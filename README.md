# ZiroStock AI — Hyperlocal Flash Sale Inventory Allocator

An end-to-end prototype for reallocating stock between quick-commerce dark stores. It includes:
- FastAPI backend and REST API
- Streamlit operations dashboard
- MySQL schema + optional SQLite development mode
- Stockout-risk detection (90-minute horizon)
- Surplus-store detection with safety buffers
- Mock route-time, vehicle-availability and transfer-cost estimation
- Transfer manifest and dispatch instructions
- Simulated inventory/listing synchronization
- Optional weather/traffic modifiers
- Safe-failure handling and automated tests

> This is a decision-support prototype using synthetic/demo data. Transfers and app sync are simulated. Do not connect it to production inventory without authentication, authorization, idempotency, audit logging, operational approvals and integration testing.

## Architecture

```text
Streamlit dashboard
       |
       | HTTP / JSON
       v
FastAPI service  ---- Inventory/route/vehicle services
       |                       |
       v                       v
Allocator agent <------ Forecast + risk + optimization
       |
       +---- transfer manifest / dispatch / listing-sync events
       |
       v
MySQL (production-style) or SQLite (local demo)
```

## Quick start (recommended: SQLite, no database server required)

Requirements: Python 3.10+

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env       # Windows
# cp .env.example .env       # macOS/Linux

# Terminal 1: API
uvicorn backend.main:app --reload

# Terminal 2: dashboard
streamlit run frontend/app.py
```

Open:
- Dashboard: http://localhost:8501
- API docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

On first startup, the app creates its local SQLite database and loads demo data if empty.

## MySQL setup

1. Create a MySQL database and user, then run `database/schema.sql`.
2. Edit `.env`:
```env
DATABASE_URL=mysql+pymysql://ziro_user:your_password@localhost:3306/zirostock
```
3. Install dependencies and restart the API.

The schema is included at `database/schema.sql`. SQLAlchemy creates/updates the application tables at startup; the SQL file documents the equivalent MySQL structure and indexes.

## Demo workflow

1. Open the dashboard and click **Run allocator**.
2. Review critical stockout risks and surplus hubs.
3. Inspect the generated transfer manifest.
4. Select a manifest and click **Dispatch selected transfer**.
5. The backend simulates the transfer and updates source/destination stock.
6. Check **Listing sync events** to see listing visibility changes for critically depleted stores.
7. Use **Reset demo data** to restore the initial scenario.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Service/database health |
| GET | `/api/stores` | List dark stores |
| GET | `/api/inventory` | Current inventory ledger |
| GET | `/api/routes` | Mock inter-hub route matrix |
| GET | `/api/vehicles` | Vehicle availability |
| POST | `/api/agent/run` | Run risk detection and allocation |
| GET | `/api/manifests` | List transfer manifests |
| POST | `/api/transfers/{id}/dispatch` | Simulate dispatch and inventory sync |
| GET | `/api/sync-events` | Listing/app sync event log |
| POST | `/api/demo/reset` | Reset synthetic demo data |

## Agent logic

- Estimated minutes of cover = available stock / forecast hourly burn × 60.
- A store is critical when cover is at or below the configurable 90-minute horizon.
- Demand forecast uses the current hourly burn rate multiplied by a configurable peak-demand factor.
- A source store must retain its safety stock after transfer.
- A transfer is proposed only when route time is within the risk window, a vehicle is available, and the donor has sufficient surplus.
- Quantity is capped by recipient's target buffer, donor surplus and vehicle capacity.
- Transfer cost = fixed dispatch cost + distance × per-km cost.
- Route time is modified by optional mock traffic/weather multipliers.
- If no feasible donor/vehicle/route exists, the agent emits a safe-failure recommendation and does not create an unsafe transfer.
- Critical listing visibility is reduced/paused in the simulated consumer app sync until stock recovers.

## Safe-failure case

If a critical store has no reachable donor with enough surplus, or no available vehicle, the allocator does **not** create a transfer. It records a `NO_FEASIBLE_TRANSFER` result and keeps the store listing restricted. This avoids promising stock that cannot be delivered.

## Testing

```bash
pytest -q
```

Tests cover stockout detection, donor safety buffer, route/vehicle feasibility and safe failure.

## Demo data

Five fictional stores and four products are loaded automatically. All names, inventory values, distances, consumption rates and vehicle data are synthetic.

## Important production gaps

Before production use, add real authentication/RBAC, secrets management, transaction locking, idempotency keys, event queue/retries, signed inventory sync, observability, approval thresholds, real route/traffic/weather providers, and security/load testing.
