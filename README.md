# 企业销售经营分析 Agent

这是一个可直接运行的企业级 AI Agent 教学项目，核心场景是：管理层通过自然语言查询经营指标，并对“为什么下降”“哪里异常”这类复杂问题自动做多步钻取分析。

## 技术栈

- Backend: Python + FastAPI + LangGraph + SQLite（默认）+ DeepSeek
- Frontend: Vue 3 + TypeScript + Vite + Pinia + Vue Router + Element Plus + ECharts
- Agent 能力: Metric Semantic Layer、受控 Text-to-SQL、SQL Guardrail、Data Scope、Trace、Eval、Bad Case、SSE
- 模式切换: `MOCK_MODE=true/false`

## 一键理解项目

```text
用户问题
  ↓
Query Router
  ├─ 简单指标问题 → Metric Semantic Layer → SQL Builder → Guardrail → Query
  └─ 复杂“为什么”问题 → LangGraph → Analysis Plan → 多步 Query → Insight
                                      ↓
                              Chart DSL + ECharts
```

## 最快启动

### 方式 A：本地运行（不需要 Docker）

后端：

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp ../.env.example ../.env  # Windows PowerShell: Copy-Item ..\\.env.example ..\\.env
python -m app.scripts_seed
uvicorn app.main:app --reload --port 8000
```

另开一个终端启动 Worker：

```bash
cd backend
source .venv/bin/activate   # Windows: .venv\Scripts\activate
python -m app.worker
```

前端：

```bash
cd frontend
npm install
npm run dev
```

打开：`http://localhost:5173`

### 方式 B：Docker

```bash
cp .env.example .env
docker compose up --build -d
```

打开：`http://localhost:3000`

## Mock / 真实 DeepSeek

默认：

```env
MOCK_MODE=true
```

不会产生任何模型费用，解析、分析计划、结论都使用内置 Mock 逻辑。

真实模式：

```env
MOCK_MODE=false
DEEPSEEK_API_KEY=你的 Key
DEEPSEEK_MODEL=deepseek-v4-flash
```

DeepSeek 使用 OpenAI 兼容接口，`base_url=https://api.deepseek.com`。

详细说明见：

- `docs/RUNBOOK.md`
- `docs/RESUME_AND_INTERVIEW.md`
- `docs/ARCHITECTURE.md`
