from __future__ import annotations
import re
from app.core.config import settings
from app.domain.metrics import METRICS, DIMENSIONS
from app.domain.schemas import SemanticRequest, AnalysisPlan, AnalysisStep
from app.services.llm import llm

METRIC_WORDS = {
    "销售额": "revenue", "营收": "revenue", "收入": "revenue",
    "订单数": "order_count", "客户数": "customer_count",
    "客单价": "average_order_value", "毛利率": "gross_margin_rate",
    "毛利": "gross_profit", "转化率": "opportunity_conversion_rate",
}
REGIONS=["华东","华南","华北"]
DIM_WORDS={"城市":"city","行业":"industry","团队":"team","销售人员":"sales_person","销售员":"sales_person","区域":"region"}


def mock_parse(question: str) -> SemanticRequest:
    metric="revenue"
    for word,name in METRIC_WORDS.items():
        if word in question:
            metric=name; break
    filters={}
    for r in REGIONS:
        if r in question: filters["region"]=r
    dimensions=[]
    for word,dim in DIM_WORDS.items():
        if word in question and dim not in dimensions: dimensions.append(dim)
    diagnostic=any(x in question for x in ["为什么","原因","异常","分析","怎么回事","下降","增长"])
    comparison="mom" if any(x in question for x in ["环比","这个月","本月","下降","增长"]) else None
    return SemanticRequest(
        metric=metric,
        dimensions=dimensions,
        filters=filters,
        time_range="current_month",
        comparison=comparison,
        analysis_type="diagnostic" if diagnostic else "simple",
    )


async def parse_question(question: str) -> SemanticRequest:
    if settings.mock_mode:
        return mock_parse(question)
    system=f"""你是企业销售经营分析 Query Parser。只输出 JSON。允许的 metric: {list(METRICS)}。允许的 dimension: {sorted(DIMENSIONS)}。analysis_type 只能是 simple 或 diagnostic。不要输出 SQL。"""
    data=await llm.json(system, question)
    return SemanticRequest.model_validate(data)


def mock_plan(question: str, semantic: SemanticRequest) -> AnalysisPlan:
    if semantic.analysis_type == "simple":
        return AnalysisPlan(question=question, steps=[AnalysisStep(metric=semantic.metric, dimension=semantic.dimensions[0] if semantic.dimensions else None, comparison=semantic.comparison, reason="回答用户的直接指标问题")])
    steps=[
        AnalysisStep(metric=semantic.metric, dimension=None, comparison="mom", reason="确认整体变化幅度"),
        AnalysisStep(metric=semantic.metric, dimension="city", comparison="mom", reason="定位主要变化城市"),
        AnalysisStep(metric=semantic.metric, dimension="industry", comparison="mom", reason="定位主要变化行业"),
        AnalysisStep(metric="customer_count", dimension=None, comparison="mom", reason="判断客户数量是否变化"),
        AnalysisStep(metric="average_order_value", dimension=None, comparison="mom", reason="判断客单价是否变化"),
    ]
    return AnalysisPlan(question=question, steps=steps)


async def build_plan(question: str, semantic: SemanticRequest) -> AnalysisPlan:
    if settings.mock_mode:
        return mock_plan(question, semantic)
    system=f"""你是企业经营分析 Planner。只输出 JSON：{{\"question\":...,\"steps\":[{{\"metric\":...,\"dimension\":null或字符串,\"comparison\":\"mom\"或null,\"reason\":...}}]}}。metric 只能来自 {list(METRICS)}；dimension 只能来自 {sorted(DIMENSIONS)}；最多 6 步；不要生成 SQL。"""
    user=f"用户问题：{question}\n已解析语义：{semantic.model_dump_json(ensure_ascii=False)}"
    data=await llm.json(system,user)
    return AnalysisPlan.model_validate(data)
