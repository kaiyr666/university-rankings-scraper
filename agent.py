"""
University Rankings Scraper Agent
Uses OpenAI GPT-4o-mini with Playwright (browser) and Supabase (database) tools
to scrape topuniversities.com and store rankings in Supabase.

Architecture:
  - The LLM handles the discovery phase (find the node ID from the page).
  - Python drives the pagination loop deterministically so the LLM cannot
    stop early and skip records.
"""

import json
import os
import re

from dotenv import load_dotenv
from openai import OpenAI

from tools import TOOL_DEFINITIONS, execute_tool

load_dotenv()

client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

# ── Phase 1: discovery ─────────────────────────────────────────────

DISCOVERY_SYSTEM = """You are a web scraping assistant. Your only job right now is to:
1. Navigate to https://www.topuniversities.com/world-university-rankings/2025
2. Extract the rankings node ID from the page by evaluating:
   () => JSON.parse(document.querySelector('[data-drupal-selector="drupal-settings-json"]').textContent).path.currentPath
   This returns something like "node/3990755".
3. Reply with ONLY the node ID number (e.g. 3990755). Nothing else.
"""


def discover_node_id() -> str:
    """Use the LLM to navigate the page and return the rankings node ID."""
    messages = [
        {"role": "system", "content": DISCOVERY_SYSTEM},
        {"role": "user", "content": "Find the rankings node ID."},
    ]

    for _ in range(10):
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            tools=TOOL_DEFINITIONS,
            tool_choice="auto",
        )
        message = response.choices[0].message

        if not message.tool_calls:
            # LLM replied with text — extract the node ID
            node_id = re.search(r"\d{5,}", message.content or "")
            if node_id:
                return node_id.group()
            raise RuntimeError(f"Could not parse node ID from: {message.content}")

        messages.append(message)
        for tc in message.tool_calls:
            result = execute_tool(tc.function.name, json.loads(tc.function.arguments))
            messages.append(
                {"role": "tool", "tool_call_id": tc.id, "content": json.dumps(result)}
            )

    raise RuntimeError("Discovery phase exceeded iteration limit.")


# ── Phase 2: fetch one page via browser_evaluate ─────────────────────────

def fetch_page(node_id: str, page: int, items_per_page: int = 100) -> dict:
    url = (
        f"https://www.topuniversities.com/rankings/endpoint"
        f"?nid={node_id}&type=indicator&page={page}"
        f"&items_per_page={items_per_page}&tab=indicators"
        f"&region=&countries=&cities=&search=&star=0&min_score=&max_score="
    )
    result = execute_tool(
        "browser_evaluate",
        {"function": f"() => fetch('{url}').then(r => r.json())"},
    )
    if "error" in result:
        raise RuntimeError(f"API fetch failed on page {page}: {result['error']}")
    return result["result"]


# ── Phase 3: transform raw API nodes into DB records ─────────────────────

def _parse_rank(raw: str) -> int:
    digits = re.sub(r"[^\d]", "", str(raw))
    return int(digits) if digits else 9999


def _parse_score(raw: str) -> float | None:
    try:
        return float(raw) if raw not in ("", None) else None
    except (ValueError, TypeError):
        return None


def nodes_to_records(score_nodes: list[dict]) -> list[dict]:
    return [
        {
            "rank": _parse_rank(node.get("rank", "")),
            "name": node.get("title", ""),
            "country": node.get("country", ""),
            "city": node.get("city", ""),
            "score": _parse_score(node.get("overall_score", "")),
        }
        for node in score_nodes
    ]


# ── Main ──────────────────────────────────────────────────────────

def run_agent() -> None:
    print("University Rankings Scraper Agent (GPT-4o-mini)")
    print("=" * 60)

    # Phase 1 — discover node ID with the LLM
    print("\n[Phase 1] Discovering rankings node ID...")
    node_id = discover_node_id()
    print(f"  Node ID: {node_id}")

    # Phase 2 — fetch page 0 to learn total_pages
    print("\n[Phase 2] Fetching page 0 to get total page count...")
    first_page = fetch_page(node_id, page=0)
    total_records = first_page["total_record"]
    total_pages = first_page["total_pages"]
    print(f"  Total universities: {total_records} across {total_pages} pages")

    # Phase 3 — paginate and insert all records
    print("\n[Phase 3] Fetching all pages and inserting into Supabase...")
    inserted_total = 0

    # Insert page 0 (already fetched)
    records = nodes_to_records(first_page["score_nodes"])
    result = execute_tool("supabase_insert", {"table": "universities", "records": records})
    inserted_total += result.get("inserted", 0)
    print(f"  Page  0/{total_pages - 1} -> inserted {result.get('inserted', 0)} rows (total: {inserted_total})")

    # Fetch and insert remaining pages
    for page in range(1, total_pages):
        data = fetch_page(node_id, page=page)
        records = nodes_to_records(data["score_nodes"])
        if not records:
            continue
        result = execute_tool("supabase_insert", {"table": "universities", "records": records})
        inserted_total += result.get("inserted", 0)
        print(f"  Page {page:2d}/{total_pages - 1} -> inserted {result.get('inserted', 0)} rows (total: {inserted_total})")

    # Phase 4 — verify
    print("\n[Phase 4] Verifying row count in Supabase...")
    count_result = execute_tool("supabase_count", {"table": "universities"})
    db_count = count_result.get("count", 0)
    print(f"  Expected : {total_records}")
    print(f"  In DB    : {db_count}")

    if db_count >= total_records:
        print("\nAll university rankings successfully stored.")
    else:
        print(f"\nWARNING: {total_records - db_count} records missing. Re-run to retry.")


if __name__ == "__main__":
    run_agent()
