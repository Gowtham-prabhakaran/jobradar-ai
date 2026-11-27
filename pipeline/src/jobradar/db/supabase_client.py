"""Process-wide Supabase client using the service-role key (bypasses RLS; pipeline only)."""

from __future__ import annotations

from functools import lru_cache

from supabase import Client, create_client

from jobradar.config import get_settings


def new_supabase() -> Client:
    """A fresh client with its own connection pool (for use from a worker thread)."""
    settings = get_settings()
    return create_client(
        settings.supabase_url, settings.supabase_service_role_key.get_secret_value()
    )


@lru_cache(maxsize=1)
def get_supabase() -> Client:
    """The shared client. Do not use it from several threads at once: its HTTP/2 connection
    then fails with "Server disconnected" (measured: 5 of 300 concurrent updates)."""
    return new_supabase()
