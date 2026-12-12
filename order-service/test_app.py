from unittest.mock import patch
from app import app


client = app.test_client()


# Verify service availability
def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json["status"] == "healthy"


# Verify product catalogue
def test_products():
    response = client.get("/api/products")
    assert response.status_code == 200
    assert len(response.json) == 8


# Reject empty orders
def test_empty_order():
    response = client.post("/api/orders", json={"items": []})
    assert response.status_code == 400


# Reject invalid products
def test_invalid_product():
    response = client.post("/api/orders", json={
        "items": [{"product_id": "INVALID", "quantity": 1}]
    })
    assert response.status_code == 400


# Reject invalid quantities
def test_invalid_quantity():
    response = client.post("/api/orders", json={
        "items": [{"product_id": "P001", "quantity": -1}]
    })
    assert response.status_code == 400


# Verify order creation and pricing
@patch("app.get_container")
def test_create_order(mock_container):
    response = client.post("/api/orders", json={
        "items": [
            {"product_id": "P003", "quantity": 2},
            {"product_id": "P004", "quantity": 1}
        ]
    })

    assert response.status_code == 201
    assert response.json["total_cents"] == 64997
    assert response.json["status"] == "Pending"

    mock_container.return_value.create_item.assert_called_once()


# Verify fulfillment request
@patch("app.send_fulfillment")
@patch("app.get_container")
def test_fulfillment_request(mock_container, mock_send):
    mock_container.return_value.read_item.return_value = {
        "id": "test-order",
        "status": "Pending"
    }

    response = client.post("/api/orders/test-order/fulfill")

    assert response.status_code == 202
    mock_send.assert_called_once_with("test-order")


# Prevent fulfillment of completed orders
@patch("app.get_container")
def test_already_fulfilled(mock_container):
    mock_container.return_value.read_item.return_value = {
        "id": "test-order",
        "status": "Fulfilled"
    }

    response = client.post("/api/orders/test-order/fulfill")

    assert response.status_code == 409