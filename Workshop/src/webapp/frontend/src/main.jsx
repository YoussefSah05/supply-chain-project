import React, { createContext, useMemo, useState } from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, NavLink, Route, Routes } from "react-router-dom";
import "./styles/app.css";

import { AuthProvider, useAuth } from "./AuthContext.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import DataManager from "./pages/DataManager.jsx";
import TopItems from "./pages/TopItems.jsx";
import Forecast from "./pages/Forecast.jsx";
import FlowsMap from "./pages/FlowsMap.jsx";
import Stockouts from "./pages/Stockouts.jsx";
import Inventory from "./pages/Inventory.jsx";
import Suppliers from "./pages/Suppliers.jsx";
import Login from "./pages/Login.jsx";
import UserManagement from "./pages/UserManagement.jsx";
import AccessDenied from "./pages/AccessDenied.jsx";
import { canAccessRoute, getRoleDetails } from "./utils/roles.js";

// shared SKU state so the selection survives when switching pages
export const SkuContext = createContext({
  sku: "",
  setSku: () => {},
});

const NAV_ITEMS = [
  { key: "dashboard", label: "Dashboard", path: "/" },
  { key: "data", label: "Data Manager", path: "/data" },
  { key: "top-items", label: "Top Items", path: "/top-items" },
  { key: "forecast", label: "Forecast", path: "/forecast" },
  { key: "flows", label: "Flows Map", path: "/flows" },
  { key: "stockouts", label: "Stockouts", path: "/stockouts" },
  { key: "inventory", label: "Inventory", path: "/inventory" },
  { key: "suppliers", label: "Suppliers", path: "/suppliers" },
  { key: "users", label: "User Management", path: "/users" },
];

function ProtectedRoute({ allow, children }) {
  if (!allow) return <AccessDenied />;
  return children;
}

function Layout() {
  const [sku, setSku] = useState("");
  const { user, signOut } = useAuth();
  const roleDetails = getRoleDetails(user?.role);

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
                {NAV_ITEMS.filter((item) => canAccessRoute(user?.role, item.key)).map((item) => (
                  <NavLink
                    key={item.key}
                    to={item.path}
                    end={item.path === "/"}
                    className={({ isActive }) => (isActive ? "active" : "")}
                  >
                    {item.label}
                  </NavLink>
                ))}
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

            <div className="profileCard">
              <div>
                <div className="statusLabel">Signed in as</div>
                <div className="statusValue">{user?.name ?? "Guest"}</div>
                <div className="muted">{roleDetails.label}</div>
              </div>
              <button className="button ghost" onClick={signOut} type="button">
                Sign out
              </button>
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
              <Route
                path="/"
                element={
                  <ProtectedRoute allow={canAccessRoute(user?.role, "dashboard")}>
                    <Dashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/data"
                element={
                  <ProtectedRoute allow={canAccessRoute(user?.role, "data")}>
                    <DataManager />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/top-items"
                element={
                  <ProtectedRoute allow={canAccessRoute(user?.role, "top-items")}>
                    <TopItems />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/forecast"
                element={
                  <ProtectedRoute allow={canAccessRoute(user?.role, "forecast")}>
                    <Forecast />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/flows"
                element={
                  <ProtectedRoute allow={canAccessRoute(user?.role, "flows")}>
                    <FlowsMap />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/stockouts"
                element={
                  <ProtectedRoute allow={canAccessRoute(user?.role, "stockouts")}>
                    <Stockouts />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/inventory"
                element={
                  <ProtectedRoute allow={canAccessRoute(user?.role, "inventory")}>
                    <Inventory />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/suppliers"
                element={
                  <ProtectedRoute allow={canAccessRoute(user?.role, "suppliers")}>
                    <Suppliers />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/users"
                element={
                  <ProtectedRoute allow={canAccessRoute(user?.role, "users")}>
                    <UserManagement />
                  </ProtectedRoute>
                }
              />
              <Route path="/access-denied" element={<AccessDenied />} />
            </Routes>
          </div>
        </main>
      </div>
    </SkuContext.Provider>
  );
}

function AppShell() {
  const { user, loading } = useAuth();
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        path="/*"
        element={
          loading ? (
            <div className="authShell">
              <div className="authCard">
                <div className="cardTitle">Loading access control</div>
                <div className="notice">Preparing your session...</div>
              </div>
            </div>
          ) : user ? (
            <Layout />
          ) : (
            <Login />
          )
        }
      />
    </Routes>
  );
}

// app entry point
ReactDOM.createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <AuthProvider>
      <AppShell />
    </AuthProvider>
  </BrowserRouter>
);
