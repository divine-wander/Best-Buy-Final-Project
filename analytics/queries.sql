-- Calculate overall sales metrics every 30 seconds
SELECT
    System.Timestamp() AS window_end,
    COUNT(*) AS fulfilled_orders,
    SUM(total_cents) AS revenue_cents,
    SUM(total_quantity) AS units_sold
INTO salestotals
FROM orderinput
WHERE event_type = 'order_fulfilled'
GROUP BY TumblingWindow(second, 30);


-- Calculate revenue and units sold by product category
SELECT
    System.Timestamp() AS window_end,
    item.ArrayValue.category AS category,
    SUM(item.ArrayValue.subtotal_cents) AS revenue_cents,
    SUM(item.ArrayValue.quantity) AS units_sold
INTO categorysales
FROM orderinput
CROSS APPLY GetArrayElements(orderinput.items) AS item
WHERE orderinput.event_type = 'order_fulfilled'
GROUP BY
    item.ArrayValue.category,
    TumblingWindow(second, 30);