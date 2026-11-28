"""Set (or reset) the dashboard password for ALLOWED_EMAIL.

Run it yourself in a terminal; the password is typed into a hidden prompt and sent straight to
Supabase's admin API (service-role key). It is never printed, logged or stored anywhere else.

Usage (from /pipeline):  uv run python scripts/set_owner_password.py
"""

from __future__ import annotations

import getpass
import sys

from jobradar.config import get_settings
from jobradar.db.supabase_client import get_supabase

MIN_LENGTH = 12


def main() -> int:
    email = (get_settings().allowed_email or "").strip().lower()
    if not email:
        print("Set ALLOWED_EMAIL in the repo-root .env first.", file=sys.stderr)
        return 1

    password = getpass.getpass(f"New dashboard password for {email} (min {MIN_LENGTH} chars): ")
    if len(password) < MIN_LENGTH:
        print(f"Too short: use at least {MIN_LENGTH} characters.", file=sys.stderr)
        return 1
    if getpass.getpass("Type it again: ") != password:
        print("The two entries don't match. Nothing was changed.", file=sys.stderr)
        return 1

    admin = get_supabase().auth.admin
    user = next(
        (u for u in admin.list_users(per_page=1000) if (u.email or "").lower() == email), None
    )
    if user:
        admin.update_user_by_id(user.id, {"password": password})
        print(f"Password updated for {email}. Sign in at /login.")
    else:
        admin.create_user({"email": email, "password": password, "email_confirm": True})
        print(f"Created the dashboard account for {email}. Sign in at /login.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
