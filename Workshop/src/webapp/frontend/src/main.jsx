import React, { createContext, useMemo, useState } from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, NavLink, Route, Routes } from "react-router-dom";
import "./styles/app.css";

import Dashboard from "./pages/Dashboard.jsx";
import DataManager from "./pages/DataManager.jsx";
import TopItems from "./pages/TopItems.jsx";
import Forecast from "./pages/Forecast.jsx";
import FlowsMap from "./pages/FlowsMap.jsx";
import Stockouts from "./pages/Stockouts.jsx";
import Inventory from "./pages/Inventory.jsx";
import Suppliers from "./pages/Suppliers.jsx";

// shared SKU state so the selection survives when switching pages
export const SkuContext = createContext({
  sku: "",
  setSku: () => {},
});

function Layout() {
  const [sku, setSku] = useState("");

  // memo so the provider value doesn't change on every render
  const ctxValue = useMemo(() => ({ sku, setSku }), [sku]);

  return (
    <SkuContext.Provider value={ctxValue}>
      <div className="layout">
        <aside className="sidebar">
          <div className="sidebarTop">
            <div className="brand">
              <div className="brandMark">SC</div>
              <div>
                <div className="brandTitle">SupplyChain</div>
                <div className="brandSubtitle">Control Tower</div>
              </div>
            </div>

            <div className="navShell">
              <div className="navSectionLabel">Navigation</div>
              <nav className="nav">
                {/* className is controlled manually so we can reuse our CSS "active" class */}
                <NavLink to="/" end className={({ isActive }) => (isActive ? "active" : "")}>
                  Dashboard
                </NavLink>
                <NavLink to="/data" className={({ isActive }) => (isActive ? "active" : "")}>
                  Data Manager
                </NavLink>
                <NavLink to="/top-items" className={({ isActive }) => (isActive ? "active" : "")}>
                  Top Items
                </NavLink>
                <NavLink to="/forecast" className={({ isActive }) => (isActive ? "active" : "")}>
                  Forecast
                </NavLink>
                <NavLink to="/flows" className={({ isActive }) => (isActive ? "active" : "")}>
                  Flows Map
                </NavLink>
                <NavLink to="/stockouts" className={({ isActive }) => (isActive ? "active" : "")}>
                  Stockouts
                </NavLink>
                <NavLink to="/inventory" className={({ isActive }) => (isActive ? "active" : "")}>
                  Inventory
                </NavLink>
                <NavLink to="/suppliers" className={({ isActive }) => (isActive ? "active" : "")}>
                  Suppliers
                </NavLink>
              </nav>
            </div>
          </div>

          <div className="sidebarFooter">
            <div className="statusCard">
              <div>
                <div className="statusLabel">System status</div>
                <div className="statusValue">All systems nominal</div>
              </div>
              <div className="statusDot" />
            </div>

            {/* just a quick reminder of where the backend is running */}
            <div className="notice" style={{ marginTop: 12 }}>
              Backend: <b>127.0.0.1:8000</b>
            </div>
          </div>
        </aside>

        <main className="main">
          <div className="topbar">
            <div>
              <div className="topbarLabel">Operations cockpit</div>
              <div className="topbarTitle">Logistics Command Center</div>
            </div>
            <div className="topbarActions">
              {/* placeholder badges for now */}
              <span className="pill subtle">Live mode</span>
              <span className="pill subtle">UTC 00:00</span>
            </div>
          </div>

          <div className="mainBody">
            {/* routes stay inside Layout so sidebar/topbar stay fixed */}
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/data" element={<DataManager />} />
              <Route path="/top-items" element={<TopItems />} />
              <Route path="/forecast" element={<Forecast />} />
              <Route path="/flows" element={<FlowsMap />} />
              <Route path="/stockouts" element={<Stockouts />} />
              <Route path="/inventory" element={<Inventory />} />
              <Route path="/suppliers" element={<Suppliers />} />
            </Routes>
          </div>
        </main>
      </div>
    </SkuContext.Provider>
  );
}

// app entry point
ReactDOM.createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <Layout />
  </BrowserRouter>
);
