from src.order_service import create_order

def test_create_order():
    assert create_order({'a': 1})['id'] == 2
