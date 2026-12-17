// ======================================
// 1. API CONFIGURATION
// ======================================

const API_BASE_URL = window.STOCKFLOW_CONFIG.API_BASE_URL;

const PROFILE_API = `${API_BASE_URL}/auth/me`;

const SALES_API = `${API_BASE_URL}/sales-orders`;


// ======================================
// 2. GET HTML ELEMENTS
// ======================================

const ordersTable = document.getElementById("ordersTable");

const statusFilter = document.getElementById("statusFilter");

const message = document.getElementById("message");

const tableStatus = document.getElementById("tableStatus");

const previousButton = document.getElementById("previousButton");

const nextButton = document.getElementById("nextButton");

const pageInfo = document.getElementById("pageInfo");

const detailsSection = document.getElementById("detailsSection");

const detailsTable = document.getElementById("detailsTable");


// ======================================
// 3. MODULE STATE
// ======================================

let currentUser = null;

let currentPage = 1;

let totalRecords = 0;

let isLoading = false;

let isUpdating = false;

const PAGE_SIZE = 20;


// ======================================
// 4. AUTHENTICATION
// ======================================

function logout() {

    sessionStorage.removeItem("access_token");

    window.location.replace(
        "../authentication/login.html"
    );

}


// ======================================
// 5. MESSAGE MANAGEMENT
// ======================================

function showMessage(text, type) {

    message.textContent = text;

    message.className = type;

    message.hidden = false;

}


// ======================================
// 6. API REQUEST
// ======================================

async function apiRequest(url, method = "GET") {

    const token = sessionStorage.getItem("access_token");

    if (!token) {

        logout();

        throw new Error("Authentication required");

    }

    const response = await fetch(url, {

        method,

        headers: {

            Authorization: `Bearer ${token}`

        },

        cache: "no-store",

        signal: AbortSignal.timeout(15000)

    });

    if (
        response.status === 401 ||
        (url === PROFILE_API && response.status === 403)
    ) {

        logout();

        throw new Error("Session expired");

    }

    const data = await response.json().catch(() => null);

    if (!response.ok) {

        throw new Error(

            data && typeof data.detail === "string"

                ? data.detail

                : `Request failed (${response.status})`

        );

    }

    return data;

}


// ======================================
// 7. VERIFY SESSION
// ======================================

async function verifySession() {

    currentUser = await apiRequest(PROFILE_API);

    if (

        !currentUser.is_active ||

        !["ADMIN", "MANAGER", "SALES_STAFF"]
            .includes(currentUser.role)

    ) {

        throw new Error("Access denied");

    }

    document.getElementById("stockOutLink").hidden =

        !["ADMIN", "MANAGER"].includes(currentUser.role);

}


// ======================================
// 8. FORMAT CURRENCY
// ======================================

function formatCurrency(value) {

    return Number(value).toLocaleString(
        "en-IN",
        {
            style: "currency",
            currency: "INR"
        }
    );

}


// ======================================
// 9. CREATE TABLE CELL
// ======================================

function createCell(value) {

    const cell = document.createElement("td");

    cell.textContent = String(value ?? "");

    return cell;

}


// ======================================
// 10. CREATE ACTION BUTTON
// ======================================

function createActionButton(
    label,
    handler,
    className = ""
) {

    const button = document.createElement("button");

    button.type = "button";

    button.textContent = label;

    button.className = className;

    button.addEventListener("click", function () {

        handler(button);

    });

    return button;

}


// ======================================
// 11. VIEW SALES ORDER
// ======================================

async function viewSalesOrder(orderId) {

    try {

        const order = await apiRequest(
            `${SALES_API}/${orderId}`
        );

        document.getElementById("detailsHeading").textContent =

            `${order.order_number} | ${order.status}`;

        detailsTable.replaceChildren();

        order.items.forEach(function (item) {

            const row = document.createElement("tr");

            row.append(

                createCell(item.product_name),

                createCell(item.ordered_quantity),

                createCell(item.dispatched_quantity),

                createCell(item.pending_quantity),

                createCell(formatCurrency(item.unit_price)),

                createCell(formatCurrency(item.line_total))

            );

            detailsTable.appendChild(row);

        });

        detailsSection.hidden = false;

        detailsSection.scrollIntoView({
            behavior: "smooth"
        });

    } catch (error) {

        showMessage(error.message, "error");

    }

}


// ======================================
// 12. CONFIRM SALES ORDER
// ======================================

async function confirmSalesOrder(orderId, button) {

    if (isUpdating || isLoading) {

        return;

    }

    if (!confirm("Confirm order and reserve inventory?")) {

        return;

    }

    isUpdating = true;

    button.disabled = true;

    try {

        await apiRequest(

            `${SALES_API}/${orderId}/confirm`,

            "PATCH"

        );

        showMessage(

            "Sales order confirmed. Stock reserved.",

            "success"

        );

        detailsSection.hidden = true;

        await loadSalesOrders();

    } catch (error) {

        showMessage(error.message, "error");

    } finally {

        isUpdating = false;

        button.disabled = false;

    }

}


// ======================================
// 13. CANCEL SALES ORDER
// ======================================

