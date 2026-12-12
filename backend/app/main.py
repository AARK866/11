from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router
from app.core.config import settings
from app.data.seed import seed

app=FastAPI(title="Enterprise Sales Analytics Agent",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=settings.cors_origin_list,allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
app.include_router(router)

@app.on_event("startup")
async def startup():
    seed()

@app.get("/health")
async def health():
    return {"status":"ok","mock_mode":settings.mock_mode,"deepseek_model":settings.deepseek_model}
