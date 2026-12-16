from stokivo.data.demo import products, recent_sales, weekly_sales

def test_demo_products_have_inventory_fields():
    frame = products()
    assert {"sku", "name", "stock", "reorder", "cost", "price"} <= set(frame.columns)
    assert (frame.stock >= 0).all()
    assert (frame.reorder >= 0).all()

def test_demo_sales_are_positive_and_unique():
    frame = recent_sales()
    assert (frame.total > 0).all()
    assert frame.receipt.is_unique

def test_weekly_sales_has_seven_days():
    frame = weekly_sales()
    assert len(frame) == 7
    assert (frame.revenue > 0).all()
