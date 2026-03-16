# AI Assisted Order Search

A CLI tool that converts natural language queries into structured search filters and executes order searches against the `/ff/app/so/list` API.

## Design

### Problem

The order search UI has 15+ filter fields. Users must manually map business intent ("find unshipped GPU orders in SG") to the right combination of dropdowns and status codes. This is error-prone and slow, especially for cross-field queries.

### Solution

Use an LLM to translate a natural language query into a structured `OrderFilters` object, then execute the search. The AI handles the NL → filter mapping; the code handles everything else.

### Key Design Decisions

**Single-shot AI call, not a ReAct loop**
The pipeline is fixed: NL → JSON filters → API call → display results. There is no branching or tool-choice logic, so a ReAct agent loop adds unnecessary complexity. One structured output call is sufficient.

**OpenAI Structured Output (`response_format=OrderFilters`)**
Using `client.beta.chat.completions.parse()` with a Pydantic model as `response_format` guarantees the LLM response is valid, typed JSON. No output parsing, no validation boilerplate, no retry logic needed.

**`data/order_schema.py` as single source of truth**
`OrderFilters` (Pydantic model) and the status code dictionaries live in one file. The system prompt calls `get_schema_description()` at runtime to inject the current field definitions — schema and prompt are always in sync.

**`USE_MOCK_DATA` toggle**
`tools/search_tools.py` routes to in-memory mock data or the real API based on one env var. This lets the demo run without any API credentials and makes the tool testable offline.

**5-layer architecture**
Mirrors the standard pattern used in this project family:

```
Entry     cli.py                      argparse, ANSI output, user interaction
Agent     agent/core.py, prompts.py   LLM call, prompt engineering
Tools     tools/search_tools.py       Orchestration, mock/real routing
Services  services/order_api_client.py  HTTP client, pagination, auth headers
Data      data/order_schema.py        Pydantic models, status enums
          data/mock_data.py           Demo records
```

## Architecture

```
cli.py                          ← Entry point (argparse + ANSI output)
agent/core.py + prompts.py      ← AI query parser (OpenAI structured output)
tools/search_tools.py           ← Search orchestration (mock / real API toggle)
services/order_api_client.py    ← Real API HTTP client
data/order_schema.py            ← OrderFilters Pydantic model (source of truth)
data/mock_data.py               ← Demo data (7 SO records, 3 scenarios)
```

## Quick Start

### 1. Install dependencies

```bash
cd "AI_Assisted_Order_Search"
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and set your OpenAI API key:

```
OPENAI_API_KEY=your-openai-api-key-here
OPENAI_MODEL=gpt-4o-mini
USE_MOCK_DATA=true
```

### 3. Run

```bash
# Parse a query (shows extracted filters, no data fetch)
python cli.py "find SOs in CN with no SO issued"

# Parse + execute search against mock data
python cli.py "find SOs in CN with no SO issued" --execute

# Show extra SO fields in results
python cli.py "cancelled GPU orders in Singapore" -e --verbose

# Run all built-in demo queries
python cli.py --demo
```

## Usage

```
python cli.py "QUERY" [options]

Options:
  --execute, -e     Execute the search after parsing (default: parse only)
  --verbose, -v     Show extra SO fields per result row
  --demo            Run all demo queries with mock data
```

## Example Queries

| Query | What it finds |
|-------|---------------|
| `"find SOs in CN with no SO issued"` | CN orders where no SO has been created |
| `"cancelled GPU orders in Singapore"` | SG cancelled orders |
| `"WO20231010000003 not released"` | Specific WO, unreleased SOs |
| `"部分分配的计划内订单"` | Partially allocated planned orders |
| `"SOs due this month in CN region"` | CN orders with demand date in current month |
| `"unplanned orders pending allocation"` | Unplanned WOs awaiting allocation |

## Using the Real API

Set `USE_MOCK_DATA=false` in `.env` and fill in the API credentials:

```
USE_MOCK_DATA=false
ORDER_API_BASE_URL=http://your-api-host:port
ORDER_API_JWT_TOKEN=your-jwt-token
ORDER_API_COOKIE=user_token=...
ORDER_API_LOB_CODE=LOB004
ORDER_API_BPP_BU=BU01
```

Then run with `--execute`:

```bash
python cli.py "cancelled orders in Singapore last month" --execute
```

## Status Code Reference

| Field | Code | Meaning |
|-------|------|---------|
| WO Status | 1 | 待分配 (Pending allocation) |
| WO Status | 2 | 部分分配 (Partially allocated) |
| WO Status | 3 | 全部分配 (Fully allocated) |
| WO Status | 4 | 已完成 (Completed) |
| SO Status | 0 | 未下发 (Not issued) |
| SO Status | 1 | 未到货 (Not arrived) |
| SO Status | 2 | 部分到货 (Partially arrived) |
| SO Status | 3 | 全部到货 (Fully arrived) |
| SO Status | 10 | 取消 (Cancelled) |
| WO Allocated SO | -1/0 | 未开单 (No SO) |
| WO Allocated SO | 1 | 部分开单 (Partial SO) |
| WO Allocated SO | 2 | 全部开单 (All SO issued) |
