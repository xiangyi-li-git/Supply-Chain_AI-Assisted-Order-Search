"""
Order Schema — Source of Truth

Defines all searchable fields, their API request keys, enum values,
and natural language descriptions. Dynamically injected into the AI prompt.

UI Filter → API Field mapping (from /ff/app/so/list):
  WO ID          → woIdList
  BO ID          → boIdList
  SO ID          → soIdList
  国家            → woRegion
  BO类型          → boTypeList
  计划标识         → planFlagList
  业务线          → woSources
  WO套餐          → woConfigList
  WO套餐状态       → woConfigStatusList
  WO机房          → woDataCenterList
  WO交付状态       → woStatusList
  是否下发         → isReleased
  SO状态          → soStatusList
  WO已开SO状态     → woAllocatedSoStatusList
  SO要求到货日期    → soDeliveryDemandDateStart / soDeliveryDemandDateEnd
"""

from typing import Optional, List
from pydantic import BaseModel


# ── Status Enumerations ──────────────────────────────────────────────────────

WO_STATUS = {
    -1: "审批中",
     0: "审批中",
     1: "待分配",
     2: "部分分配",
     3: "全部分配",
     4: "已完成",
}

SO_STATUS = {
    -1: "审批中",
     0: "未下发",
     1: "未到货",
     2: "部分到货",
     3: "全部到货",
    10: "取消",
}

WO_SO_ALLOCATED_STATUS = {
    -1: "未开单",
     0: "未开单",
     1: "部分开单",
     2: "全部开单",
     3: "全部下发",
}

PLAN_FLAG = {
    -1: "--（未标记）",
     0: "计划外",
     1: "计划内",
}

WO_SOURCE = {
    1: "资源预算单",
    2: "临时需求单",
    3: "内部需求单",
}

REGION = {
    "CN": "中国区",
    "SG": "新加坡/东南亚",
    "US": "美国",
    "EU": "欧洲",
}


# ── Filter Model (Pydantic — used for structured AI output) ──────────────────

class OrderFilters(BaseModel):
    """
    Parsed filters from a natural language query.
    All fields are optional — only include what the user explicitly mentioned.
    """

    # ID filters (multi-value)
    wo_ids: Optional[List[str]] = None          # API: woIdList
    bo_ids: Optional[List[str]] = None          # API: boIdList
    so_ids: Optional[List[str]] = None          # API: soIdList

    # Status filters (integer codes, multi-select)
    wo_status_list: Optional[List[int]] = None              # API: woStatusList
    so_status_list: Optional[List[int]] = None              # API: soStatusList
    wo_allocated_so_status_list: Optional[List[int]] = None # API: woAllocatedSoStatusList
    plan_flag_list: Optional[List[int]] = None              # API: planFlagList
    wo_sources: Optional[List[int]] = None                  # API: woSources

    # String filters
    wo_config_list: Optional[List[str]] = None  # API: woConfigList  (WO套餐)
    region: Optional[str] = None                # API: woRegion
    wo_data_center: Optional[str] = None        # API: woDataCenter  (WO机房)

    # Boolean
    is_released: Optional[bool] = None          # API: isReleased    (是否下发)

    # Date range (format: YYYY/MM/DD)
    so_demand_date_start: Optional[str] = None  # API: soDeliveryDemandDateStart
    so_demand_date_end: Optional[str] = None    # API: soDeliveryDemandDateEnd

    # Pagination
    page_num: int = 1
    page_size: int = 20


# ── Human-readable description injected into the prompt ─────────────────────

def get_schema_description() -> str:
    """Build a readable field reference for the AI prompt."""
    return f"""
## Searchable Fields

### ID Fields  (accepts multiple values, comma/space/semicolon separated)
- wo_ids        : Work Order IDs           e.g. ["WO20231010000003"]
- bo_ids        : Business Order IDs       e.g. ["BO202300001"]
- so_ids        : Supply Order IDs         e.g. ["SO2025072600015"]

### Status Fields  (use integer codes listed below)
- wo_status_list              : WO状态          {WO_STATUS}
- so_status_list              : SO状态          {SO_STATUS}
- wo_allocated_so_status_list : WO已开SO状态    {WO_SO_ALLOCATED_STATUS}
- plan_flag_list              : 计划标识         {PLAN_FLAG}
- wo_sources                  : 业务来源/业务线  {WO_SOURCE}

### Config & Location
- wo_config_list : WO套餐  (e.g. ["Server", "GPU-H100"])
- region         : 国家/地区 {REGION}
- wo_data_center : WO机房   (e.g. "lfrz", "sg-main", "hz-main", "bjsy")

### Boolean
- is_released : 是否下发   true=已下发 / false=未下发

### Date Range  (format: YYYY/MM/DD)
- so_demand_date_start : SO要求到货日期 开始
- so_demand_date_end   : SO要求到货日期 结束
""".strip()
