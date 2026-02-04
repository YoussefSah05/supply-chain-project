from __future__ import annotations

from pathlib import Path


def test_frontend_auth_uses_session_storage_and_password():
    auth_file = Path(__file__).resolve().parents[1] / "src" / "webapp" / "frontend" / "src" / "AuthContext.jsx"
    content = auth_file.read_text(encoding="utf-8")

    assert "sessionStorage" in content
    assert 'DEFAULT_PASSWORD = "supplychain2026"' in content
