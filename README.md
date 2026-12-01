# Supply Chain Control Tower

Retail sales analysis, probabilistic demand forecasting and inventory analytics in one web app: a FastAPI service
layer over SQLite, with a React dashboard on top.

English | [Français](README.fr.md)

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=0B0F19)
![Tests](https://img.shields.io/badge/pytest-41%20passing-2E7D32)

![Forecast page: monthly demand history for one SKU followed by a 12-month forecast with P10, P25, median, P75 and P90 bands](docs/assets/screenshots/forecast-bands-monthly-1440.webp)

<sub>Forecast page at 1440×900, run locally on the embedded workshop dataset: SKU `10014552/Berlin`, monthly buckets,
12-month horizon, 250 Monte Carlo samples, seed 42. The solid line is recorded demand (2019–2022); the dotted and
dashed lines after it are the forecast quantiles.</sub>

## Why it exists

A supply-chain planner starts from the same questions every time: what sold, where, and when; what demand to expect
next; which items are about to run out; and which suppliers to rely on. This project answers those questions over
one dataset (a product catalogue, store-level SKUs, about 106,000 order lines, and stockout records) instead of
across separate spreadsheets.

It is a team school project built on two supply-chain workshops (#2 Sales Analysis and #4 Demand Forecasting) that an
industry partner provided, with guidance from one of the partner's quantitative supply-chain engineers. Following that
approach, forecasts are distributions, not single numbers: each forecast period reports P10 to P90 quantiles, so a
reorder decision can use a pessimistic or optimistic estimate as well as the median.

## Highlights

- **Probabilistic forecasting.** Holt double exponential smoothing (level α = 0.3, trend β = 0.1), with an optional
  multiplicative seasonal decomposition (period 4 for weekly buckets, 12 for monthly). Monte Carlo sampling around the
  point forecast gives P10/P25/P50/P75/P90 bands, and the spread grows with √horizon
  ([`forecast_service.py`](Workshop/src/forecast_service.py)).
- **Inventory policy.** Safety stock = z × √(lead time in weeks) × the weekly forecast error, and reorder point =
  average daily demand × lead time + safety stock. Lead time and service level (90/95/99 %) are inputs on the page.
  Each SKU is classed A/B/C on cumulative revenue (80 / 95 %) and labelled by days of inventory
  ([`analysis_service.py`](Workshop/src/analysis_service.py)).
- **Stockout analysis.** Counts stockout frequency and duration per SKU, and estimates lost revenue as stockout
  days × the SKU's average daily revenue on days without a stockout.
- **Supplier scoring.** Ranks suppliers on a weighted score: revenue 0.4, reliability 0.3, order frequency 0.2,
  average order value 0.1. Reliability combines the spread of order intervals with the sample count. The dataset has
  no promised or actual delivery dates, so lead time is approximated from the interval between orders.
- **3D flows map.** deck.gl arcs from suppliers to the Paris, Berlin and Milan stores on a MapLibre basemap. Column
  heights show stock on order and stock on hand, and a date range filters the flows.
- **TSV import with validation.** Upload the four tables (Catalog, SKU, Orders, StockOuts) or replace one of them.
  Required columns are checked before anything is written to SQLite. You can also edit rows in the browser, and
  *Reset to Embedded* restores the bundled dataset.

## Visual tour

| | |
|---|---|
| ![Dashboard with revenue, units, orders and SKU counts above a weekly revenue and units chart](docs/assets/screenshots/dashboard-kpis-1440.webp) | ![Inventory page with KPI tiles, ABC classification donut and stock status pie](docs/assets/screenshots/inventory-abc-status-1440.webp) |
| **Dashboard.** Global KPIs and weekly revenue and units for 2019-02 to 2022-12. | **Inventory.** ABC classes and stock status at 7-day lead time and a 95 % service level. |
| ![Stockout page with KPI tiles and a weekly chart of stockout days, unique SKUs and stockout rate](docs/assets/screenshots/stockouts-trend-impact-1440.webp) | ![Flows map with arcs from supplier locations to Paris, Berlin and Milan](docs/assets/screenshots/flows-map-2022-1440.webp) |
| **Stockouts.** Stockout days over time and the estimated revenue impact. | **Flows map.** 21 supplier→store lanes for 2022 (deck.gl, rendered with SwiftShader). |

All screenshots come from the real app running locally at 1440×900 on the embedded workshop dataset.
[docs/showcase/use-cases.md](docs/showcase/use-cases.md) walks through four planner workflows with more captures. The
"Live mode", "UTC 00:00" and "All systems nominal" badges in the shell are static placeholders, not live status.

![Flows map for 2022 being orbited: purple supplier arcs and green store arcs over Europe](docs/assets/gifs/flows-map-rotate.gif)

<sub>Recorded 2026-12-01 from the running app (headless Chrome, SwiftShader WebGL), real workshop data, no edits beyond
trimming. The full 63-second walkthrough, from sign-in through dashboard, forecast, trajectories, inventory, stockouts
and the flows map, is [control-tower-walkthrough-1440.mp4](docs/assets/videos/control-tower-walkthrough-1440.mp4)
(1440×900, no audio).</sub>

## Architecture

```mermaid
flowchart LR
    subgraph Data
        TSV["Workshop/files/*.tsv<br/>(embedded dataset)"]
        LOC["web/locations.json<br/>(store and supplier coordinates)"]
    end
    subgraph Services["Workshop/src"]
        DL["data_loader.py<br/>schema validation, DataBundle"]
        DB["db_service.py<br/>SQLite ingest and load"]
        AS["analysis_service.py<br/>KPIs, ABC, inventory, stockouts, suppliers"]
        FS["forecast_service.py<br/>Holt, seasonal, Monte Carlo"]
    end
    subgraph API["FastAPI (src/webapp/backend)"]
        ST["state.py<br/>active dataset, version counter"]
        R["routes: data, kpis, items, forecast,<br/>flows, meta, stockouts, inventory, suppliers"]
    end
    SQL[("runtime/app.db")]
    UI["React + Vite SPA<br/>ECharts, deck.gl, MapLibre"]
    SL["Streamlit baseline<br/>src/streamlit/app.py"]

    TSV --> DL --> ST
    ST <--> DB <--> SQL
    ST --> R
    R --> AS
    R --> FS
    FS --> AS
    LOC --> R
    R -- "JSON over /api" --> UI
    DL --> SL
    AS --> SL
    FS --> SL
```

- **`state.py`** loads the embedded TSVs at startup, writes them to `Workshop/runtime/app.db`, and keeps the active
  `DataBundle` in memory. An upload or row edit becomes an override table. The app then rebuilds the full bundle,
  re-ingests it into SQLite and increments a version counter.
- **Routes** are thin. They read the active bundle and call the service layer. The inventory and supplier endpoints
  cache results with `lru_cache`, keyed on that version counter, so the expensive aggregations run once per dataset
  change.
- **The service layer** (`analysis_service.py`, `forecast_service.py`) is plain pandas/NumPy with no web
  dependencies. The Streamlit prototype and the FastAPI app share it, so the move to API + SPA did not require
  rewriting the analysis.
- **The frontend** (`src/webapp/frontend`) is a React Router SPA with one page per domain. `api.js` points at
  `http://127.0.0.1:8000/api`.

## Engineering notes

- **From prototype to app.** The first version was a single Streamlit script (French UI). It is still in the repo as
  `src/streamlit/app.py`. The team then moved the logic into importable services and put FastAPI routes and a React
  frontend in front of them.
- **One source of truth.** Imports and edits used to live in per-session memory. They are now ingested into SQLite,
  so every route sees the same active dataset and can revert to the embedded data.
- **Reproducible forecasts.** `probabilistic_forecast` accepts a seed (the page defaults to 42), so a given set of
  inputs always returns the same quantiles. Negative demand samples are clipped to zero. With fewer than eight
  history points, the seasonal step is skipped and the forecast falls back to plain Holt smoothing.
- **Known simplifications.** Lead time is a proxy (see Supplier scoring above). The forecast error is the standard
  deviation of one-step in-sample residuals. The repository contains no backtest or accuracy metric (MAPE, pinball
  loss).

## Getting started

Prerequisites: Python 3.11 (the version the backend Docker image uses; pandas 2.1.0 has no wheels for newer
Pythons), Node.js 18+ and npm. Docker Desktop is optional.

### Backend and frontend (development)

```bash
git clone https://github.com/YoussefSah05/supply-chain-project.git
cd supply-chain-project/Workshop

python3.11 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt

uvicorn src.webapp.backend.main:app --reload --port 8000
```

In a second terminal:

```bash
cd supply-chain-project/Workshop/src/webapp/frontend
npm install
npm run dev                          # http://localhost:5173
```

Sign in with one of the demo accounts listed on the sign-in page (for example `admin@supplychain.io`, password
`supplychain2026`). The API health check is at `http://127.0.0.1:8000/api/health`, and the interactive docs are at
`http://127.0.0.1:8000/docs`.

### Docker Compose

```bash
cd Workshop
docker compose up --build            # UI http://localhost:8080, API http://localhost:8000
docker compose down
```

The compose file builds a Python 3.11 backend image and a Node 20 build stage, then serves the frontend from
nginx.

### Streamlit baseline

```bash
cd Workshop
pip install "pyarrow<18"             # see note below
streamlit run src/streamlit/app.py
```

`requirements.txt` pins NumPy 1.26.4 but not pyarrow, which Streamlit depends on. Recent pyarrow releases require
NumPy 2, so the Streamlit app fails at import until you install an older pyarrow (17.0.0 was verified).

## Configuration

The project defines no environment variables. These settings are fixed in code:

| Setting | Where | Value |
|---|---|---|
| API base URL used by the frontend | `src/webapp/frontend/src/api.js` | `http://127.0.0.1:8000/api` |
| Allowed CORS origins | `src/webapp/backend/main.py` | `localhost` / `127.0.0.1` on ports 5173 and 8080 |
| SQLite file | `src/db_service.py` | `Workshop/runtime/app.db` (created at startup, git-ignored) |
| Embedded dataset | `src/data_loader.py` | `Workshop/files/{Catalog,SKU,Orders,StockOuts}.tsv` |
| Store and supplier coordinates | `web/locations.json` | used by the flows map |
| Demo accounts | `src/webapp/frontend/src/AuthContext.jsx` | five roles, shared default password |

## Security note

Sign-in and roles exist **only in the browser**. They demonstrate role-based navigation and are not access control.
The user list and PBKDF2 password hashes are stored in `localStorage`, the session in `sessionStorage`, and the
default password is in the frontend source. The five roles (admin, manager, employee, intern, visitor) only control
which pages appear in the navigation. The FastAPI backend has no authentication, so anyone who can reach port 8000
can read and replace the data. Run it locally only.

## Repository structure

```text
README.md, README.fr.md      English and French documentation
docs/
  assets/screenshots/        current captures used in this README (WebP, 1440×900)
  assets/demo/               earlier PNG gallery used by README.fr.md
  showcase/                  use cases and video storyboard
project.json                 machine-readable project summary
Workshop/
  docker-compose.yml, docker/   backend and nginx frontend images
  files/                     embedded workshop dataset (TSV)
  web/locations.json         coordinates for the flows map
  src/
    data_loader.py  db_service.py  analysis_service.py  forecast_service.py
    streamlit/app.py         phase-1 prototype
    webapp/backend/          FastAPI app, state, routes/
    webapp/frontend/         React + Vite SPA (pages/, components/)
  tests/                     pytest suite
```

## Testing

```bash
cd Workshop
pytest
```

The suite collects 41 tests across 12 test modules. They cover the data loader schema checks, the analysis and
forecast services (P10 ≤ … ≤ P90 ordering, non-negative output, short-series fallbacks), SQLite round trips, the
override/reset state, route helpers, and the API routes through FastAPI's `TestClient`. On 2026-12-01 all 41 passed
on Python 3.11 with the pinned requirements. There is no CI workflow; tests run locally.

## Dataset

`Workshop/files/` holds the workshop dataset used for every screenshot:

- 213 catalogue items and 639 store-level SKUs
- 106,109 order lines (105,703 distinct order IDs) dated 2019-02-25 to 2022-12-31
- 1,031 stockout records
- three stores (Paris, Berlin, Milan) and seven suppliers

The owner has confirmed this is open workshop data.

## Team

A three-person school project, from October 2025 to April 2026. The credits below come from the git history.

- **Youssef Sahraoui** ([@YoussefSah05](https://github.com/YoussefSah05)), 48 commits:
  - developed the Streamlit prototype further, adding the data loader, the embedded/imported data management and the
    stock and flows map;
  - migrated it to FastAPI + React, writing the backend app, the state, the schemas and most routes, plus the
    Dashboard, Data Manager, Top Items, Forecast and Flows Map pages;
  - added the inventory, stockout and supplier analysis services and wired them into the web app;
  - built the client-side sign-in, role-based navigation and user management, and the version-keyed caching;
  - wrote the pytest suite and the Docker Compose setup, and refactored the forecast service.
- **Soufiane Sondali**, 30 commits: imported the dataset and organised the repository, wrote the early analysis and
  forecast service functions, integrated SQLite (`db_service.py` and the SQLite-backed state), and built the
  Inventory, Stockouts and Suppliers React pages.
- **Achraf Badali**, 3 commits: wrote the first Streamlit `app.py` and the forecasting method that the forecast
  service is built on (Holt smoothing, seasonal decomposition and Monte Carlo quantiles).

## Status and roadmap

The project is complete as a school project and runs locally only; there is no hosted deployment. Items mentioned in
the code or earlier docs that are **not** implemented:

- server-side authentication and authorisation for the API (today's roles are a UI demo);
- a migration from SQLite to PostgreSQL (the original README plans this);
- real supplier lead times from promised and actual delivery dates;
- forecast backtesting and accuracy reporting;
- a mobile layout (the app shell is desktop-only at 390 px).

## Licence

The repository has no licence file, so all rights are reserved by the authors.
