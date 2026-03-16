# Design & Architecture

## System Flow

```
User Input (CLI)
      │
      ▼
┌─────────────────────────────────────────────────────────┐
│  cli.py                                                  │
│  python cli.py "find unshipped GPU orders in SG" -e     │
│                                                          │
│  1. argparse: parse flags (--execute, --verbose, --demo) │
│  2. call run_search(query, execute=True)                 │
└─────────────────────┬───────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────┐
│  agent/core.py   parse_query(nl_query)                  │
│                                                          │
│  1. load OPENAI_API_KEY from env                        │
│  2. call OpenAI API with structured output              │
│     · system prompt  ← agent/prompts.py                 │
│     · response_format=OrderFilters                      │
│       (guarantees valid typed JSON, no parsing needed)  │
│  3. return OrderFilters (Pydantic object)               │
└──────────┬──────────────────────────────────────────────┘
           │  reads schema from
           ▼
┌──────────────────────────────────────────────────────────┐
│  agent/prompts.py   SYSTEM_PROMPT                        │
│                                                          │
│  · injected at runtime with today's date                 │
│  · calls get_schema_description() to embed field names,  │
│    status codes, enums — always in sync with schema      │
└──────────┬───────────────────────────────────────────────┘
           │  get_schema_description()
           ▼
┌──────────────────────────────────────────────────────────┐
│  data/order_schema.py   (source of truth)                │
│                                                          │
│  · OrderFilters — Pydantic model                         │
│    all filter fields with types (List[str], List[int]…)  │
│  · Status code dicts: WO_STATUS, SO_STATUS,              │
│    WO_SO_ALLOCATED_STATUS, PLAN_FLAG, WO_SOURCE, REGION  │
│  · get_schema_description() → str injected into prompt   │
└──────────────────────────────────────────────────────────┘

Back in cli.py — filters extracted, now execute search:

           │  OrderFilters object
           ▼
┌──────────────────────────────────────────────────────────┐
│  tools/search_tools.py   search_orders(filters)          │
│                                                          │
│  USE_MOCK_DATA=true  ──────────────────────┐             │
│                                            ▼             │
│                               data/mock_data.py          │
│                               · 7 in-memory SO records   │
│                               · _matches(record, filters)│
│                                 applies all filter types  │
│                                 in Python                 │
│                                            │             │
│  USE_MOCK_DATA=false                       │             │
│       │                                    │             │
│       ▼                                    │             │
│  services/order_api_client.py              │             │
│  · _build_payload(filters) → camelCase API body          │
│  · _headers() → JWT + Cookie from env                   │
│  · POST /ff/app/so/list (auto-paginated)                 │
│  · returns raw SO list                                   │
│       │                                    │             │
└───────┴────────────────────────────────────┴─────────────┘
                      │ List[dict] results
                      ▼
┌─────────────────────────────────────────────────────────┐
│  cli.py   (back to entry point)                         │
│                                                          │
│  · print_results(results, verbose)                       │
│  · render table with ANSI colors                        │
│  · if no results → print "No orders found"              │
└─────────────────────────────────────────────────────────┘
```

## LLM Call Location

**One call, one place: `agent/core.py : parse_query()`**

```python
# agent/core.py
response = client.beta.chat.completions.parse(
    model="gpt-4o-mini",
    messages=[
        {"role": "system", "content": SYSTEM_PROMPT},   # from agent/prompts.py
        {"role": "user",   "content": nl_query},
    ],
    response_format=OrderFilters,                        # from data/order_schema.py
)
filters = response.choices[0].message.parsed            # → typed OrderFilters object
```

The LLM is only responsible for **NL → structured filters**. All data fetching, pagination, and display happen in plain Python outside the LLM.

## File Map

```
AI_Assisted_Order_Search/
│
├── cli.py                        ENTRY — user runs this
│
├── agent/
│   ├── core.py                   LLM CALL — single OpenAI structured output call
│   └── prompts.py                PROMPT — system prompt + schema injection
│
├── tools/
│   └── search_tools.py           ROUTER — mock vs real API switch
│
├── services/
│   └── order_api_client.py       HTTP — real API client, auth headers, pagination
│
├── data/
│   ├── order_schema.py           SCHEMA — OrderFilters model + all status enums
│   └── mock_data.py              MOCK — 7 demo SO records, in-memory filter logic
│
├── .env                          secrets (gitignored)
├── .env.example                  template for env setup
├── requirements.txt
├── README.md                     quick start + usage
└── DESIGN.md                     ← this file
```

## Data Flow Summary

```
"find unshipped GPU orders in SG"
          │
          │  [agent/core.py]  1 LLM call
          ▼
OrderFilters(
  region="SG",
  so_status_list=[0],       # 未下发
  wo_config_list=["GPU"]
)
          │
          │  [tools/search_tools.py]  route by USE_MOCK_DATA
          ▼
  mock: filter 7 records in memory   OR   real: POST /ff/app/so/list
          │
          ▼
[
  { soId: "SO001", woId: "WO20250115000001", status: 0, region: "SG", ... },
  ...
]
          │
          │  [cli.py]  render table
          ▼
┌─────────┬──────────────────────┬────────┬────────┐
│ SO ID   │ WO ID                │ Status │ Region │
├─────────┼──────────────────────┼────────┼────────┤
│ SO001   │ WO20250115000001     │ 未下发  │ SG     │
└─────────┴──────────────────────┴────────┴────────┘
```

## Why Single-Shot, Not ReAct Loop

| | Single-shot (this project) | ReAct loop (e.g. Order_Troubleshooting_demo) |
|---|---|---|
| Pipeline | Fixed: NL → filters → API | Dynamic: AI decides next tool call |
| LLM calls | 1 | Multiple (until task complete) |
| Use when | Input → structured output | Multi-step reasoning, branching logic |
| Example query | "find cancelled SG orders" | "why is WO123 stuck? check BO, WO, SO" |
