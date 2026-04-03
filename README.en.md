# SUPPLY CHAIN PROJECT - Sales Analysis and Demand Forecasting Dashboard

English | [Français](README.md)

![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-Frontend-61DAFB?logo=react&logoColor=0B0F19)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?logo=sqlite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)

Retail supply chain project built from Lokad workshops, first as a Streamlit baseline and then as a modern FastAPI + React web app.

For this project, we worked with a quantitative supply chain engineer from Lokad. He suggested that we build on two workshops that closely reflect the way a supply chain planner at Lokad approaches consulting use cases.

He also provided Excel files containing real data from a partner company (probably Celio, which we prefer to keep anonymous for confidentiality reasons).

Below is the list of workshops used as the foundation of this project:

- **Workshop #2: Sales Analysis** (https://docs.lokad.com/gallery/workshop-sales-analysis/)
- **Workshop #4: Demand Forecasting** (https://docs.lokad.com/gallery/workshop-demand-forecasting/)

---

## Project Goal

The goal of this project is to build an interactive dashboard that helps analyze sales performance and generate demand forecasts for a retail company. The application combines descriptive analytics (workshop #2) and quantitative forecasting (workshop #4) in one unified and intuitive interface.

## Project Description

This supply chain management project provides a complete analytics and optimization solution for retail companies. The work was developed in two phases:

**Phase 1 - Streamlit Application (Baseline)**: We first built a Streamlit application that serves as a prototype and reference implementation. It makes it possible to visualize the data, analyze sales performance, generate forecasts, and explore logistics flows interactively.

**Phase 2 - Modern Web App**: We then developed a more powerful web application using a modern architecture with FastAPI for the backend and React for the frontend. This architecture delivers better performance, better scalability, and a stronger user experience while preserving all features from the original Streamlit baseline.

The application covers the full supply chain workflow: sales analysis, inventory optimization, demand forecasting, stockout analysis, and supplier performance evaluation.

In the web app, user imports feed a local **SQLite** database. This provides a **single source of truth** shared across all API routes and prepares the project for a future migration to PostgreSQL.

## Stack

- Backend: FastAPI
- Frontend: React + Vite
- Visualization: ECharts, Deck.gl, MapLibre
- Data: TSV + SQLite
- Local deployment: Docker Compose

## Architecture

```mermaid
flowchart LR
    A[TSV files] --> B[Loading / validation]
    B --> C[SQLite]
    C --> D[FastAPI API]
    D --> E[React frontend]
    C --> F[Analytics services]
    C --> G[Forecast service]
```

## Application Preview

### Dashboard

![Main web app dashboard](docs/assets/demo/dashboard-page.png)

### Main Pages

<table>
  <tr>
    <td align="center">
      <img src="docs/assets/demo/forecast-page.png" alt="SKU forecasting" width="100%">
      <br>
      <sub>Probabilistic SKU forecasting</sub>
    </td>
    <td align="center">
      <img src="docs/assets/demo/flows_map.png" alt="Logistics flows map" width="100%">
      <br>
      <sub>3D logistics flows map</sub>
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="docs/assets/demo/inventory-1.png" alt="Inventory optimization" width="100%">
      <br>
      <sub>Inventory optimization and recommendations</sub>
    </td>
    <td align="center">
      <img src="docs/assets/demo/stockouts-1.png" alt="Stockout analysis" width="100%">
      <br>
      <sub>Stockout analysis and revenue impact</sub>
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="docs/assets/demo/suppliers-1.png" alt="Supplier performance" width="100%">
      <br>
      <sub>Supplier performance and risk analysis</sub>
    </td>
    <td align="center">
      <img src="docs/assets/demo/data_manager.png" alt="Data manager" width="100%">
      <br>
      <sub>Data import, validation, and editing</sub>
    </td>
  </tr>
</table>

<details>
<summary>Additional screenshots</summary>

<table>
  <tr>
    <td align="center">
      <img src="docs/assets/demo/sign-in-page.png" alt="Sign in page" width="100%">
      <br>
      <sub>Authentication and demo accounts</sub>
    </td>
    <td align="center">
      <img src="docs/assets/demo/top_items.png" alt="Top items" width="100%">
      <br>
      <sub>Top items by revenue</sub>
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="docs/assets/demo/inventory-2.png" alt="Inventory details" width="100%">
      <br>
      <sub>Detailed inventory recommendations</sub>
    </td>
    <td align="center">
      <img src="docs/assets/demo/inventory-3.png" alt="Days of inventory" width="100%">
      <br>
      <sub>Days of inventory and stock status</sub>
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="docs/assets/demo/stockouts-2.png" alt="Stockout details" width="100%">
      <br>
      <sub>Additional stockout details</sub>
    </td>
    <td align="center">
      <img src="docs/assets/demo/suppliers-2.png" alt="Supplier details" width="100%">
      <br>
      <sub>Additional supplier details</sub>
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="docs/assets/demo/user-manag-1.png" alt="User management" width="100%">
      <br>
      <sub>User and role management</sub>
    </td>
    <td align="center">
      <img src="docs/assets/demo/user-manag-2.png" alt="User management details" width="100%">
      <br>
      <sub>Detailed administration view</sub>
    </td>
  </tr>
</table>

</details>

### Demo Access

- `admin@supplychain.io`
- `manager@supplychain.io`
- `employee@supplychain.io`
- `intern@supplychain.io`
- `visitor@supplychain.io`
- Default password: `supplychain2026`

## Main Features

### 1. **Data Import and Validation**
- Loading of 4 essential TSV files: Catalog, SKU, Orders, and StockOuts
- Automatic validation of required columns
- Secure in-session data handling
- **Web app: active dataset stored in a SQLite database**
- Ability to revert to the embedded dataset ("embedded" mode)

### 2. **Global Dashboard (Workshop #2)**
- **Key KPIs**:
  - Total revenue
  - Units sold
  - Number of orders
  - Number of unique SKUs
- **Time Analysis**:
  - Weekly or monthly sales views
  - Interactive trend chart

### 3. **Top Items Ranking**
- Top N items by revenue (configurable from 5 to 50)
- Full details: Reference, Category, Brand, Supplier
- Highlight of the #1 item and its characteristics

### 4. **SKU Forecasting (Workshop #4)**
- Intuitive SKU selection with detailed information
- Forecast horizon configuration (1 to 12 weeks)
- Clear historical vs forecast visualization
- Probabilistic forecast with confidence intervals (Monte Carlo)
- Seasonality support and exponential smoothing

### 5. **Logistics Flows Map**
- 3D visualization of flows between suppliers and stores
- Real-time stock representation
- Filtering by period and top N of the most important flows

### 6. **Stockout Analysis**
- Complete stockout analysis (frequency, duration, impacted SKUs)
- Estimated revenue impact
- Identification of at-risk SKUs
- Time trend visualization

### 7. **Inventory Optimization**
- Automatic safety stock calculation based on forecast uncertainty
- Reorder point (ROP) recommendations
- ABC analysis to classify SKUs by value
- Days of inventory (DOI) calculation
- Critical stock alerts

### 8. **Supplier Performance**
- Complete performance metrics (revenue, orders, reliability)
- Lead-time analysis
- Supplier ranking by global score
- Supplier risk identification
- Reliability and variability indicators

## Installation and Setup

### Prerequisites
- Python >=3.8
- pip
- Node.js >=18 + npm (for the frontend)
- Docker Desktop (optional, for a one-command launch)

#### Install Docker (macOS)
1. Download Docker Desktop for macOS from the official website.
2. Open the `.dmg` and move Docker to Applications.
3. Launch Docker Desktop and finish the installation.
4. Verify in the terminal:
   ```bash
   docker --version
   docker compose version
   ```

#### Install Docker (Windows)
1. Download Docker Desktop for Windows from the official website.
2. Run the installer and accept the default options (WSL2 recommended).
3. Start Docker Desktop and complete the setup.
4. Verify in PowerShell:
   ```powershell
   docker --version
   docker compose version
   ```

## Installation Steps

1. **Clone the repository**
   ```bash
   git clone https://github.com/YoussefSah05/supply-chain-project.git
   cd supply-chain-project
   ```

2. **(Docker option) Quick start**
   ```bash
   cd Workshop
   docker compose up --build
   ```

3. **Manual installation (without Docker)**
   Follow the steps below.

4. **Install Python dependencies**
   ```bash
   cd Workshop
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   # Webapp dependencies (if not already included in requirements.txt)
   pip install fastapi uvicorn pydantic python-multipart
   ```

5. **Install frontend dependencies**
   ```bash
   cd src/webapp/frontend
   npm install
   ```

6. **(Optional) Install test dependencies**
   ```bash
   cd Workshop
   pip install -r requirements-dev.txt
   ```

### Project Structure
```text
supply-chain-project/
├── README.md
├── README.en.md
├── docs/
│   └── assets/
│       └── demo/
└── Workshop/
    ├── docker/                     # Dockerfiles + Nginx config
    │   ├── Dockerfile.backend
    │   ├── Dockerfile.frontend
    │   └── nginx.conf
    ├── docker-compose.yml
    ├── files/                      # TSV datasets
    │   ├── Catalog.tsv
    │   ├── SKU.tsv
    │   ├── Orders.tsv
    │   └── StockOuts.tsv
    ├── runtime/                    # Local SQLite database (web app)
    ├── src/
    │   ├── streamlit/              # Streamlit baseline
    │   │   └── app.py
    │   ├── data_loader.py          # Data loading and validation
    │   ├── analysis_service.py     # Analytics services (KPIs, ABC, etc.)
    │   ├── forecast_service.py     # Forecasting services
    │   └── webapp/                 # Modern web app (FastAPI + React)
    │       ├── backend/            # FastAPI backend
    │       │   ├── state.py        # App state (embedded vs overrides)
    │       │   ├── db_service.py   # SQLite ingestion and loading
    │       │   ├── main.py
    │       │   └── routes/         # Domain-specific API routes
    │       └── frontend/           # React interface
    │           └── src/
    │               ├── pages/      # App pages
    │               └── components/ # Reusable components
    ├── web/                        # Geographic files
    │   └── locations.json
    ├── tests/
    └── requirements.txt
```

## Running the Application

### Streamlit Application (Baseline)

From the `Workshop/` directory:
```bash
streamlit run src/streamlit/app.py
```

### Modern Web App (FastAPI + React)

**Backend (FastAPI)**:
```bash
cd Workshop
uvicorn src.webapp.backend.main:app --reload --port 8000
```

**Frontend (React)**:
```bash
cd Workshop/src/webapp/frontend
npm run dev
```

**Web app access**:
- UI: `http://localhost:5173`
- API: `http://localhost:8000`

### Modern Web App via Docker

From the `Workshop/` directory:
```bash
docker compose up --build
```

**Web app access (Docker)**:
- UI: `http://localhost:8080`
- API: `http://localhost:8000`

**Stop Docker**:
```bash
docker compose down
```

## Tests (Pytest)

From the `Workshop/` directory:
```bash
pytest
```

## Data & SQLite Database (Web App)

- By default, the web app starts with an **embedded** dataset.
- When a user uploads a file (for example Orders), the corresponding table is **updated** in the active dataset.
- The active dataset is stored in a local backend **SQLite** database, which guarantees consistency across pages and calculations.

> Goal: provide more reliable data management than simple in-memory storage while staying lightweight and easy to run locally.
