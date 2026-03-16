# AI Assisted Order Search

A CLI tool that converts natural language queries into structured search filters and executes order searches against the `/ff/app/so/list` API.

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
