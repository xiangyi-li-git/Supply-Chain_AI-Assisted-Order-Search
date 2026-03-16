"""
Order Search Tool

Bridge between the parsed filters and the data source.
Controlled by USE_MOCK_DATA env var (default: true).
"""

import os
from data.order_schema import OrderFilters

_USE_MOCK = os.getenv("USE_MOCK_DATA", "true").strip().lower() != "false"

if _USE_MOCK:
    from data.mock_data import MOCK_SO_RECORDS
else:
    from services.order_api_client import fetch_orders


def _matches(record: dict, filters: OrderFilters) -> bool:
    """In-memory filter for mock data."""

    if filters.wo_ids and record.get("woId") not in filters.wo_ids:
        return False
    if filters.bo_ids and record.get("boId") not in filters.bo_ids:
        return False
    if filters.so_ids and record.get("soId") not in filters.so_ids:
        return False

    if filters.wo_status_list and record.get("woStatus") not in filters.wo_status_list:
        return False
    if filters.so_status_list and record.get("status") not in filters.so_status_list:
        return False
    if filters.wo_allocated_so_status_list and \
            record.get("woSoAllocatedStatus") not in filters.wo_allocated_so_status_list:
        return False
    if filters.plan_flag_list and record.get("planFlag") not in filters.plan_flag_list:
        return False
    if filters.wo_sources and record.get("woSource") not in filters.wo_sources:
        return False

    if filters.wo_config_list and record.get("woConfig") not in filters.wo_config_list:
        return False
    if filters.region and record.get("woRegion") != filters.region:
        return False
    if filters.wo_data_center and record.get("woDataCenter") != filters.wo_data_center:
        return False

    if filters.is_released is not None and record.get("isReleased") != filters.is_released:
        return False

    # Date range filter on soDeliveryDemandDate
    if filters.so_demand_date_start or filters.so_demand_date_end:
        demand_date = record.get("soDeliveryDemandDate", "")
        if filters.so_demand_date_start and demand_date < filters.so_demand_date_start:
            return False
        if filters.so_demand_date_end and demand_date > filters.so_demand_date_end:
            return False

    return True


def search_orders(filters: OrderFilters) -> list:
    """
    Execute order search with the given filters.
    Uses mock data or real API based on USE_MOCK_DATA env var.
    Returns a list of SO record dicts.
    """
    if _USE_MOCK:
        results = [r for r in MOCK_SO_RECORDS if _matches(r, filters)]
        # Respect page_size
        start = (filters.page_num - 1) * filters.page_size
        return results[start: start + filters.page_size]
    else:
        return fetch_orders(filters)
