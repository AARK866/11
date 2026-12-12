from dataclasses import dataclass


@dataclass(frozen=True)
class MetricDefinition:
    name: str
    display_name: str
    description: str
    table: str
    formula: str
    dimensions: tuple[str, ...]


METRICS: dict[str, MetricDefinition] = {
    "revenue": MetricDefinition(
        name="revenue",
        display_name="销售额",
        description="已完成订单金额总和",
        table="sales_orders",
        formula="SUM(amount)",
        dimensions=("region", "city", "industry", "team", "sales_person"),
    ),
    "order_count": MetricDefinition(
        name="order_count",
        display_name="订单数",
        description="已完成订单数量",
        table="sales_orders",
        formula="COUNT(*)",
        dimensions=("region", "city", "industry", "team", "sales_person"),
    ),
    "customer_count": MetricDefinition(
        name="customer_count",
        display_name="客户数",
        description="去重成交客户数",
        table="sales_orders",
        formula="COUNT(DISTINCT customer_id)",
        dimensions=("region", "city", "industry", "team", "sales_person"),
    ),
    "average_order_value": MetricDefinition(
        name="average_order_value",
        display_name="客单价",
        description="平均订单金额",
        table="sales_orders",
        formula="AVG(amount)",
        dimensions=("region", "city", "industry", "team", "sales_person"),
    ),
    "gross_profit": MetricDefinition(
        name="gross_profit",
        display_name="毛利",
        description="销售额减成本",
        table="sales_orders",
        formula="SUM(amount - cost)",
        dimensions=("region", "city", "industry", "team", "sales_person"),
    ),
    "gross_margin_rate": MetricDefinition(
        name="gross_margin_rate",
        display_name="毛利率",
        description="毛利 / 销售额",
        table="sales_orders",
        formula="CASE WHEN SUM(amount)=0 THEN 0 ELSE SUM(amount-cost)*1.0/SUM(amount) END",
        dimensions=("region", "city", "industry", "team", "sales_person"),
    ),
    "opportunity_conversion_rate": MetricDefinition(
        name="opportunity_conversion_rate",
        display_name="商机转化率",
        description="已赢单商机 / 全部有效商机",
        table="crm_opportunities",
        formula="CASE WHEN COUNT(*)=0 THEN 0 ELSE SUM(CASE WHEN status='won' THEN 1 ELSE 0 END)*1.0/COUNT(*) END",
        dimensions=("region", "industry", "team", "sales_person"),
    ),
}

DIMENSIONS = {"region", "city", "industry", "team", "sales_person"}
ALLOWED_TABLES = {m.table for m in METRICS.values()}
