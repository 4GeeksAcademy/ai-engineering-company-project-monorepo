"""Provision the backend service account the incidents-inventory-mcp
server authenticates as (docs/designs/mcp-server.md §1.1, O-7).

Role: `user` (the lowest role — every endpoint this server's tools call
only requires `require_any_user`; it never needs `staff`). Uses the real
users service layer, exactly like seed_users.py, so the password is
hashed the same way POST /api/v1/users would hash it — never a
hand-written TinyDB row.

Credentials are read from the environment, never hardcoded here and
never printed: set MCP_BACKEND_SERVICE_EMAIL/MCP_BACKEND_SERVICE_PASSWORD
before running this (see mcps/incidents-inventory-mcp/.env.example).

Usage:
    MCP_BACKEND_SERVICE_EMAIL=... MCP_BACKEND_SERVICE_PASSWORD=... \\
        .venv/bin/python seed_mcp_service_account.py
"""

from __future__ import annotations

import os
import sys

from app.models.user import UserCreate, UserRole
from app.services import users as users_service


def main() -> None:
    email = os.environ.get("MCP_BACKEND_SERVICE_EMAIL")
    password = os.environ.get("MCP_BACKEND_SERVICE_PASSWORD")
    if not email or not password:
        print(
            "Set MCP_BACKEND_SERVICE_EMAIL and MCP_BACKEND_SERVICE_PASSWORD "
            "before running this script.",
            file=sys.stderr,
        )
        sys.exit(1)

    try:
        user = users_service.create_user(
            UserCreate(email=email, password=password, role=UserRole.USER, name="MCP service account")
        )
    except ValueError:
        print(f"Service account '{email}' already exists — nothing to do.")
        return

    # Never print the password; id/email/role are not secrets.
    print(f"Provisioned MCP backend service account: id={user['id']} email={user['email']} role={user['role']}")


if __name__ == "__main__":
    main()
