from __future__ import annotations
from app.core.config import settings
from app.domain.schemas import Insight, ChartSpec
from app.services.llm import llm


def _scalar(rows):
    if not rows: return 0.0
    return float(rows[0].get("metric_value") or 0)


def mock_insight(question: str, results: list[dict]) -> Insight:
    evidence=[]
    conclusion="已完成经营分析。"
    if results:
        first=results[0]
        cur=_scalar(first["current"]); prev=_scalar(first["previous"])
        if prev:
            pct=(cur-prev)/abs(prev)*100
            conclusion=f"当前核心指标较上期{'下降' if pct<0 else '增长'} {abs(pct):.1f}%。"
            evidence.append(f"整体指标：当前 {cur:,.2f}，上期同期 {prev:,.2f}，变化 {pct:.1f}%。")
    for r in results:
        dim=r.get("dimension")
        if dim and r.get("current"):
            current_map={str(x.get(dim)):float(x.get("metric_value") or 0) for x in r["current"]}
            previous_map={str(x.get(dim)):float(x.get("metric_value") or 0) for x in r.get("previous",[])}
            changes=[]
            for key,curv in current_map.items():
                prevv=previous_map.get(key,0)
                if prevv:
                    changes.append(((curv-prevv)/abs(prevv)*100,key,curv,prevv))
            if changes:
                changes.sort()
                pct,key,curv,prevv=changes[0]
                evidence.append(f"{dim} 维度下降最明显的是 {key}：当前 {curv:,.2f}，上期 {prevv:,.2f}，变化 {pct:.1f}%。")
            else:
                top=r["current"][0]
                evidence.append(f"{dim} 维度当前排名第一：{top.get(dim,'未知')}，指标值 {float(top.get('metric_value') or 0):,.2f}。")
    return Insight(conclusion=conclusion,evidence=evidence[:6],hypotheses=["如果需要进一步确认业务原因，可结合活动、价格、竞品和客户流失数据继续验证。"],confidence=0.88)


async def generate_insight(question: str, results: list[dict]) -> Insight:
    if settings.mock_mode:
        return mock_insight(question,results)
    system="""你是企业经营分析师。必须只依据给你的真实查询结果。输出 JSON，字段为 conclusion(string)、evidence(string[])、hypotheses(string[])、confidence(0~1)。事实和假设必须分开；没有证据时不要虚构原因。"""
    data=await llm.json(system, f"问题：{question}\n查询结果：{results}")
    return Insight.model_validate(data)


def build_chart(results: list[dict]) -> list[ChartSpec]:
    charts=[]
    for r in results:
        if r.get("dimension") and r.get("current"):
            charts.append(ChartSpec(chart_type="bar",title=f"{r['metric']} - {r['dimension']} 分布",dimension=r['dimension'],metric="metric_value"))
            if len(charts)>=2: break
    if not charts and results:
        charts.append(ChartSpec(chart_type="number",title="核心指标",dimension=None,metric="metric_value"))
    return charts
