import React, { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../AuthContext.jsx";
import { getRoleDetails } from "../utils/roles.js";

export default function Login() {
  const { users, signIn, loading } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const defaultProfiles = useMemo(
    () =>
      users.map((profile) => ({
        email: profile.email,
        role: getRoleDetails(profile.role).label,
      })),
    [users]
  );

  const handleSignIn = async (event) => {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    const result = await signIn(email, password);
    setSubmitting(false);
    if (!result.ok) {
      setError(result.error);
      return;
    }
    navigate("/");
  };

  return (
    <div className="authShell">
      <div className="authCard">
        <div className="authHeader">
          <div className="brandMark">SC</div>
          <div>
            <div className="authTitle">SupplyChain Control Tower</div>
            <div className="authSubtitle">Sign in to continue</div>
          </div>
        </div>

        <div className="authGrid">
          <div className="authPanel">
            <div className="panelTitle">Sign in</div>
            <form className="form" onSubmit={handleSignIn}>
              <div className="formRow">
                <label className="formLabel" htmlFor="email">
                  Email
                </label>
                <input
                  id="email"
                  className="input"
                  type="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="you@supplychain.io"
                  autoComplete="username"
                  required
                  disabled={loading}
                />
              </div>
              <div className="formRow">
                <label className="formLabel" htmlFor="password">
                  Password
                </label>
                <input
                  id="password"
                  className="input"
                  type="password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="Enter your password"
                  autoComplete="current-password"
                  required
                  disabled={loading}
                />
              </div>
              {error ? <div className="err">{error}</div> : null}
              <button className="button" type="submit" disabled={loading || submitting}>
                {submitting ? "Signing in..." : "Sign in"}
              </button>
            </form>
          </div>

          <div className="authPanel">
            <div className="panelTitle">Demo access</div>
            <div className="notice">
              Use any demo account below. Default password: <b>SupplyChain2024!</b>
            </div>
            <div className="profileList" style={{ marginTop: 12 }}>
              {defaultProfiles.map((profile) => (
                <div className="summaryCard" key={profile.email}>
                  <div className="summaryLabel">{profile.role}</div>
                  <div className="summaryValue">{profile.email}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
