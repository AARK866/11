from __future__ import annotations
try:
    from langgraph.graph import StateGraph, START, END
    LANGGRAPH_AVAILABLE = True
except ImportError:
    StateGraph = START = END = None
    LANGGRAPH_AVAILABLE = False
from app.domain.schemas import AnalysisState, SecurityContext, SemanticRequest, AnalysisStep
from app.services.semantic import parse_question, build_plan
from app.services.sql_engine import run_step
from app.services.insight import generate_insight, build_chart
from app.services.trace import traced
from app.data.db import insert_event

MAX_QUERIES=8

async def parse_node(state: AnalysisState):
    async def op():
        semantic=await parse_question(state["question"])
        return {"semantic":semantic.model_dump(),"model_calls":state.get("model_calls",0)+(0 if __import__('app.core.config',fromlist=['settings']).settings.mock_mode else 1)}
    return await traced(state,"parse_question",op)

async def plan_node(state: AnalysisState):
    async def op():
        semantic=SemanticRequest.model_validate(state["semantic"])
        plan=await build_plan(state["question"],semantic)
        insert_event(state["task_id"],"plan",{"steps":[s.model_dump() for s in plan.steps]})
        return {"plan":[s.model_dump() for s in plan.steps],"current_step":0,"query_results":[],"findings":[]}
    return await traced(state,"build_plan",op)

async def query_node(state: AnalysisState):
    async def op():
        idx=state.get("current_step",0)
        if idx>=len(state["plan"]): return {}
        if state.get("query_count",0)>=MAX_QUERIES: return {"current_step":len(state["plan"])}
        step=AnalysisStep.model_validate(state["plan"][idx])
        semantic=SemanticRequest.model_validate(state["semantic"])
        ctx=SecurityContext.model_validate(state["security"])
        result=run_step(step,semantic,ctx)
        insert_event(state["task_id"],"query_result",{"step":idx+1,"metric":step.metric,"dimension":step.dimension,"rows":len(result["current"])})
        return {"query_results":state.get("query_results",[])+[result],"current_step":idx+1,"query_count":state.get("query_count",0)+1}
    return await traced(state,"execute_query",op)

def after_query(state: AnalysisState):
    return "continue" if state.get("current_step",0)<len(state.get("plan",[])) and state.get("query_count",0)<MAX_QUERIES else "finish"

async def insight_node(state: AnalysisState):
    async def op():
        insight=await generate_insight(state["question"],state.get("query_results",[]))
        charts=build_chart(state.get("query_results",[]))
        return {"insight":insight.model_dump(),"chart_specs":[c.model_dump() for c in charts]}
    return await traced(state,"generate_insight",op)

if LANGGRAPH_AVAILABLE:
    builder=StateGraph(AnalysisState)
    builder.add_node("parse",parse_node)
    builder.add_node("plan",plan_node)
    builder.add_node("query",query_node)
    builder.add_node("insight",insight_node)
    builder.add_edge(START,"parse")
    builder.add_edge("parse","plan")
    builder.add_edge("plan","query")
    builder.add_conditional_edges("query",after_query,{"continue":"query","finish":"insight"})
    builder.add_edge("insight",END)
    graph=builder.compile()
else:
    class OfflineGraphFallback:
        """Only used when langgraph is not installed. Normal project install uses LangGraph."""
        async def ainvoke(self, initial: AnalysisState):
            state=dict(initial)
            state.update(await parse_node(state))
            state.update(await plan_node(state))
            while after_query(state)=="continue":
                state.update(await query_node(state))
            state.update(await insight_node(state))
            return state
    graph=OfflineGraphFallback()
