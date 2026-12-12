import os
import json
import time
import logging
from datetime import datetime, timezone

from dotenv import load_dotenv
from azure.cosmos import CosmosClient
from azure.cosmos.exceptions import CosmosResourceNotFoundError
from azure.servicebus import ServiceBusClient
from azure.eventhub import EventHubProducerClient, EventData

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("fulfillment-service")


# Connect to Cosmos DB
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


# Prepare the business analytics event
def build_event(order):
    return {
        "event_id": order["id"],
        "event_type": "order_fulfilled",
        "order_id": order["id"],
        "items": order["items"],
        "total_cents": order["total_cents"],
        "total_quantity": sum(
            item["quantity"] for item in order["items"]
        ),
        "currency": order["currency"],
        "fulfilled_at": order["fulfilled_at"]
    }


# Publish the completed order to Event Hubs
def publish_event(producer, order):
    event = build_event(order)

    batch = producer.create_batch()
    batch.add(EventData(json.dumps(event)))
    producer.send_batch(batch)

    logger.info("Analytics event published: %s", order["id"])


# Update the order and publish analytics
def process_order(container, producer, order_id):
    order = container.read_item(
        item=order_id,
        partition_key=order_id
    )

    if order.get("analytics_published"):
        logger.info("Order already processed: %s", order_id)
        return

    if order["status"] != "Fulfilled":
        order = container.patch_item(
            item=order_id,
            partition_key=order_id,
            patch_operations=[
                {
                    "op": "set",
                    "path": "/status",
                    "value": "Fulfilled"
                },
                {
                    "op": "set",
                    "path": "/fulfilled_at",
                    "value": datetime.now(timezone.utc).isoformat()
                }
            ]
        )

        logger.info("Order fulfilled: %s", order_id)

    publish_event(producer, order)

    container.patch_item(
        item=order_id,
        partition_key=order_id,
        patch_operations=[
            {
                "op": "set",
                "path": "/analytics_published",
                "value": True
            }
        ]
    )


# Listen for fulfillment requests
def run_worker():
    container = get_container()

    logger.info("Fulfillment service started")

    with ServiceBusClient.from_connection_string(
        os.environ["SERVICEBUS_LISTEN_CONNECTION_STRING"]
    ) as bus_client:

        with EventHubProducerClient.from_connection_string(
            conn_str=os.environ["EVENTHUB_CONNECTION_STRING"],
            eventhub_name=os.getenv("EVENTHUB_NAME", "order-events")
        ) as producer:

            with bus_client.get_queue_receiver(
                queue_name=os.getenv(
                    "SERVICEBUS_QUEUE", "fulfillment-queue"
                ),
                max_wait_time=5
            ) as receiver:

                logger.info("Listening for fulfillment requests")

                while True:
                    messages = receiver.receive_messages(
                        max_message_count=1,
                        max_wait_time=5
                    )

                    for message in messages:
                        try:
                            data = json.loads(str(message))
                            order_id = data["order_id"]

                            logger.info(
                                "Processing order: %s", order_id
                            )

                            process_order(
                                container, producer, order_id
                            )

                            receiver.complete_message(message)

                            logger.info(
                                "Message completed: %s", order_id
                            )

                        except (
                            ValueError,
                            KeyError,
                            TypeError,
                            CosmosResourceNotFoundError
                        ):
                            logger.warning("Invalid fulfillment request")

                            receiver.dead_letter_message(
                                message,
                                reason="InvalidOrder"
                            )

                        except Exception as error:
                            logger.error(
                                "Processing failed: %s",
                                type(error).__name__
                            )

                            receiver.abandon_message(message)
                            time.sleep(5)


if __name__ == "__main__":
    try:
        run_worker()
    except KeyboardInterrupt:
        logger.info("Fulfillment service stopped")