"""
Order API HTTP Client

Wraps the /ff/app/so/list endpoint.

Configuration (via .env):
  ORDER_API_BASE_URL    Base URL,         e.g. http://127.0.0.1:9999
  ORDER_API_JWT_TOKEN   x-jwt-token header
  ORDER_API_COOKIE      browser Cookie header (user_token=...)
  ORDER_API_LOB_CODE    x-lob-code,       e.g. LOB004
  ORDER_API_BPP_BU      X-Bpp-Bu,         e.g. BU01
  ORDER_API_LOCALE      x-locale          (default: zh)
  ORDER_API_COUNTRY     x-country         (default: CN)
  ORDER_API_TIMEZONE    time-zone         (default: -7)
  ORDER_API_TIMEOUT     seconds           (default: 30)
  ORDER_API_PAGE_SIZE   page size         (default: 20)
"""

import os
import sys
from typing import Any

import requests
from data.order_schema import OrderFilters


# ── Configuration ─────────────────────────────────────────────────────────────

def _cfg(key: str, default: str = "") -> str:
    return os.getenv(key, default).strip()


BASE_URL   = _cfg("ORDER_API_BASE_URL", "http://127.0.0.1:9999")
JWT_TOKEN  = _cfg("ORDER_API_JWT_TOKEN")
COOKIE     = _cfg("ORDER_API_COOKIE")
LOB_CODE   = _cfg("ORDER_API_LOB_CODE", "LOB004")
BPP_BU     = _cfg("ORDER_API_BPP_BU", "BU01")
LOCALE     = _cfg("ORDER_API_LOCALE", "zh")
COUNTRY    = _cfg("ORDER_API_COUNTRY", "CN")
TIMEZONE   = _cfg("ORDER_API_TIMEZONE", "-7")
TIMEOUT    = int(_cfg("ORDER_API_TIMEOUT", "30"))
PAGE_SIZE  = int(_cfg("ORDER_API_PAGE_SIZE", "20"))

PATH_SO_LIST = _cfg("ORDER_API_PATH_SO_LIST", "/ff/app/so/list")


# ── Helpers ───────────────────────────────────────────────────────────────────

def _headers() -> dict:
    h = {
        "Accept": "application/json, text/plain, */*",
        "Content-Type": "application/json",
        "x-jwt-token": JWT_TOKEN,
        "x-lob-code": LOB_CODE,
        "x-locale": LOCALE,
        "x-country": COUNTRY,
        "time-zone": TIMEZONE,
        "X-Bpp-Bu": BPP_BU,
    }
    if COOKIE:
        h["Cookie"] = COOKIE
    return h


def _post(path: str, body: dict) -> Any:
    """POST to BASE_URL+path. Validates success envelope, returns data."""
    url = BASE_URL.rstrip("/") + path
    try:
        resp = requests.post(url, json=body, headers=_headers(), timeout=TIMEOUT)
        resp.raise_for_status()
    except requests.exceptions.ConnectionError as e:
        raise RuntimeError(f"Cannot connect to {BASE_URL}. Is the service running? {e}")
    except requests.exceptions.Timeout:
        raise RuntimeError(f"Request to {url} timed out ({TIMEOUT}s).")
    except requests.exceptions.HTTPError as e:
        raise RuntimeError(f"HTTP {resp.status_code} from {url}: {resp.text[:300]}")

    payload = resp.json()
    if not payload.get("success") or payload.get("code") != 0:
        msg = payload.get("message") or payload.get("error") or str(payload)
        raise RuntimeError(f"API error (code={payload.get('code')}): {msg}")

    return payload.get("data")


# ── Filter → API Payload ──────────────────────────────────────────────────────

def _build_payload(filters: OrderFilters, page: int) -> dict:
    """Convert OrderFilters into the /ff/app/so/list request body."""
    data: dict = {
        "soIdList":               filters.so_ids or [],
        "boIdList":               filters.bo_ids or [],
        "woIdList":               filters.wo_ids or [],
        "woSources":              filters.wo_sources or [],
        "planFlagList":           filters.plan_flag_list or [],
        "woConfigList":           filters.wo_config_list or [],
        "woAllocatedSoStatusList": filters.wo_allocated_so_status_list or [],
        "soStatusList":           filters.so_status_list or [],
        "woStatusList":           filters.wo_status_list or [],
    }

    if filters.region:
        data["woRegion"] = filters.region

    if filters.wo_data_center:
        data["woDataCenterList"] = [filters.wo_data_center]

    if filters.is_released is not None:
        data["isReleased"] = filters.is_released

    if filters.so_demand_date_start:
        data["soDeliveryDemandDateStart"] = filters.so_demand_date_start

    if filters.so_demand_date_end:
        data["soDeliveryDemandDateEnd"] = filters.so_demand_date_end

    return {
        "pageNum": page,
        "pageSize": PAGE_SIZE,
        "data": data,
    }


# ── Public API ────────────────────────────────────────────────────────────────

def fetch_orders(filters: OrderFilters) -> list:
    """
    Call /ff/app/so/list with the given filters.
    Auto-paginates until all records are fetched.
    Returns a flat list of SO records.
    """
    records = []
    page = 1

    while True:
        body = _build_payload(filters, page)
        data = _post(PATH_SO_LIST, body)

        page_records = data.get("records") or []
        records.extend(page_records)

        has_more = data.get("hasMore", False)
        total = data.get("total", 0)
        if not has_more or len(records) >= total:
            break
        page += 1

    return records
