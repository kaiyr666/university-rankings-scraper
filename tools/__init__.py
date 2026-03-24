"""
Tool registry: definitions (for OpenAI API) and dispatcher (for execution).
"""

from typing import Any

from tools.browser import (
    browser_evaluate,
    browser_navigate,
    browser_snapshot,
    browser_wait_for,
)
from tools.database import supabase_count, supabase_insert, supabase_select

# Tool definitions in OpenAI function-calling format
TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "browser_navigate",
            "description": (
                "Navigate the browser to a URL. "
                "Returns the final URL, page title, and HTTP status code."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "The URL to navigate to"},
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_snapshot",
            "description": (
                "Capture the current page's title, URL, and visible text content. "
                "Use this to inspect what the page contains after navigation."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_evaluate",
            "description": (
                "Execute a JavaScript arrow function on the current page and return the result. "
                "Useful for extracting data or calling fetch() against APIs. "
                "Example: '() => document.title' or "
                "'() => fetch(\"https://example.com/api\").then(r => r.json())'"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "function": {
                        "type": "string",
                        "description": "JavaScript arrow function string to evaluate on the page",
                    },
                },
                "required": ["function"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_wait_for",
            "description": "Wait for a specified number of seconds before continuing.",
            "parameters": {
                "type": "object",
                "properties": {
                    "time": {
                        "type": "number",
                        "description": "Number of seconds to wait",
                    },
                },
                "required": ["time"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "supabase_insert",
            "description": (
                "Insert (or upsert) a batch of records into a Supabase table. "
                "For the 'universities' table, each record must have: "
                "rank (int), name (str), country (str), city (str), score (float or null)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "table": {
                        "type": "string",
                        "description": "Supabase table name",
                    },
                    "records": {
                        "type": "array",
                        "description": "Array of record objects to insert",
                        "items": {"type": "object"},
                    },
                },
                "required": ["table", "records"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "supabase_select",
            "description": "Query rows from a Supabase table.",
            "parameters": {
                "type": "object",
                "properties": {
                    "table": {
                        "type": "string",
                        "description": "Supabase table name",
                    },
                    "columns": {
                        "type": "string",
                        "description": "Columns to select, e.g. '*' or 'rank,name'",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of rows to return",
                    },
                },
                "required": ["table"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "supabase_count",
            "description": "Return the total number of rows in a Supabase table.",
            "parameters": {
                "type": "object",
                "properties": {
                    "table": {
                        "type": "string",
                        "description": "Supabase table name",
                    },
                },
                "required": ["table"],
            },
        },
    },
]

_TOOL_MAP: dict[str, Any] = {
    "browser_navigate": browser_navigate,
    "browser_snapshot": browser_snapshot,
    "browser_evaluate": browser_evaluate,
    "browser_wait_for": browser_wait_for,
    "supabase_insert": supabase_insert,
    "supabase_select": supabase_select,
    "supabase_count": supabase_count,
}


def execute_tool(name: str, inputs: dict) -> dict:
    """Dispatch a tool call by name and return its result."""
    if name not in _TOOL_MAP:
        return {"error": f"Unknown tool: '{name}'"}
    try:
        return _TOOL_MAP[name](**inputs)
    except Exception as exc:
        return {"error": str(exc)}
