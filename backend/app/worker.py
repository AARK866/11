from __future__ import annotations
import asyncio
from app.data.seed import seed
from app.services.task_service import claim_next_task, run_claimed_task

async def main():
    seed()
    print("Sales Analytics Agent worker started")
    while True:
        task=claim_next_task()
        if task:
            await run_claimed_task(task)
        else:
            await asyncio.sleep(0.5)

if __name__ == "__main__":
    asyncio.run(main())
