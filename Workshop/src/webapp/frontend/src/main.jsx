import React, { createContext, useMemo, useState } from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, NavLink, Route, Routes } from "react-router-dom";
import "./styles/app.css";

import Dashboard from "./pages/Dashboard.jsx";
import DataManager from "./pages/DataManager.jsx";
import TopItems from "./pages/TopItems.jsx";
import Forecast from "./pages/Forecast.jsx";
import FlowsMap from "./pages/FlowsMap.jsx";

export const SkuContext = createContext({
  sku: "",
  setSku: () => {},
});

function Layout() {
  const [sku, setSku] = useState("");

  const ctxValue = useMemo(() => ({ sku, setSku }), [sku]);

  return (
    <SkuContext.Provider value={ctxValue}>
      <div className="layout">
        <aside className="sidebar">
          <div className="brand">SupplyChain • Control Tower</div>

          <nav className="nav">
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
          </nav>

          <div className="notice" style={{ marginTop: 14 }}>
            Backend: <b>127.0.0.1:8000</b>
          </div>
        </aside>

        <main className="main">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/data" element={<DataManager />} />
            <Route path="/top-items" element={<TopItems />} />
            <Route path="/forecast" element={<Forecast />} />
            <Route path="/flows" element={<FlowsMap />} />
          </Routes>
        </main>
      </div>
    </SkuContext.Provider>
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <Layout />
  </BrowserRouter>
);
