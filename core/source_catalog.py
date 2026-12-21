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
    {"id": "eastmoney_stock_moneyflow", "category": "capital", "name": "东方财富个股资金流历史",
     "status": "adapter_ready_unverified", "used_by": [],
     "capabilities": ["stock_daily_main_net", "small_mid_large_super_net", "flow_ratios"],
     "limitations": ["平台算法估算口径，不代表真实全量主力账户；当前只验证沪深代码映射，北交所映射待核验"]},
    {"id": "eastmoney_index_moneyflow", "category": "capital", "name": "东方财富指数资金流历史",
     "status": "adapter_ready_unverified", "used_by": [],
     "capabilities": ["shanghai_index_daily_flow", "shenzhen_index_daily_flow"],
     "limitations": ["指数聚合估算口径，不等于全市场真实资金净额；需核对交易日字段"]},
    {"id": "eastmoney_research", "category": "research", "name": "东方财富研报中心",
     "status": "adapter_ready_unverified", "used_by": [],
     "capabilities": ["stock_reports", "industry_reports", "strategy_reports", "macro_reports"],
     "limitations": ["公开列表接口需重新实测；PDF可访问性、版权和频控需逐项确认"]},
    {"id": "cninfo_disclosure", "category": "information", "name": "巨潮资讯/法定信息披露",
     "status": "adapter_ready_unverified", "used_by": [],
     "capabilities": ["announcements", "annual_reports", "quarterly_reports", "company_filings"],
     "limitations": ["属于一手披露资料，不等同于券商研报"]},
    {"id": "exchange_disclosure", "category": "information", "name": "上交所/深交所/北交所",
     "status": "candidate_unverified", "used_by": [],
     "capabilities": ["official_announcements", "trading_notices", "regulatory_notices"],
     "limitations": ["按交易所分别适配，需逐站验证字段与访问规则"]},
    {"id": "government_policy", "category": "information", "name": "中国政府网及部委政策发布",
     "status": "candidate_unverified", "used_by": [],
     "capabilities": ["policy_documents", "policy_dates", "official_press_releases"],
     "limitations": ["保留原文链接、发布时间和发布机构；政策解读与原文分开"]},
    {"id": "macro_statistics", "category": "information", "name": "国家统计局/央行/海关总署",
     "status": "candidate_unverified", "used_by": [],
     "capabilities": ["macro_indicators", "monetary_data", "trade_data"],
     "limitations": ["记录统计期、发布日期和修订版本，避免把发布日期误作数据所属期"]},
    {"id": "nbs_official_rss", "category": "information", "name": "国家统计局官方 RSS",
     "status": "adapter_ready_unverified", "used_by": [],
     "capabilities": ["official_latest_releases", "statistical_interpretations"],
     "limitations": ["RSS 提供发布元数据与摘要，不等于结构化宏观时间序列；需另行解析原文及统计所属期"]},
    {"id": "csrc_official_news", "category": "information", "name": "中国证监会官网新闻发布",
     "status": "adapter_ready_unverified", "used_by": [],
     "capabilities": ["regulatory_news", "policy_interpretations", "official_market_updates"],
     "limitations": ["当前采集官网新闻列表标题/日期/原文链接；未覆盖全部政务栏目，需实测页面更新与分页"]},
    {"id": "financial_statements", "category": "financial", "name": "上市公司定期报告与财务数据",
     "status": "candidate_unverified", "used_by": [],
     "capabilities": ["balance_sheet", "income_statement", "cash_flow", "financial_guidance"],
     "limitations": ["以法定披露原文为准，第三方结构化字段只作索引与辅助"]},
    {"id": "public_news", "category": "information", "name": "财经媒体公开资讯",
     "status": "candidate_unverified", "used_by": [],
     "capabilities": ["news", "company_events", "industry_updates"],
     "limitations": ["媒体消息需追溯原始出处；不把转述/传闻直接当事实"]},
    {"id": "public_sentiment", "category": "sentiment", "name": "合规公开舆情来源",
     "status": "not_yet_available", "used_by": [],
     "capabilities": ["public_discussion_trends", "topic_mentions"],
     "limitations": ["只接入合法公开接口或授权数据；不抓取私密内容，不编造社媒热度"]},
    {"id": "broker_research", "category": "research", "name": "券商官方研究报告发布渠道",
     "status": "candidate_unverified", "used_by": [],
     "capabilities": ["broker_reports", "industry_research", "strategy_research"],
     "limitations": ["优先官方公开页面；遵守版权、访问权限和下载限制"]},
    {"id": "openai_compatible_llm", "category": "llm", "name": "OpenAI兼容模型接口",
     "status": "adapter_ready_requires_credentials", "used_by": [],
     "capabilities": ["chat_completion", "model_list_discovery"],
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
