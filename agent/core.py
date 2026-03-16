"""
Order Search AI Query Parser.

Converts natural language queries into structured OrderFilters
using OpenAI's structured output (single-shot, no agent loop).
"""

import os
from dotenv import load_dotenv
from openai import OpenAI

from data.order_schema import OrderFilters
from agent.prompts import SYSTEM_PROMPT

load_dotenv()

_client = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    return _client


def parse_query(nl_query: str) -> OrderFilters:
    """
    Parse a natural language query into structured OrderFilters.

    Uses OpenAI's structured output (beta.chat.completions.parse) to
    guarantee valid JSON matching the OrderFilters Pydantic schema.
    Single-shot call — no agent loop needed.
    """
    client = _get_client()
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    response = client.beta.chat.completions.parse(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f'Parse this order search query: "{nl_query}"'},
        ],
        response_format=OrderFilters,
    )

    return response.choices[0].message.parsed
