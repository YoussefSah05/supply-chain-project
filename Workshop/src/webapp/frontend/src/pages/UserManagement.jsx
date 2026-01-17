import React, { useMemo, useState } from "react";
import { useAuth } from "../AuthContext.jsx";
import { ROLE_DETAILS, ROLE_OPTIONS, getRoleDetails } from "../utils/roles.js";

const emptyForm = {
  name: "",
  email: "",
  role: "employee",
  password: "",
  confirmPassword: "",
};

export default function UserManagement() {
  const { users, addUser, updateUser, removeUser, user } = useAuth();
  const [form, setForm] = useState(emptyForm);
  const [editingId, setEditingId] = useState(null);
  const [error, setError] = useState("");

  const sortedUsers = useMemo(() => {
    return [...users].sort((a, b) => a.name.localeCompare(b.name));
  }, [users]);

  const handleChange = (field, value) => {
    setForm((prev) => ({ ...prev, [field]: value }));
  };

  const startEdit = (profile) => {
    setEditingId(profile.id);
    setForm({
      name: profile.name,
      email: profile.email,
      role: profile.role,
      password: "",
      confirmPassword: "",
    });
    setError("");
  };

  const cancelEdit = () => {
    setEditingId(null);
    setForm(emptyForm);
    setError("");
  };

  const submit = async (event) => {
    event.preventDefault();
    if (!form.name.trim() || !form.email.trim()) return;
    setError("");

    const passwordRequired = !editingId;
    if (passwordRequired && !form.password) {
      setError("Password is required for new users.");
      return;
    }

    if (form.password || form.confirmPassword) {
      if (form.password.length < 10) {
        setError("Passwords must be at least 10 characters long.");
        return;
      }
      if (form.password !== form.confirmPassword) {
        setError("Passwords do not match.");
        return;
      }
    }

    if (editingId) {
      await updateUser(editingId, {
        name: form.name.trim(),
        email: form.email.trim(),
        role: form.role,
        password: form.password || undefined,
      });
      cancelEdit();
      return;
    }

    await addUser({
      name: form.name.trim(),
      email: form.email.trim(),
      role: form.role,
      password: form.password,
    });
    setForm(emptyForm);
  };

  return (
    <>
      <div className="headerRow">
        <div>
          <div className="eyebrow">Administration</div>
          <h2 className="pageTitle">User Management</h2>
          <div className="pill">Provision roles and monitor access</div>
        </div>
      </div>

      <div className="grid" style={{ marginTop: 16 }}>
        <div className="card">
          <div className="cardTitle">Create or update users</div>
          <form className="form" onSubmit={submit}>
            <div className="formRow">
              <label className="formLabel">Full name</label>
              <input
                className="input"
                value={form.name}
                onChange={(e) => handleChange("name", e.target.value)}
                placeholder="e.g. Jordan Lee"
              />
            </div>
            <div className="formRow">
              <label className="formLabel">Email</label>
              <input
                className="input"
                value={form.email}
                onChange={(e) => handleChange("email", e.target.value)}
                placeholder="e.g. jordan@supplychain.io"
              />
            </div>
            <div className="formRow">
              <label className="formLabel">Role</label>
              <select
                className="select"
                value={form.role}
                onChange={(e) => handleChange("role", e.target.value)}
              >
                {ROLE_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
            <div className="formRow">
              <label className="formLabel">
                {editingId ? "Reset password (optional)" : "Password"}
              </label>
              <input
                className="input"
                type="password"
                value={form.password}
                onChange={(e) => handleChange("password", e.target.value)}
                placeholder={editingId ? "Enter new password" : "Minimum 10 characters"}
                autoComplete="new-password"
              />
            </div>
            <div className="formRow">
              <label className="formLabel">Confirm password</label>
              <input
                className="input"
                type="password"
                value={form.confirmPassword}
                onChange={(e) => handleChange("confirmPassword", e.target.value)}
                placeholder="Re-enter password"
                autoComplete="new-password"
              />
            </div>
            {error ? <div className="err">{error}</div> : null}
            <div className="formActions">
              <button className="button" type="submit">
                {editingId ? "Save changes" : "Add user"}
              </button>
              {editingId ? (
                <button className="button secondary" type="button" onClick={cancelEdit}>
                  Cancel
                </button>
              ) : null}
            </div>
          </form>
        </div>

        <div className="card">
          <div className="cardTitle">Role guide</div>
          <div className="roleGuide">
            {Object.entries(ROLE_DETAILS).map(([key, details]) => (
              <div className="roleGuideItem" key={key}>
                <div>
                  <div className="roleGuideTitle">{details.label}</div>
                  <div className="roleGuideDesc">{details.description}</div>
                </div>
                <span className="pill subtle">{details.accessLevel}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="card" style={{ marginTop: 16 }}>
        <div className="cardTitle">Active users</div>
        <div className="table">
          <div className="tableRow tableHeader">
            <div>Name</div>
            <div>Email</div>
            <div>Role</div>
            <div>Actions</div>
          </div>
          {sortedUsers.map((profile) => {
            const details = getRoleDetails(profile.role);
            return (
              <div className="tableRow" key={profile.id}>
                <div>{profile.name}</div>
                <div className="muted">{profile.email}</div>
                <div>
                  <span className="pill subtle">{details.label}</span>
                </div>
                <div className="row">
                  <button
                    className="button secondary"
                    type="button"
                    onClick={() => startEdit(profile)}
                  >
                    Edit
                  </button>
                  <button
                    className="button ghost"
                    type="button"
                    onClick={() => removeUser(profile.id)}
                    disabled={profile.id === user?.id}
                    title={profile.id === user?.id ? "Cannot remove yourself" : "Remove user"}
                  >
                    Remove
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </>
  );
}
