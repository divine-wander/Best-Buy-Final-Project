import json
import os

from flask import Blueprint, jsonify
from azure.storage.blob import ContainerClient
from azure.core.exceptions import AzureError

analytics = Blueprint("analytics", __name__)


# Read Stream Analytics results from Blob Storage
def read_rows(container, prefix):
    rows = []

    for blob in container.list_blobs(name_starts_with=prefix):
        if not blob.name.endswith(".json"):
            continue

        content = container.download_blob(blob.name).readall()

        for line in content.decode("utf-8-sig").splitlines():
            if line.strip():
                rows.append(json.loads(line))

    return rows


# Aggregate sales metrics across reporting windows
def summarize(totals, categories):
    category_map = {}

    for row in categories:
        name = row["category"]

        entry = category_map.setdefault(name, {
            "category": name,
            "revenue_cents": 0,
            "units_sold": 0
        })

        entry["revenue_cents"] += int(row["revenue_cents"])
        entry["units_sold"] += int(row["units_sold"])

    ranked = sorted(
        category_map.values(),
        key=lambda row: row["revenue_cents"],
        reverse=True
    )

    revenue = sum(int(row["revenue_cents"]) for row in totals)
    units = sum(int(row["units_sold"]) for row in totals)

    return {
        "fulfilled_orders": sum(
            int(row["fulfilled_orders"]) for row in totals
        ),
        "revenue_cents": revenue,
        "units_sold": units,
        "categories": ranked,
        "top_category": ranked[0]["category"] if ranked else None,
        "last_updated": max(
            (row["window_end"] for row in totals),
            default=None
        ),
        "outputs_consistent": (
            revenue == sum(row["revenue_cents"] for row in ranked)
            and units == sum(row["units_sold"] for row in ranked)
        )
    }


# Expose processed analytics through the backend API
@analytics.get("/api/analytics")
def get_analytics():
    try:
        url = os.getenv("ANALYTICS_CONTAINER_SAS_URL")

        if not url:
            return jsonify({
                "error": "Analytics storage is not configured."
            }), 503

        with ContainerClient.from_container_url(url) as container:
            totals = read_rows(container, "totals/")
            categories = read_rows(container, "categories/")

        response = jsonify(summarize(totals, categories))
        response.headers["Cache-Control"] = "no-store"

        return response

    except (AzureError, ValueError, KeyError):
        return jsonify({
            "error": "Analytics data is temporarily unavailable."
        }), 503