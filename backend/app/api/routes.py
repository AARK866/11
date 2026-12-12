from __future__ import annotations
import asyncio,json
from datetime import datetime
from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import StreamingResponse
from app.core.config import settings
from app.data.db import fetch_all, fetch_one, connection
from app.domain.metrics import METRICS
from app.domain.schemas import AnalysisInput, SecurityContext
from app.services.task_service import create_task
from app.services.semantic import mock_parse
# kkkkkkkk

# qqqqqqqqqqqqqqq



router=APIRouter(prefix="/api/v1")

async def security_context(
    x_user_id: str | None = Header(default=None),
    x_tenant_id: str | None = Header(default=None),
    x_user_role: str | None = Header(default=None),
    x_allowed_region: str | None = Header(default=None),
    x_sales_person_id: str | None = Header(default=None),
):
    return SecurityContext(
        user_id=x_user_id or settings.default_user_id,
        tenant_id=x_tenant_id or settings.default_tenant_id,
        role=x_user_role or settings.default_user_role,
        allowed_regions=[x_allowed_region] if x_allowed_region else [],
        sales_person_id=x_sales_person_id,
    )









@router.get("/runtime")
async def runtime():
    return {"mock_mode":settings.mock_mode,"model":settings.deepseek_model,"database":"sqlite","status":"ok"}

@router.get("/metrics")
async def metrics():
    return [{"name":m.name,"display_name":m.display_name,"description":m.description,"table":m.table,"dimensions":list(m.dimensions)} for m in METRICS.values()]

@router.post("/analysis/tasks")
async def new_task(body: AnalysisInput, ctx: SecurityContext=Depends(security_context)):
    return create_task(body.question,ctx)

@router.get("/analysis/tasks/{task_id}")
async def get_task(task_id: str):
    task=fetch_one("SELECT * FROM analysis_tasks WHERE task_id=?",(task_id,))
    if not task: raise HTTPException(404,"task not found")
    if task.get("result_json"):
        task["result"]=json.loads(task.pop("result_json"))
    return task

@router.get("/analysis/tasks/{task_id}/events")
async def events(task_id: str):
    async def stream():
        last_id=0
        idle=0
        while idle<300:
            rows=fetch_all("SELECT id,event_type,payload,created_at FROM task_events WHERE task_id=? AND id>? ORDER BY id",(task_id,last_id))
            if rows:
                idle=0
                for row in rows:
                    last_id=row["id"]
                    data={"id":row["id"],"type":row["event_type"],"payload":json.loads(row["payload"]),"created_at":row["created_at"]}
                    yield f"data: {json.dumps(data,ensure_ascii=False)}\n\n"
                    if row["event_type"] in {"task_completed","task_failed"}: return
            else:
                idle+=1
                yield ": keep-alive\n\n"
            await asyncio.sleep(1)
    return StreamingResponse(stream(),media_type="text/event-stream",headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})

@router.get("/traces")
async def traces(limit: int=100):
    return fetch_all("SELECT trace_id,node,status,latency_ms,error,created_at FROM trace_steps ORDER BY id DESC LIMIT ?",(min(limit,500),))

@router.get("/dashboard")
async def dashboard():
    tasks=fetch_one("SELECT COUNT(*) c, SUM(CASE WHEN status='completed' THEN 1 ELSE 0 END) ok FROM analysis_tasks") or {"c":0,"ok":0}
    bad=fetch_one("SELECT COUNT(*) c FROM bad_cases WHERE fixed=0") or {"c":0}
    rows=fetch_one("SELECT COUNT(*) c FROM sales_orders") or {"c":0}
    return {"tasks":tasks["c"] or 0,"completed":tasks["ok"] or 0,"open_bad_cases":bad["c"] or 0,"mock_rows":rows["c"] or 0,"mock_mode":settings.mock_mode}

@router.get("/bad-cases")
async def bad_cases():
    return fetch_all("SELECT * FROM bad_cases ORDER BY id DESC LIMIT 200")

@router.post("/bad-cases")
async def create_bad_case(payload: dict):
    now=datetime.utcnow().isoformat()
    with connection() as conn:
        cur=conn.execute("INSERT INTO bad_cases(trace_id,question,error_type,root_cause,expected_result,fixed,created_at) VALUES(?,?,?,?,?,?,?)",(payload.get("trace_id"),payload.get("question",""),payload.get("error_type","unknown"),payload.get("root_cause"),payload.get("expected_result"),0,now))
        return {"id":cur.lastrowid}

@router.post("/eval/run")
async def eval_run():
    cases=[
        ("华东区本月销售额是多少？","revenue","simple"),
        ("华东区这个月销售额为什么下降？","revenue","diagnostic"),
        ("本月客户数是多少？","customer_count","simple"),
        ("本月毛利率怎么样？","gross_margin_rate","simple"),
        ("华南商机转化率如何？","opportunity_conversion_rate","simple"),
    ]
    results=[]
    for q,metric,atype in cases:
        parsed=mock_parse(q)
        ok=parsed.metric==metric and parsed.analysis_type==atype
        results.append({"question":q,"expected_metric":metric,"actual_metric":parsed.metric,"expected_type":atype,"actual_type":parsed.analysis_type,"passed":ok})
    return {"total":len(results),"passed":sum(1 for r in results if r["passed"]),"results":results}
