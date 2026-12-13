const money = cents =>
    new Intl.NumberFormat("en-CA", {
        style: "currency",
        currency: "CAD"
    }).format(cents / 100);

let loading = false;

function element(tag, text, className = "") {
    const node = document.createElement(tag);
    node.textContent = text;
    node.className = className;
    return node;
}

// Retrieve processed sales analytics
async function loadAnalytics() {
    if (loading) return;

    loading = true;

    const status = document.getElementById("analytics-status");

    try {
        const response = await fetch("/api/analytics", {
            cache: "no-store"
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Unable to retrieve analytics.");
        }

        document.getElementById("revenue").textContent =
            money(data.revenue_cents);

        document.getElementById("fulfilled").textContent =
            data.fulfilled_orders;

        document.getElementById("units").textContent =
            data.units_sold;

        document.getElementById("top-category").textContent =
            data.top_category || "No data";

        renderCategories(data.categories);

        document.getElementById("last-updated").textContent =
            data.last_updated
                ? `Latest reporting window: ${new Date(data.last_updated).toLocaleString()}`
                : "Awaiting fulfilled orders.";

        status.textContent = data.outputs_consistent
            ? "Analytics successfully synchronized."
            : "Analytics outputs are updating. Results may temporarily differ.";

    } catch (error) {
        status.textContent = error.message;

    } finally {
        loading = false;
    }
}

// Display category rankings and revenue bars
function renderCategories(categories) {
    const chart = document.getElementById("category-chart");
    const table = document.getElementById("category-table");

    chart.replaceChildren();
    table.replaceChildren();

    if (!categories.length) {
        chart.append(element("p", "No sales data available."));
        return;
    }

    const maximum = Math.max(
        ...categories.map(category => category.revenue_cents),
        1
    );

    categories.forEach(category => {
        const group = element("div", "", "chart-row");

        const label = element(
            "p",
            `${category.category} — ${money(category.revenue_cents)}`
        );

        const track = element("div", "", "chart-track");
        const bar = element("div", "", "chart-bar");

        bar.style.width =
            `${category.revenue_cents / maximum * 100}%`;

        bar.setAttribute("aria-hidden", "true");

        track.append(bar);
        group.append(label, track);
        chart.append(group);

        const row = document.createElement("tr");

        row.append(
            element("td", category.category),
            element("td", money(category.revenue_cents)),
            element("td", category.units_sold)
        );

        table.append(row);
    });
}

document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("refresh")
        .addEventListener("click", loadAnalytics);

    loadAnalytics();

    setInterval(loadAnalytics, 15000);
});