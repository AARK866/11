from __future__ import annotations
import json,time
from datetime import datetime
from app.data.db import connection, insert_event

async def traced(state: dict, node: str, fn):
    start=time.perf_counter()
    try:
        result=await fn()
        latency=int((time.perf_counter()-start)*1000)
        _save(state["trace_id"],node,"success",state,result,latency,None)
        insert_event(state["task_id"],"node_end",{"node":node,"latency_ms":latency})
        return result
    except Exception as exc:
        latency=int((time.perf_counter()-start)*1000)
        _save(state["trace_id"],node,"failed",state,None,latency,str(exc))
        insert_event(state["task_id"],"error",{"node":node,"message":str(exc)})
        raise

def _save(trace_id,node,status,input_obj,output_obj,latency,error):
    now=datetime.utcnow().isoformat()
    def safe(o):
        try: return json.dumps(o,ensure_ascii=False,default=str)[:30000]
        except Exception: return "{}"
    with connection() as conn:
        conn.execute("INSERT INTO trace_steps(trace_id,node,status,input_json,output_json,latency_ms,error,created_at) VALUES(?,?,?,?,?,?,?,?)",(trace_id,node,status,safe(input_obj),safe(output_obj),latency,error,now))
