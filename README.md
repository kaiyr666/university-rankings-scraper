# University Rankings Scraper Agent

An AI agent that uses **GPT-4o-mini**, **Playwright**, and **Supabase** to scrape the [QS World University Rankings](https://www.topuniversities.com/world-university-rankings) and store all universities in a PostgreSQL  database.

AI agent that scrapes QS World University Rankings and loads ~1,500 university records into Postgres.
Built to practice agentic web scraping — letting an LLM find the site's API structure instead of hand-writing selectors — plus pagination and persistence.
Stack: Python, GPT-4o-mini, Playwright (MCP-style browser tools), Supabase/PostgreSQL.

*Study project from a self-directed AI-engineering period — grounding, not production.*

## How it works

The agent runs in two phases:

1. **Discovery** — GPT-4o-mini navigates to the rankings page using Playwright browser tools and extracts the internal node ID needed to call the data API.
2. **Ingestion** — Python drives a deterministic pagination loop, fetching all pages from the rankings API and upserting records into Supabase in batches of 100.

### Tool architecture

Tools mirror the MCP (Model Context Protocol) interface so the code maps directly to what MCP servers expose:

| Tool | Implementation | MCP equivalent |
|---|---|---|
| `browser_navigate` | Playwright | MCP Playwright |
| `browser_snapshot` | Playwright | MCP Playwright |
| `browser_evaluate` | Playwright | MCP Playwright |
| `browser_wait_for` | Playwright | MCP Playwright |
| `supabase_insert` | supabase-py | MCP Supabase |
| `supabase_select` | supabase-py | MCP Supabase |
| `supabase_count` | supabase-py | MCP Supabase |

## Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Install Playwright browser
python -m playwright install chromium

# 3. Configure credentials
cp .env.example .env
# Edit .env and fill in OPENAI_API_KEY and SUPABASE_KEY
```

## Supabase schema

Create the table in your Supabase project before running:

```sql
CREATE TABLE IF NOT EXISTS universities (
    id      SERIAL PRIMARY KEY,
    rank    INTEGER NOT NULL,
    name    TEXT NOT NULL,
    country TEXT,
    city    TEXT,
    score   NUMERIC(5,2),
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

## Run

```bash
python agent.py
```

Expected output: all **1503** QS 2025 ranked universities inserted into the `universities` table.
