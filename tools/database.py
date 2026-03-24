"""
Database tools implemented with supabase-py.
Tool names and signatures mirror the MCP Supabase server interface.
"""

import os
from typing import Any

from supabase import Client, create_client

_client: Client | None = None


def _get_client() -> Client:
    global _client
    if _client is None:
        url = os.environ["SUPABASE_URL"]
        key = os.environ["SUPABASE_KEY"]
        _client = create_client(url, key)
    return _client


def supabase_insert(table: str, records: list[dict]) -> dict[str, Any]:
    """
    Insert a batch of records into a Supabase table.
    Uses upsert to safely re-run without duplicate errors.
    """
    if not records:
        return {"inserted": 0, "success": True}

    client = _get_client()
    try:
        result = client.table(table).upsert(records).execute()
        return {"inserted": len(result.data), "success": True}
    except Exception as exc:
        return {"error": str(exc), "success": False}


def supabase_select(table: str, columns: str = "*", limit: int = 10) -> dict[str, Any]:
    """
    Query records from a Supabase table.
    columns: comma-separated column names or '*'
    limit: max rows to return
    """
    client = _get_client()
    try:
        result = client.table(table).select(columns).limit(limit).execute()
        return {"rows": result.data, "count": len(result.data)}
    except Exception as exc:
        return {"error": str(exc)}


def supabase_count(table: str) -> dict[str, Any]:
    """Return the total row count of a Supabase table."""
    client = _get_client()
    try:
        result = client.table(table).select("id", count="exact").execute()
        return {"count": result.count}
    except Exception as exc:
        return {"error": str(exc)}
