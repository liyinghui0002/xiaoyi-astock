"""外部数据/模型/研究/时间来源登记表。

登记不等于接通：status 明确区分已实测、受限可用、待接入和待实测。
业务单元可按需读取本表，但本表不参与策略评分或运行门禁。
"""
from __future__ import annotations

SOURCE_CATALOG = (
    {"id": "sina_market", "category": "market", "name": "新浪行情/板块/公告",
     "status": "verified_in_repo", "used_by": ["U10", "U14"],
     "capabilities": ["snapshot", "kline", "market_rank", "boards", "bulletins"],
     "limitations": ["部分接口为非正式公开接口，字段与可用性可能变化"]},
    {"id": "tencent_minute", "category": "market", "name": "腾讯分时行情",
     "status": "verified_in_repo", "used_by": ["U13", "U14"],
     "capabilities": ["minute_ticks"], "limitations": ["接口字段需持续监测"]},
    {"id": "eastmoney_lhb", "category": "capital", "name": "东方财富龙虎榜",
     "status": "verified_limited", "used_by": ["U13"],
     "capabilities": ["daily_lhb"], "limitations": ["只覆盖公开上榜样本，不代表全市场主力资金"]},
    {"id": "sina_moneyflow_rank", "category": "capital", "name": "新浪资金流排行",
     "status": "verified_limited", "used_by": ["U13"],
     "capabilities": ["moneyflow_rank"], "limitations": ["分层口径未公开，部分样本净额为0"]},
    {"id": "eastmoney_research", "category": "research", "name": "东方财富研报中心",
     "status": "adapter_ready_unverified", "used_by": [],
     "capabilities": ["stock_reports", "industry_reports", "strategy_reports", "macro_reports"],
     "limitations": ["公开列表接口需重新实测；PDF可访问性、版权和频控需逐项确认"]},
    {"id": "cninfo_disclosure", "category": "research", "name": "巨潮资讯/法定信息披露",
     "status": "candidate_unverified", "used_by": [],
     "capabilities": ["announcements", "annual_reports", "quarterly_reports", "company_filings"],
     "limitations": ["属于一手披露资料，不等同于券商研报"]},
    {"id": "openai_compatible_llm", "category": "llm", "name": "OpenAI兼容模型接口",
     "status": "adapter_ready_requires_credentials", "used_by": [],
     "capabilities": ["chat_completion"],
     "providers": ["OpenAI", "DeepSeek", "阿里云百炼/Qwen", "Moonshot/Kimi", "智谱GLM", "SiliconFlow", "OpenRouter"],
     "limitations": ["需各供应商独立API凭据、模型名、区域端点和额度；不默认自动调用或改变策略判断"]},
    {"id": "cloudflare_ntp", "category": "time", "name": "Cloudflare NTP",
     "status": "protocol_adapter_ready", "used_by": [],
     "capabilities": ["utc_time_reference", "clock_offset_measurement"],
     "limitations": ["当前只测量偏差，不修改操作系统时钟"]},
    {"id": "google_ntp", "category": "time", "name": "Google Public NTP",
     "status": "protocol_adapter_ready", "used_by": [],
     "capabilities": ["utc_time_reference", "clock_offset_measurement"],
     "limitations": ["当前只测量偏差，不修改操作系统时钟"]},
    {"id": "aliyun_ntp", "category": "time", "name": "阿里云 NTP",
     "status": "protocol_adapter_ready", "used_by": [],
     "capabilities": ["utc_time_reference", "clock_offset_measurement"],
     "limitations": ["当前只测量偏差，不修改操作系统时钟"]},
    {"id": "tencent_ntp", "category": "time", "name": "腾讯云 NTP",
     "status": "protocol_adapter_ready", "used_by": [],
     "capabilities": ["utc_time_reference", "clock_offset_measurement"],
     "limitations": ["当前只测量偏差，不修改操作系统时钟"]},
)

def list_sources(category: str | None = None) -> list[dict]:
    """返回来源元数据副本，避免调用方修改全局登记表。"""
    rows = [dict(row) for row in SOURCE_CATALOG
            if category is None or row["category"] == category]
    return rows

def get_source(source_id: str) -> dict | None:
    for row in SOURCE_CATALOG:
        if row["id"] == source_id:
            return dict(row)
    return None
