// ======================================
// 1. API CONFIGURATION
// ======================================

const API_BASE_URL = window.STOCKFLOW_CONFIG.API_BASE_URL;

const PROFILE_API = `${API_BASE_URL}/auth/me`;

const STOCK_OUT_API = `${API_BASE_URL}/stock-out`;


// ======================================
// 2. GET HTML ELEMENTS
// ======================================

const dispatchForm = document.getElementById("dispatchForm");

const salesOrderSelect = document.getElementById("salesOrder");

const pendingItems = document.getElementById("pendingItems");

const orderInformation = document.getElementById("orderInformation");

const deliveryReference = document.getElementById("deliveryReference");

const notes = document.getElementById("notes");

const dispatchButton = document.getElementById("dispatchButton");

const retryButton = document.getElementById("retryButton");

const discardPendingButton = document.getElementById("discardPendingButton");

const dispatchTable = document.getElementById("dispatchTable");

const message = document.getElementById("message");

const previousButton = document.getElementById("previousButton");

const nextButton = document.getElementById("nextButton");


// ======================================
// 3. MODULE STATE
// ======================================

let currentUser = null;

let salesOrders = [];

let pendingRequest = null;

let isSubmitting = false;

let isLoading = false;

let currentPage = 1;

let totalRecords = 0;

let loadVersion = 0;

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

async function apiRequest(

    url,

    method = "GET",

    body = null,

    idempotencyKey = null

) {

    const token = sessionStorage.getItem("access_token");

    if (!token) {

        logout();

        throw new Error("Authentication required");

    }

    const options = {

        method,

        headers: {

            Authorization: `Bearer ${token}`

        },

        cache: "no-store",

        signal: AbortSignal.timeout(15000)

    };

    if (body !== null) {

        options.headers["Content-Type"] = "application/json";

        options.body = JSON.stringify(body);

    }

    if (idempotencyKey) {

        options.headers["Idempotency-Key"] = idempotencyKey;

    }

    const response = await fetch(url, options);

    if (
        response.status === 401 ||
        (url === PROFILE_API && response.status === 403)
    ) {

        logout();

        throw new Error("Session expired");

    }

    const data = await response.json().catch(() => null);

    if (!response.ok) {

        const error = new Error(

            data && typeof data.detail === "string"

                ? data.detail

                : `Request failed (${response.status})`

        );

        error.status = response.status;

        throw error;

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

        !["ADMIN", "MANAGER", "WAREHOUSE_STAFF"]
            .includes(currentUser.role)

    ) {

        throw new Error("Access denied");

    }

}


// ======================================
// 8. LOAD ELIGIBLE SALES ORDERS
// ======================================

