const cart = new Map();

const money = cents =>
    new Intl.NumberFormat("en-CA", {
        style: "currency",
        currency: "CAD"
    }).format(cents / 100);

// Communicate with the Order Service
async function api(path, options = {}) {
    const response = await fetch(`/api${path}`, {
        headers: { "Content-Type": "application/json" },
        ...options
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.error || "Request failed");
    }

    return data;
}

function notify(message) {
    document.getElementById("message").textContent = message;
}

function element(tag, text, className = "") {
    const node = document.createElement(tag);
    node.textContent = text;
    node.className = className;
    return node;
}

// Display the product catalogue
async function loadProducts() {
    const products = await api("/products");
    const grid = document.getElementById("products");

    grid.replaceChildren();

    products.forEach(product => {
        const card = element("article", "", "product-card");
        const button = element("button", "Add to Cart");

        const image = document.createElement("img");
        image.src = `images/${product.id}.jpg`;
        image.alt = "";
        image.className = "product-image";
        image.loading = "lazy";

        button.setAttribute(
            "aria-label",
            `Add ${product.name} to cart`
        );

        button.addEventListener("click", () => {
            const existing = cart.get(product.id);

            if (existing && existing.quantity >= 100) {
                notify("Maximum quantity reached.");
                return;
            }

            cart.set(product.id, {
                ...product,
                quantity: existing ? existing.quantity + 1 : 1
            });

            renderCart();
            notify(`${product.name} added to cart.`);
        });

        card.append(
            image,
            element("p", product.category, "category"),
            element("h3", product.name),
            element("p", money(product.price_cents), "price"),
            button
        );

        grid.append(card);
    });
}

// Update the shopping cart
function renderCart() {
    const list = document.getElementById("cart-items");
    list.replaceChildren();

    let total = 0;

    if (cart.size === 0) {
        list.append(element("p", "Your cart is empty."));
    }

    cart.forEach(product => {
        const subtotal = product.price_cents * product.quantity;
        total += subtotal;

        const item = element("div", "", "cart-item");
        const remove = element("button", "Remove");

        remove.setAttribute(
            "aria-label",
            `Remove ${product.name} from cart`
        );

        remove.addEventListener("click", () => {
            cart.delete(product.id);
            renderCart();
        });

        item.append(
            element("p", product.name),
            element("p", `Qty: ${product.quantity}`),
            element("p", money(subtotal)),
            remove
        );

        list.append(item);
    });

    document.getElementById("cart-total").textContent = money(total);
    document.getElementById("checkout").disabled = cart.size === 0;
}

// Submit a customer order
async function checkout() {
    const button = document.getElementById("checkout");
    button.disabled = true;

    try {
        const items = Array.from(cart.values()).map(product => ({
            product_id: product.id,
            quantity: product.quantity
        }));

        const order = await api("/orders", {
            method: "POST",
            body: JSON.stringify({ items })
        });

        cart.clear();
        notify(`Order placed successfully! ID: ${order.id}`);

    } catch (error) {
        notify(error.message);
    } finally {
        renderCart();
    }
}

// Display customer orders
async function loadOrders() {
    const orders = await api("/orders");
    const table = document.getElementById("orders");

    table.replaceChildren();

    orders.forEach(order => {
        const row = document.createElement("tr");

        const products = order.items
            .map(item => `${item.name} x${item.quantity}`)
            .join(", ");

        const status = document.createElement("td");

        status.append(element(
            "span",
            order.status,
            `status ${order.status.toLowerCase()}`
        ));

        const action = document.createElement("td");
        const button = element("button", "Fulfill Order");

        button.disabled = order.status === "Fulfilled";

        button.addEventListener("click", async () => {
            button.disabled = true;

            try {
                await api(`/orders/${order.id}/fulfill`, {
                    method: "POST"
                });

                notify("Fulfillment request queued.");

                setTimeout(() => {
                    loadOrders().catch(error => notify(error.message));
                }, 3000);

            } catch (error) {
                notify(error.message);
                button.disabled = false;
            }
        });

        if (order.status === "Fulfilled") {
            action.textContent = "Completed";
        } else {
            action.append(button);
        }

        row.append(
            element("td", order.id),
            element("td", products),
            element("td", money(order.total_cents)),
            status,
            action
        );

        table.append(row);
    });
}

// Initialize the selected page
document.addEventListener("DOMContentLoaded", () => {
    const page = document.body.dataset.page;

    if (page === "store") {
        loadProducts().catch(error => notify(error.message));
        renderCart();

        document.getElementById("checkout")
            .addEventListener("click", checkout);
    }

    if (page === "admin") {
        loadOrders().catch(error => notify(error.message));

        document.getElementById("refresh")
            .addEventListener("click", () => {
                loadOrders().catch(error => notify(error.message));
            });
    }
});