async function cancelSalesOrder(orderId, button) {

    if (isUpdating || isLoading) {

        return;

    }

    if (!confirm("Cancel this sales order?")) {

        return;

    }

    isUpdating = true;

    button.disabled = true;

    try {

        await apiRequest(

            `${SALES_API}/${orderId}/cancel`,

            "PATCH"

        );

        showMessage(

            "Order cancelled successfully",

            "success"

        );

        detailsSection.hidden = true;

        await loadSalesOrders();

    } catch (error) {

        showMessage(error.message, "error");

    } finally {

        isUpdating = false;

        button.disabled = false;

    }

}


// ======================================
// 14. RENDER SALES ORDERS
// ======================================

function renderSalesOrders(orders) {

    ordersTable.replaceChildren();

    orders.forEach(function (order) {

        const row = document.createElement("tr");

        row.append(

            createCell(order.order_number),

            createCell(order.customer_name),

            createCell(order.warehouse_name),

            createCell(order.order_date),

            createCell(formatCurrency(order.total_amount)),

            createCell(order.status)

        );

        const actions = document.createElement("td");

        actions.appendChild(

            createActionButton(

                "View",

                () => viewSalesOrder(order.id)

            )

        );

        if (order.status === "DRAFT") {

            const editLink = document.createElement("a");

            editLink.href = `new_order.html?edit=${order.id}`;

            editLink.textContent = "Edit";

            editLink.className = "button secondary";

            actions.appendChild(editLink);

            actions.appendChild(

                createActionButton(

                    "Confirm",

                    button => confirmSalesOrder(order.id, button),

                    "success"

                )

            );

        }

        if (["DRAFT", "CONFIRMED"].includes(order.status)) {

            actions.appendChild(

                createActionButton(

                    "Cancel",

                    button => cancelSalesOrder(order.id, button),

                    "danger"

                )

            );

        }

        if (

            ["ADMIN", "MANAGER"].includes(currentUser.role) &&

            ["CONFIRMED", "PARTIALLY_DISPATCHED"]
                .includes(order.status)

        ) {

            const link = document.createElement("a");

            link.href =

                `../stock_out/stock_out.html?order_id=${order.id}`;

            link.textContent = "Dispatch";

            link.className = "button success";

            actions.appendChild(link);

        }

        row.appendChild(actions);

        ordersTable.appendChild(row);

    });

}


// ======================================
// 15. LOAD SALES ORDERS
// ======================================

async function loadSalesOrders() {

    if (isLoading) {

        return;

    }

    isLoading = true;

    statusFilter.disabled = true;

    previousButton.disabled = true;

    nextButton.disabled = true;

    tableStatus.textContent = "Loading sales orders...";

    try {

        const parameters = new URLSearchParams({

            page: currentPage,

            page_size: PAGE_SIZE

        });

        if (statusFilter.value) {

            parameters.set(
                "status",
                statusFilter.value
            );

        }

        const data = await apiRequest(

            `${SALES_API}?${parameters}`

        );

        totalRecords = data.total;

        const maxPages = Math.max(
            1,
            Math.ceil(totalRecords / PAGE_SIZE)
        );

        if (currentPage > maxPages) {

            currentPage = maxPages;
            isLoading = false;
            return await loadSalesOrders();

        }

        renderSalesOrders(data.items);

        tableStatus.textContent = data.items.length

            ? `${totalRecords} sales orders`

            : "No sales orders found";

    } catch (error) {

        ordersTable.replaceChildren();

        totalRecords = 0;

        tableStatus.textContent = "Unable to load orders";

        showMessage(error.message, "error");

    } finally {

        isLoading = false;

        statusFilter.disabled = false;

        const pages = Math.max(

            1,

            Math.ceil(totalRecords / PAGE_SIZE)

        );

        pageInfo.textContent =

            `Page ${currentPage} of ${pages}`;

        previousButton.disabled = currentPage <= 1;

        nextButton.disabled = currentPage >= pages;

    }

}


// ======================================
// 16. EVENT LISTENERS
// ======================================

statusFilter.addEventListener("change", function () {

    currentPage = 1;

    loadSalesOrders();

});

document.getElementById("refreshButton")

    .addEventListener("click", loadSalesOrders);

previousButton.addEventListener("click", function () {

    if (currentPage > 1 && !isLoading) {

        currentPage--;

        loadSalesOrders();

    }

});

nextButton.addEventListener("click", function () {

    if (

        currentPage < Math.ceil(totalRecords / PAGE_SIZE) &&

        !isLoading

    ) {

        currentPage++;

        loadSalesOrders();

    }

});

document.getElementById("closeDetailsButton")

    .addEventListener("click", function () {

        detailsSection.hidden = true;

    });

document.getElementById("logoutButton")

    .addEventListener("click", logout);


// ======================================
// 17. INITIALIZE SALES MODULE
// ======================================

async function initializeSalesOrders() {

    try {

        await verifySession();

        document.getElementById("loadingSection").hidden = true;

        document.getElementById("appContent").hidden = false;

        await loadSalesOrders();

    } catch (error) {

        const loadingSection = document.getElementById("loadingSection");
        loadingSection.replaceChildren();
        const errSpan = document.createElement("span");
        errSpan.textContent = `${error.message} `;
        const backLink = document.createElement("a");
        backLink.href = "../dashboard/dashboard.html";
        backLink.textContent = "Back to Dashboard";
        loadingSection.append(errSpan, backLink);

    }

}

window.addEventListener("pageshow", function (event) {

    if (event.persisted) {

        window.location.reload();

    }

});

initializeSalesOrders();