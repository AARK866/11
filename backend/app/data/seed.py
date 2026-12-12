from __future__ import annotations
import random
from datetime import date, timedelta
from app.data.db import connection

REGIONS = {
    "华东": ["上海", "杭州", "南京"],
    "华南": ["广州", "深圳", "厦门"],
    "华北": ["北京", "天津", "石家庄"],
}
INDUSTRIES = ["制造业", "零售", "互联网", "教育", "医疗"]
TEAMS = ["一组", "二组", "三组"]
SALES = ["张伟", "李娜", "王强", "陈晨", "刘洋", "赵敏"]


def month_start(d: date) -> date:
    return d.replace(day=1)


def add_months(d: date, delta: int) -> date:
    y = d.year + (d.month - 1 + delta) // 12
    m = (d.month - 1 + delta) % 12 + 1
    return date(y, m, 1)


def seed() -> None:
    random.seed(42)
    with connection() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS sales_orders(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id TEXT NOT NULL,
            order_date TEXT NOT NULL,
            region TEXT NOT NULL,
            city TEXT NOT NULL,
            industry TEXT NOT NULL,
            team TEXT NOT NULL,
            sales_person TEXT NOT NULL,
            customer_id TEXT NOT NULL,
            amount REAL NOT NULL,
            cost REAL NOT NULL,
            status TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS crm_opportunities(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id TEXT NOT NULL,
            created_date TEXT NOT NULL,
            region TEXT NOT NULL,
            industry TEXT NOT NULL,
            team TEXT NOT NULL,
            sales_person TEXT NOT NULL,
            status TEXT NOT NULL,
            amount REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS analysis_tasks(
            task_id TEXT PRIMARY KEY,
            trace_id TEXT NOT NULL,
            tenant_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            security_json TEXT NOT NULL,
            question TEXT NOT NULL,
            status TEXT NOT NULL,
            result_json TEXT,
            error TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS task_events(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            payload TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS trace_steps(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trace_id TEXT NOT NULL,
            node TEXT NOT NULL,
            status TEXT NOT NULL,
            input_json TEXT,
            output_json TEXT,
            latency_ms INTEGER NOT NULL,
            error TEXT,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS bad_cases(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trace_id TEXT,
            question TEXT NOT NULL,
            error_type TEXT NOT NULL,
            root_cause TEXT,
            expected_result TEXT,
            fixed INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );
        """)
        exists = conn.execute("SELECT COUNT(*) AS c FROM sales_orders").fetchone()["c"]
        if exists:
            return

        today = date.today()
        start = add_months(month_start(today), -5)
        order_rows=[]
        opp_rows=[]
        oid=1
        for month_offset in range(6):
            ms = add_months(start, month_offset)
            next_ms = add_months(ms, 1)
            month_days = (next_ms-ms).days
            max_day = month_days
            for _ in range(420):
                day = min(random.randint(1, month_days), max_day)
                d = ms.replace(day=day)
                region = random.choice(list(REGIONS))
                city = random.choice(REGIONS[region])
                industry = random.choice(INDUSTRIES)
                team = random.choice(TEAMS)
                sales = random.choice(SALES)
                base = random.uniform(3500, 18000)
                # 最新月故意制造华东经营下滑；上海制造业是主要拖累项，方便演示“为什么下降”
                if month_offset == 5 and region == "华东":
                    base *= 0.78
                if month_offset == 5 and region == "华东" and city == "上海" and industry == "制造业":
                    base *= 0.58
                amount = round(base, 2)
                margin = random.uniform(0.18, 0.35)
                cost = round(amount*(1-margin),2)
                customer = f"C{random.randint(1,160):04d}"
                order_rows.append(("tenant_demo", d.isoformat(), region, city, industry, team, sales, customer, amount, cost, "completed"))
            for _ in range(300):
                day=min(random.randint(1,month_days),max_day)
                d=ms.replace(day=day)
                region=random.choice(list(REGIONS))
                industry=random.choice(INDUSTRIES)
                team=random.choice(TEAMS)
                sales=random.choice(SALES)
                p=0.38
                if month_offset==5 and region=="华东": p=0.27
                status="won" if random.random()<p else random.choice(["lost","open"])
                opp_rows.append(("tenant_demo", d.isoformat(), region, industry, team, sales, status, round(random.uniform(5000,60000),2)))
        conn.executemany("INSERT INTO sales_orders(tenant_id,order_date,region,city,industry,team,sales_person,customer_id,amount,cost,status) VALUES(?,?,?,?,?,?,?,?,?,?,?)", order_rows)
        conn.executemany("INSERT INTO crm_opportunities(tenant_id,created_date,region,industry,team,sales_person,status,amount) VALUES(?,?,?,?,?,?,?,?)", opp_rows)
