from __future__ import annotations
import re
from datetime import date
from app.domain.metrics import METRICS, ALLOWED_TABLES
from app.domain.schemas import AnalysisStep, SemanticRequest, SecurityContext
from app.data.db import fetch_all

FORBIDDEN = (" delete "," update "," insert "," drop "," alter "," truncate "," create "," pragma "," attach ")


def validate_sql(sql: str) -> None:
    normalized=" "+" ".join(sql.lower().split())+" "
    if not normalized.strip().startswith("select"):
        raise ValueError("Only SELECT is allowed")
    if any(k in normalized for k in FORBIDDEN):
        raise ValueError("Forbidden SQL keyword")
    if not any(f" {t} " in normalized for t in ALLOWED_TABLES):
        raise ValueError("Table is not allowed")


def _periods() -> tuple[str,str,str,str]:
    today=date.today()
    cur_start=today.replace(day=1)
    next_month = (cur_start.replace(day=28) + __import__("datetime").timedelta(days=4)).replace(day=1)
    cur_end = next_month.fromordinal(next_month.toordinal()-1)
    prev_end=cur_start.fromordinal(cur_start.toordinal()-1)
    prev_start=prev_end.replace(day=1)
    return cur_start.isoformat(), cur_end.isoformat(), prev_start.isoformat(), prev_end.isoformat()


def build_query(step: AnalysisStep, semantic: SemanticRequest, ctx: SecurityContext, previous: bool=False) -> tuple[str,list]:
    metric=METRICS[step.metric]
    dim=step.dimension
    if dim and dim not in metric.dimensions:
        raise ValueError(f"Unsupported dimension {dim} for {metric.name}")
    date_col="order_date" if metric.table=="sales_orders" else "created_date"
    cur_start,cur_end,prev_start,prev_end=_periods()
    start,end=(prev_start,prev_end) if previous else (cur_start,cur_end)
    select=[]
    group=[]
    if dim:
        select.append(dim); group.append(dim)
    select.append(f"{metric.formula} AS metric_value")
    sql=f"SELECT {', '.join(select)} FROM {metric.table} WHERE tenant_id=? AND {date_col}>=? AND {date_col}<=?"
    params=[ctx.tenant_id,start,end]
    filters=dict(semantic.filters)
    # 权限 Scope 强制注入，不信任模型
    if ctx.role=="regional_manager" and ctx.allowed_regions:
        filters["region"] = ctx.allowed_regions[0]
    if ctx.role=="sales" and ctx.sales_person_id:
        filters["sales_person"] = ctx.sales_person_id
    for key,val in filters.items():
        if key not in {"region","city","industry","team","sales_person"}: continue
        sql += f" AND {key}=?"; params.append(val)
    if metric.table=="sales_orders":
        sql += " AND status='completed'"
    if group:
        sql += " GROUP BY "+", ".join(group)+" ORDER BY metric_value DESC"
    sql += " LIMIT 100"
    validate_sql(sql)
    return sql,params


def run_step(step: AnalysisStep, semantic: SemanticRequest, ctx: SecurityContext) -> dict:
    sql,params=build_query(step,semantic,ctx,False)
    current=fetch_all(sql,params)
    previous=[]
    if step.comparison=="mom":
        psql,pparams=build_query(step,semantic,ctx,True)
        previous=fetch_all(psql,pparams)
    return {"metric":step.metric,"dimension":step.dimension,"reason":step.reason,"sql":sql,"current":current,"previous":previous}
