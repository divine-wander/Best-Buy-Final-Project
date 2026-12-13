from analytics_api import summarize


def test_sales_summary():
    totals = [{
        "window_end": "2026-12-13T00:53:00Z",
        "fulfilled_orders": 1,
        "revenue_cents": 129995,
        "units_sold": 5
    }]

    categories = [
        {
            "category": "Televisions",
            "revenue_cents": 59999,
            "units_sold": 1
        },
        {
            "category": "Audio",
            "revenue_cents": 59998,
            "units_sold": 2
        },
        {
            "category": "Accessories",
            "revenue_cents": 9998,
            "units_sold": 2
        }
    ]

    result = summarize(totals, categories)

    assert result["fulfilled_orders"] == 1
    assert result["revenue_cents"] == 129995
    assert result["units_sold"] == 5
    assert result["top_category"] == "Televisions"
    assert result["outputs_consistent"] is True


def test_empty_analytics():
    result = summarize([], [])

    assert result["fulfilled_orders"] == 0
    assert result["revenue_cents"] == 0
    assert result["units_sold"] == 0
    assert result["categories"] == []
    assert result["top_category"] is None