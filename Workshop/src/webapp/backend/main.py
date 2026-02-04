from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ..backend.state import get_active_bundle, has_overrides
from ..backend.routes import data, kpis, items, forecast, flows, meta, stockouts, inventory, suppliers

# main FastAPI application
app = FastAPI(title="Supply Chain API", version="1.0")

# allow local frontend dev servers to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:8080",
        "http://localhost:8080",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# register API routes by domain
app.include_router(data.router, prefix="/api/data", tags=["data"])
app.include_router(kpis.router, prefix="/api/kpis", tags=["kpis"])
app.include_router(items.router, prefix="/api/items", tags=["items"])
app.include_router(forecast.router, prefix="/api/forecast", tags=["forecast"])
app.include_router(flows.router, prefix="/api/flows", tags=["flows"])
app.include_router(meta.router, prefix="/api/meta", tags=["meta"])
app.include_router(stockouts.router, prefix="/api/stockouts", tags=["stockouts"])
app.include_router(inventory.router, prefix="/api/inventory", tags=["inventory"])
app.include_router(suppliers.router, prefix="/api/suppliers", tags=["suppliers"])


@app.get("/api/health")
def health():
    # simple health + dataset mode endpoint
    bundle = get_active_bundle()
    nb_orders = int(bundle.orders["OrderId"].nunique()) if "OrderId" in bundle.orders.columns else 0
    mode = "overrides" if has_overrides() else "embedded"
    return {"status": "ok", "mode": mode, "nb_orders": nb_orders}
