from unittest.mock import MagicMock, patch
from worker import build_event, process_order


def sample_order():
    return {
        "id": "test-order",
        "status": "Fulfilled",
        "currency": "CAD",
        "total_cents": 64997,
        "fulfilled_at": "2026-12-12T22:00:00Z",
        "items": [
            {
                "category": "Audio",
                "quantity": 2,
                "subtotal_cents": 59998
            },
            {
                "category": "Accessories",
                "quantity": 1,
                "subtotal_cents": 4999
            }
        ]
    }


# Verify analytics event structure
def test_build_event():
    event = build_event(sample_order())

    assert event["event_type"] == "order_fulfilled"
    assert event["order_id"] == "test-order"
    assert event["total_cents"] == 64997
    assert event["total_quantity"] == 3
    assert event["currency"] == "CAD"


# Verify order fulfillment and analytics publication
@patch("worker.publish_event")
def test_process_order(mock_publish):
    container = MagicMock()
    producer = MagicMock()

    order = sample_order()

    container.read_item.return_value = {
        **order,
        "status": "Pending"
    }

    container.patch_item.return_value = order

    process_order(container, producer, "test-order")

    assert container.patch_item.call_count == 2
    mock_publish.assert_called_once_with(producer, order)


# Prevent repeated analytics publication
@patch("worker.publish_event")
def test_duplicate_order(mock_publish):
    container = MagicMock()
    producer = MagicMock()

    container.read_item.return_value = {
        **sample_order(),
        "analytics_published": True
    }

    process_order(container, producer, "test-order")

    mock_publish.assert_not_called()
    container.patch_item.assert_not_called()