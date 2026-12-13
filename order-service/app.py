import os
import json
import uuid
from datetime import datetime, timezone
from functools import lru_cache

from flask import Flask, jsonify, request
from dotenv import load_dotenv
from azure.core.exceptions import AzureError
from azure.cosmos import CosmosClient
from azure.cosmos.exceptions import CosmosResourceNotFoundError
from azure.servicebus import ServiceBusClient, ServiceBusMessage
from analytics_api import analytics

load_dotenv()

app = Flask(__name__)
app.register_blueprint(analytics)

# Product catalogue with prices in Canadian cents
PRODUCTS = [
    {"id": "P001", "name": "Samsung 55-inch Smart TV",
     "category": "Televisions", "price_cents": 59999},
    {"id": "P002", "name": "Apple MacBook Air",
     "category": "Computers", "price_cents": 129999},
    {"id": "P003", "name": "Sony Wireless Headphones",
     "category": "Audio", "price_cents": 29999},
    {"id": "P004", "name": "Logitech Wireless Mouse",
     "category": "Accessories", "price_cents": 4999},
    {"id": "P005", "name": "Samsung Galaxy Tablet",
     "category": "Tablets", "price_cents": 44999},
    {"id": "P006", "name": "PlayStation 5",
     "category": "Gaming", "price_cents": 64999},
    {"id": "P007", "name": "JBL Bluetooth Speaker",
     "category": "Audio", "price_cents": 9999},
    {"id": "P008", "name": "Dell 27-inch Monitor",
     "category": "Computers", "price_cents": 24999}
]

CATALOGUE = {product["id"]: product for product in PRODUCTS}


# Connect to Cosmos DB
@lru_cache(maxsize=1)
def get_container():
    client = CosmosClient(
        os.environ["COSMOS_ENDPOINT"],
        credential=os.environ["COSMOS_KEY"]
    )

    database = client.get_database_client(
        os.getenv("COSMOS_DATABASE", "bestbuy-db")
    )

    return database.get_container_client(
        os.getenv("COSMOS_CONTAINER", "orders")
    )


# Remove Cosmos DB internal metadata
def clean_order(order):
    return {
        key: value for key, value in order.items()
        if not key.startswith("_")
    }


# Send fulfillment requests to Service Bus
def send_fulfillment(order_id):
    with ServiceBusClient.from_connection_string(
        os.environ["SERVICEBUS_SEND_CONNECTION_STRING"]
    ) as client:
        with client.get_queue_sender(
            queue_name=os.getenv(
                "SERVICEBUS_QUEUE", "fulfillment-queue"
            )
        ) as sender:
            message = ServiceBusMessage(
                json.dumps({"order_id": order_id}),
                content_type="application/json"
            )
            sender.send_messages(message)


@app.get("/health")
def health():
    return jsonify({
        "service": "order-service",
        "status": "healthy"
    })


@app.get("/api/products")
def get_products():
    return jsonify(PRODUCTS)


@app.get("/api/orders")
def get_orders():
    orders = get_container().query_items(
        query="SELECT * FROM c ORDER BY c.created_at DESC",
        enable_cross_partition_query=True
    )

    return jsonify([clean_order(order) for order in orders])


@app.get("/api/orders/<order_id>")
def get_order(order_id):
    try:
        order = get_container().read_item(
            item=order_id,
            partition_key=order_id
        )
        return jsonify(clean_order(order))

    except CosmosResourceNotFoundError:
        return jsonify({"error": "Order not found"}), 404


@app.post("/api/orders")
def create_order():
    data = request.get_json(silent=True) or {}

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid order"}), 400

    items = data.get("items", [])

    if not isinstance(items, list) or not items:
        return jsonify({"error": "Select at least one product"}), 400

    order_items = []
    total_cents = 0

    for item in items:
        if not isinstance(item, dict):
            return jsonify({"error": "Invalid item"}), 400

        product_id = item.get("product_id")
        quantity = item.get("quantity", 1)

        if not isinstance(product_id, str) or product_id not in CATALOGUE:
            return jsonify({"error": "Invalid product"}), 400

        if type(quantity) is not int or not 1 <= quantity <= 100:
            return jsonify({"error": "Invalid quantity"}), 400

        product = CATALOGUE[product_id]
        subtotal = product["price_cents"] * quantity

        order_items.append({
            "product_id": product_id,
            "name": product["name"],
            "category": product["category"],
            "quantity": quantity,
            "price_cents": product["price_cents"],
            "subtotal_cents": subtotal
        })

        total_cents += subtotal

    order = {
        "id": str(uuid.uuid4()),
        "items": order_items,
        "total_cents": total_cents,
        "currency": "CAD",
        "status": "Pending",
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    get_container().create_item(body=order)

    app.logger.info("Order created: %s", order["id"])

    return jsonify(order), 201


@app.post("/api/orders/<order_id>/fulfill")
def fulfill_order(order_id):
    try:
        order = get_container().read_item(
            item=order_id,
            partition_key=order_id
        )

    except CosmosResourceNotFoundError:
        return jsonify({"error": "Order not found"}), 404

    if order["status"] == "Fulfilled":
        return jsonify({"error": "Order already fulfilled"}), 409

    send_fulfillment(order_id)

    app.logger.info("Fulfillment requested: %s", order_id)

    return jsonify({
        "order_id": order_id,
        "message": "Fulfillment request queued"
    }), 202


@app.errorhandler(AzureError)
def azure_error(error):
    app.logger.error("Azure service operation failed: %s",
                     type(error).__name__)

    return jsonify({
        "error": "Cloud service temporarily unavailable"
    }), 503


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)