from __future__ import annotations
import json,uuid
from datetime import datetime
from app.data.db import connection, insert_event, fetch_one
from app.services.analysis_runner import run_analysis
from app.domain.schemas import SecurityContext


def create_task(question: str, ctx: SecurityContext) -> dict:
    task_id=str(uuid.uuid4()); trace_id=str(uuid.uuid4()); now=datetime.utcnow().isoformat()
    with connection() as conn:
        conn.execute(
            "INSERT INTO analysis_tasks(task_id,trace_id,tenant_id,user_id,security_json,question,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)",
            (task_id,trace_id,ctx.tenant_id,ctx.user_id,ctx.model_dump_json(),question,"pending",now,now)
        )
    insert_event(task_id,"task_created",{"task_id":task_id,"trace_id":trace_id})
    return {"task_id":task_id,"trace_id":trace_id,"status":"pending"}


def claim_next_task() -> dict | None:
    with connection() as conn:
        row=conn.execute("SELECT * FROM analysis_tasks WHERE status='pending' ORDER BY created_at LIMIT 1").fetchone()
        if not row:
            return None
        task=dict(row)
        cur=conn.execute("UPDATE analysis_tasks SET status='running',updated_at=? WHERE task_id=? AND status='pending'",(datetime.utcnow().isoformat(),task["task_id"]))
        if cur.rowcount != 1:
            return None
        return task


async def run_claimed_task(task: dict):
    task_id=task["task_id"]; trace_id=task["trace_id"]; question=task["question"]
    ctx=SecurityContext.model_validate_json(task["security_json"])
    insert_event(task_id,"task_running",{})
    state={"task_id":task_id,"trace_id":trace_id,"question":question,"security":ctx.model_dump(),"model_calls":0,"query_count":0}
    try:
        result=await run_analysis(state)
        payload={"semantic":result.get("semantic"),"plan":result.get("plan"),"query_results":result.get("query_results"),"chart_specs":result.get("chart_specs"),"insight":result.get("insight"),"model_calls":result.get("model_calls",0),"query_count":result.get("query_count",0)}
        with connection() as conn:
            conn.execute("UPDATE analysis_tasks SET status='completed',result_json=?,updated_at=? WHERE task_id=?",(json.dumps(payload,ensure_ascii=False,default=str),datetime.utcnow().isoformat(),task_id))
        insert_event(task_id,"task_completed",payload)
    except Exception as exc:
        with connection() as conn:
            conn.execute("UPDATE analysis_tasks SET status='failed',error=?,updated_at=? WHERE task_id=?",(str(exc),datetime.utcnow().isoformat(),task_id))
        insert_event(task_id,"task_failed",{"message":str(exc)})
