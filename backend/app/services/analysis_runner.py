from __future__ import annotations
from app.core.config import settings
from app.domain.schemas import SecurityContext, AnalysisStep
from app.services.semantic import parse_question
from app.services.sql_engine import run_step
from app.services.insight import generate_insight, build_chart
from app.services.trace import traced
from app.data.db import insert_event
from app.workflow.graph import graph

DIAGNOSTIC_WORDS=("为什么","原因","异常","分析","怎么回事","下降","增长")

def needs_agent(question: str) -> bool:
    return any(x in question for x in DIAGNOSTIC_WORDS)

async def run_simple(initial: dict):
    state=dict(initial)
    async def parse_op():
        sem=await parse_question(state["question"])
        sem.analysis_type="simple"
        return {"semantic":sem.model_dump(),"model_calls":0 if settings.mock_mode else 1}
    state.update(await traced(state,"simple_parse",parse_op))
    sem=__import__('app.domain.schemas',fromlist=['SemanticRequest']).SemanticRequest.model_validate(state["semantic"])
    step=AnalysisStep(metric=sem.metric,dimension=sem.dimensions[0] if sem.dimensions else None,comparison=sem.comparison,reason="确定性指标查询")
    async def query_op():
        ctx=SecurityContext.model_validate(state["security"])
        result=run_step(step,sem,ctx)
        insert_event(state["task_id"],"query_result",{"step":1,"metric":step.metric,"dimension":step.dimension,"rows":len(result["current"])})
        return {"plan":[step.model_dump()],"query_results":[result],"query_count":1}
    state.update(await traced(state,"simple_query",query_op))
    async def insight_op():
        insight=await generate_insight(state["question"],state["query_results"])
        return {"insight":insight.model_dump(),"chart_specs":[x.model_dump() for x in build_chart(state["query_results"])]}
    state.update(await traced(state,"simple_insight",insight_op))
    return state

async def run_analysis(initial: dict):
    if needs_agent(initial["question"]):
        insert_event(initial["task_id"],"route",{"pipeline":"langgraph_agent","reason":"需要多步诊断分析"})
        return await graph.ainvoke(initial)
    insert_event(initial["task_id"],"route",{"pipeline":"deterministic_metric_pipeline","reason":"问题明确，不需要复杂 Agent"})
    return await run_simple(initial)