async function loadSalesOrders() {

    const records = [];

    let page = 1;

    while (true) {

        const data = await apiRequest(

            `${STOCK_OUT_API}/eligible-orders` +

            `?page=${page}&page_size=100`

        );

        records.push(...data.items);

        if (

            records.length >= data.total ||

            data.items.length === 0

        ) {

            break;

        }

        page++;

    }

    salesOrders = records;

    const option = document.createElement("option");

    option.value = "";

    option.textContent = "Select Sales Order";

    salesOrderSelect.replaceChildren(option);

    salesOrders.forEach(function (order) {

        const option = document.createElement("option");

        option.value = order.id;

        option.textContent =

            `${order.order_number} - ${order.customer_name}`;

        salesOrderSelect.appendChild(option);

    });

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
// 10. RENDER PENDING DISPATCH ITEMS
// ======================================

function renderPendingItems(items) {

    pendingItems.replaceChildren();

    items.forEach(function (item) {

        const row = document.createElement("tr");

        row.append(

            createCell(item.product_name),

            createCell(item.ordered_quantity),

            createCell(item.dispatched_quantity),

            createCell(item.pending_quantity)

        );

        const cell = document.createElement("td");

        const input = document.createElement("input");

        input.type = "number";

        input.min = "0";

        input.max = item.pending_quantity;

        input.step = "1";

        input.value = "0";

        input.required = true;

        input.className = "dispatch-quantity";

        input.dataset.itemId = item.sales_order_item_id;

        cell.appendChild(input);

        row.appendChild(cell);

        pendingItems.appendChild(row);

    });

    dispatchButton.disabled =

        items.length === 0 || pendingRequest !== null;

}


// ======================================
// 11. LOAD PENDING ITEMS
// ======================================

async function loadPendingItems() {

    const version = ++loadVersion;

    const orderId = salesOrderSelect.value;

    pendingItems.replaceChildren();

    dispatchButton.disabled = true;

    orderInformation.textContent = "";

    if (!orderId) {

        return;

    }

    try {

        const order = salesOrders.find(

            record => String(record.id) === orderId

        );

        if (order) {

            orderInformation.textContent =

                `Customer: ${order.customer_name} | ` +

                `Warehouse: ${order.warehouse_name}`;

        }

        const items = await apiRequest(

            `${STOCK_OUT_API}/sales-orders/` +

            `${orderId}/pending-items`

        );

        if (version !== loadVersion) {

            return;

        }

        renderPendingItems(items);

    } catch (error) {

        if (version === loadVersion) {

            showMessage(error.message, "error");

        }

    }

}


// ======================================
// 12. BUILD DISPATCH REQUEST
// ======================================

function buildDispatchData() {

    if (!salesOrderSelect.value) {

        throw new Error("Select a sales order");

    }

    const items = [];

    pendingItems.querySelectorAll(".dispatch-quantity")

        .forEach(function (input) {

            const quantity = Number(input.value);

            if (

                !Number.isInteger(quantity) ||

                quantity < 0 ||

                quantity > Number(input.max)

            ) {

                throw new Error("Invalid dispatch quantity");

            }

            if (quantity > 0) {

                items.push({

                    sales_order_item_id: Number(
                        input.dataset.itemId
                    ),

                    dispatched_quantity: quantity

                });

            }

        });

    if (items.length === 0) {

        throw new Error(
            "Enter quantity for at least one product"
        );

    }

    return {

        sales_order_id: Number(salesOrderSelect.value),

        delivery_reference:

            deliveryReference.value.trim() || null,

        notes: notes.value.trim() || null,

        items

    };

}


// ======================================
// 13. PENDING REQUEST STORAGE
// ======================================

function savePendingRequest(request) {

    sessionStorage.setItem(

        `stockflow_dispatch_${currentUser.id}`,

        JSON.stringify(request)

    );

    pendingRequest = request;

}

function clearPendingRequest() {

    sessionStorage.removeItem(

        `stockflow_dispatch_${currentUser.id}`

    );

    pendingRequest = null;

}


// ======================================
// 14. LOCK DISPATCH FORM
// ======================================

function lockDispatchForm(locked) {

    salesOrderSelect.disabled = locked;

    deliveryReference.disabled = locked;

    notes.disabled = locked;

    pendingItems.querySelectorAll("input")

        .forEach(function (input) {

            input.disabled = locked;

        });

    dispatchButton.disabled =

        locked || pendingItems.rows.length === 0;

}


// ======================================
// 15. CREATE STOCK DISPATCH
// ======================================

async function createStockDispatch(request) {

    return apiRequest(

        STOCK_OUT_API,

        "POST",

        request.data,

        request.key

    );

}


// ======================================
// 16. SUBMIT DISPATCH REQUEST
// ======================================

async function submitPendingDispatch() {

    if (isSubmitting || !pendingRequest) {

        return;

    }

    isSubmitting = true;

    lockDispatchForm(true);

    retryButton.disabled = true;

    dispatchButton.textContent = "Dispatching...";

    try {

        const dispatch = await createStockDispatch(
            pendingRequest
        );

        clearPendingRequest();

        retryButton.hidden = true;
        discardPendingButton.hidden = true;

        showMessage(

            `${dispatch.dispatch_number} saved. Inventory updated.`,

            "success"

        );

        dispatchForm.reset();

        pendingItems.replaceChildren();

        orderInformation.textContent = "";

        lockDispatchForm(false);

        currentPage = 1;

        await Promise.all([

            loadSalesOrders(),

            loadDispatches()

        ]);

    } catch (error) {

        if (

            pendingRequest &&

            [400, 403, 404, 409, 422].includes(error.status)

        ) {

            clearPendingRequest();

            retryButton.hidden = true;
            discardPendingButton.hidden = true;

            lockDispatchForm(false);

            showMessage(error.message, "error");

            await loadPendingItems();

        } else if (pendingRequest) {

            retryButton.hidden = false;
            discardPendingButton.hidden = false;

            showMessage(

                "Dispatch outcome is uncertain. Retry the same request.",

                "error"

            );

        } else {

            showMessage(

                "Dispatch saved, but refresh failed: " + error.message,

                "error"

            );

        }

    } finally {

        isSubmitting = false;

        retryButton.disabled = false;

        dispatchButton.textContent = "Dispatch Stock";

    }

}


// ======================================
// 17. HANDLE DISPATCH SUBMISSION
// ======================================

async function handleDispatchSubmit(event) {

    event.preventDefault();

    if (isSubmitting || pendingRequest) {

        return;

    }

    try {

        const data = buildDispatchData();

        if (!confirm("Dispatch these products to customer?")) {

            return;

        }

        savePendingRequest({

            key: crypto.randomUUID(),

            data

        });

        await submitPendingDispatch();

    } catch (error) {

        showMessage(error.message, "error");

    }

}


// ======================================
// 18. RENDER DISPATCH HISTORY
// ======================================

function renderDispatches(dispatches) {

    dispatchTable.replaceChildren();

    dispatches.forEach(function (dispatch) {

        const row = document.createElement("tr");

        const products = dispatch.items.map(

            item =>

                `${item.product_name}: ${item.dispatched_quantity}`

        ).join(", ");

        row.append(

            createCell(dispatch.dispatch_number),

            createCell(dispatch.order_number),

            createCell(dispatch.warehouse_name),

            createCell(products),

            createCell(

                new Date(dispatch.dispatched_at)

                    .toLocaleString("en-IN")

            )

        );

        dispatchTable.appendChild(row);

    });

}


// ======================================
// 19. LOAD DISPATCH HISTORY
// ======================================

async function loadDispatches() {

    if (isLoading) {

        return;

    }

    isLoading = true;

    previousButton.disabled = true;

    nextButton.disabled = true;

    const tableStatus = document.getElementById("tableStatus");

    try {

        const data = await apiRequest(

            `${STOCK_OUT_API}?page=${currentPage}` +

            `&page_size=${PAGE_SIZE}`

        );

        totalRecords = data.total;

        const maxPages = Math.max(
            1,
            Math.ceil(totalRecords / PAGE_SIZE)
        );

        if (currentPage > maxPages) {

            currentPage = maxPages;
            isLoading = false;
            return await loadDispatches();

        }

        renderDispatches(data.items);

        tableStatus.textContent = data.items.length

            ? `${totalRecords} dispatch records`

            : "No dispatch records found";

    } catch (error) {

        dispatchTable.replaceChildren();

        totalRecords = 0;

        tableStatus.textContent = "Unable to load dispatches";

        showMessage(error.message, "error");

    } finally {

        isLoading = false;

        const pages = Math.max(

            1,

            Math.ceil(totalRecords / PAGE_SIZE)

        );

        document.getElementById("pageInfo").textContent =

            `Page ${currentPage} of ${pages}`;

        previousButton.disabled = currentPage <= 1;

        nextButton.disabled = currentPage >= pages;

    }

}


// ======================================
// 20. EVENT LISTENERS
// ======================================

salesOrderSelect.addEventListener(
    "change",
    loadPendingItems
);

dispatchForm.addEventListener(
    "submit",
    handleDispatchSubmit
);

retryButton.addEventListener(
    "click",
    submitPendingDispatch
);

discardPendingButton.addEventListener(
    "click",
    async function () {

        clearPendingRequest();

        retryButton.hidden = true;
        discardPendingButton.hidden = true;

        lockDispatchForm(false);

        showMessage(
            "Pending dispatch request discarded.",
            "success"
        );

        await loadPendingItems();

    }
);

document.getElementById("refreshButton")

    .addEventListener("click", loadDispatches);

previousButton.addEventListener("click", function () {

    if (currentPage > 1 && !isLoading) {

        currentPage--;

        loadDispatches();

    }

});

nextButton.addEventListener("click", function () {

    if (

        currentPage < Math.ceil(totalRecords / PAGE_SIZE) &&

        !isLoading

    ) {

        currentPage++;

        loadDispatches();

    }

});

document.getElementById("logoutButton")

    .addEventListener("click", logout);


// ======================================
// 21. INITIALIZE STOCK OUT MODULE
// ======================================

async function initializeStockOut() {

    try {

        await verifySession();

        const saved = sessionStorage.getItem(

            `stockflow_dispatch_${currentUser.id}`

        );

        if (saved) {

            try {

                const parsed = JSON.parse(saved);

                if (parsed && parsed.key && parsed.data) {

                    pendingRequest = parsed;

                } else {

                    clearPendingRequest();

                }

            } catch {

                clearPendingRequest();

            }

        }

        document.getElementById("loadingSection").hidden = true;

        document.getElementById("appContent").hidden = false;

        await Promise.all([

            loadSalesOrders(),

            loadDispatches()

        ]);

        if (pendingRequest) {

            if (pendingRequest.data.sales_order_id) {
                salesOrderSelect.value = String(pendingRequest.data.sales_order_id);
                if (salesOrderSelect.value) {
                    await loadPendingItems();
                }
            }

            deliveryReference.value = pendingRequest.data.delivery_reference || "";
            notes.value = pendingRequest.data.notes || "";

            lockDispatchForm(true);

            retryButton.hidden = false;
            discardPendingButton.hidden = false;

            showMessage(
                "An unfinished dispatch exists. Retry the same request or discard it.",
                "error"
            );

            return;

        }

        const parameters = new URLSearchParams(
            window.location.search
        );

        const orderId = parameters.get("order_id");

        if (orderId) {

            salesOrderSelect.value = orderId;

            if (!salesOrderSelect.value) {

                showMessage(
                    "Selected sales order is not eligible or available for dispatch.",
                    "error"
                );

            } else {

                await loadPendingItems();

            }

        }

    } catch (error) {

        if (document.getElementById("appContent").hidden) {

            const loadingSection = document.getElementById("loadingSection");
            loadingSection.replaceChildren();
            const errSpan = document.createElement("span");
            errSpan.textContent = `${error.message} `;
            const backLink = document.createElement("a");
            backLink.href = "../dashboard/dashboard.html";
            backLink.textContent = "Back to Dashboard";
            loadingSection.append(errSpan, backLink);

        } else {

            showMessage(error.message, "error");

        }

    }

}

window.addEventListener("pageshow", function (event) {

    if (event.persisted) {

        window.location.reload();

    }

});

initializeStockOut();