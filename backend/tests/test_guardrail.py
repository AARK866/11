from app.services.sql_engine import validate_sql

def test_select_allowed():
    validate_sql("SELECT SUM(amount) FROM sales_orders WHERE tenant_id=? LIMIT 10")

def test_delete_rejected():
    try:
        validate_sql("DELETE FROM sales_orders")
        assert False
    except ValueError:
        assert True
