// ======================================
// 1. API CONFIGURATION
// ======================================

const API_BASE_URL = window.STOCKFLOW_CONFIG.API_BASE_URL;

const PROFILE_API = `${API_BASE_URL}/auth/me`;

const PURCHASE_API = `${API_BASE_URL}/purchase-orders`;

const STOCK_IN_API = `${API_BASE_URL}/stock-in`;


// ======================================
// 2. GET HTML ELEMENTS
// ======================================

const loadingSection = document.getElementById("loadingSection");

const appContent = document.getElementById("appContent");

const receiptForm = document.getElementById("receiptForm");

const purchaseOrderSelect = document.getElementById("purchaseOrder");

const orderInformation = document.getElementById("orderInformation");

const pendingItems = document.getElementById("pendingItems");

const receiveButton = document.getElementById("receiveButton");

const retryButton = document.getElementById("retryButton");

const discardPendingButton = document.getElementById("discardPendingButton");

const deliveryReference = document.getElementById("deliveryReference");

const notes = document.getElementById("notes");

const receiptTable = document.getElementById("receiptTable");

const message = document.getElementById("message");

const previousButton = document.getElementById("previousButton");

const nextButton = document.getElementById("nextButton");


// ======================================
// 3. MODULE STATE
// ======================================

let purchaseOrders = [];

let currentUser = null;

let currentPage = 1;

let totalReceipts = 0;

let isSubmitting = false;

let isLoadingReceipts = false;

let pendingRequest = null;

let pendingLoadVersion = 0;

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

        method: method,

        headers: {

            "Authorization": `Bearer ${token}`

        },

        cache: "no-store",

        signal: AbortSignal.timeout(15000)

    };

    if (body !== null) {

        options.headers["Content-Type"] =

            "application/json";

        options.body = JSON.stringify(body);

    }

    if (idempotencyKey) {

        options.headers["Idempotency-Key"] =

            idempotencyKey;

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
// 8. LOAD PURCHASE ORDERS BY STATUS
// ======================================

async function loadOrdersByStatus(status) {

    const records = [];

    let page = 1;

    while (true) {

        const data = await apiRequest(

            `${PURCHASE_API}?status=${status}` +

            `&page=${page}&page_size=100`

        );

        records.push(...data.items);

        if (

            records.length >= data.total ||

            data.items.length === 0

        ) {

            return records;

        }

        page++;

    }

}


// ======================================
// 9. LOAD ELIGIBLE PURCHASE ORDERS
// ======================================

async function loadPurchaseOrders() {

    const [approved, partial] = await Promise.all([

        loadOrdersByStatus("APPROVED"),

        loadOrdersByStatus("PARTIALLY_RECEIVED")

    ]);

    purchaseOrders = [...approved, ...partial];

    const defaultOption = document.createElement("option");

    defaultOption.value = "";

    defaultOption.textContent = "Select Purchase Order";

    purchaseOrderSelect.replaceChildren(defaultOption);

    purchaseOrders.forEach(function (order) {

        const option = document.createElement("option");

        option.value = order.id;

        option.textContent =

            `${order.order_number} - ${order.supplier_name}`;

        purchaseOrderSelect.appendChild(option);

    });

}


// ======================================
// 10. CREATE TABLE CELL
// ======================================

function createCell(value) {

    const cell = document.createElement("td");

    cell.textContent = String(value ?? "");

    return cell;

}


// ======================================
// 11. RENDER PENDING ITEMS
// ======================================

function renderPendingItems(items) {

    pendingItems.replaceChildren();

    items.forEach(function (item) {

        const row = document.createElement("tr");

        row.append(

            createCell(item.product_name),

            createCell(item.ordered_quantity),

            createCell(item.received_quantity),

            createCell(item.pending_quantity)

        );

        const quantityCell = document.createElement("td");

        const input = document.createElement("input");

        input.type = "number";

        input.min = "0";

        input.max = item.pending_quantity;

        input.step = "1";

        input.value = "0";

        input.required = true;

        input.className = "receive-quantity";

        input.dataset.itemId =

            item.purchase_order_item_id;

        quantityCell.appendChild(input);

        row.appendChild(quantityCell);

        pendingItems.appendChild(row);

    });

    receiveButton.disabled = items.length === 0;

}


// ======================================
// 12. LOAD PENDING PURCHASE ITEMS
// ======================================

async function loadPendingItems() {

    const version = ++pendingLoadVersion;

    const orderId = purchaseOrderSelect.value;

    pendingItems.replaceChildren();

    receiveButton.disabled = true;

    orderInformation.textContent = "";

    if (!orderId) {

        return;

    }

    try {

        const order = purchaseOrders.find(

            record => String(record.id) === orderId

        );

        if (order) {

            orderInformation.textContent =

                `Supplier: ${order.supplier_name} | ` +

                `Warehouse: ${order.warehouse_name}`;

        }

        const items = await apiRequest(

            `${STOCK_IN_API}/purchase-orders/` +

            `${orderId}/pending-items`

        );

        if (version !== pendingLoadVersion) {

            return;

        }

        renderPendingItems(items);

    } catch (error) {

        if (version === pendingLoadVersion) {

            showMessage(error.message, "error");

        }

    }

}


// ======================================
// 13. BUILD STOCK RECEIPT REQUEST
// ======================================

function buildReceiptData() {

    const inputs = Array.from(

        pendingItems.querySelectorAll(".receive-quantity")

    );

    const items = [];

    inputs.forEach(function (input) {

        const quantity = Number(input.value);

        if (

            !Number.isInteger(quantity) ||

            quantity < 0 ||

            quantity > Number(input.max)

        ) {

            throw new Error("Invalid received quantity");

        }

        if (quantity > 0) {

            items.push({

                purchase_order_item_id:

                    Number(input.dataset.itemId),

                received_quantity: quantity

            });

        }

    });

    if (!purchaseOrderSelect.value) {

        throw new Error("Select a purchase order");

    }

    if (items.length === 0) {

        throw new Error(

            "Enter received quantity for at least one product"

        );

    }

    return {

        purchase_order_id: Number(purchaseOrderSelect.value),

        delivery_reference:

            deliveryReference.value.trim() || null,

        notes: notes.value.trim() || null,

        items: items

    };

}


// ======================================
// 14. SAVE PENDING RECEIPT REQUEST
// ======================================

function savePendingRequest(request) {

    pendingRequest = request;

    sessionStorage.setItem(

        `stockflow_receipt_${currentUser.id}`,

        JSON.stringify(request)

    );

}


// ======================================
// 15. CLEAR PENDING RECEIPT REQUEST
// ======================================

function clearPendingRequest() {

    pendingRequest = null;

    sessionStorage.removeItem(

        `stockflow_receipt_${currentUser.id}`

    );

}


// ======================================
// 16. LOCK RECEIPT FORM
// ======================================

function lockReceiptForm(locked) {

    purchaseOrderSelect.disabled = locked;

    deliveryReference.disabled = locked;

    notes.disabled = locked;

    pendingItems.querySelectorAll("input")

        .forEach(function (input) {

            input.disabled = locked;

        });

    receiveButton.disabled =

        locked || pendingItems.rows.length === 0;

}


// ======================================
// 17. CREATE STOCK RECEIPT
// ======================================

async function createStockReceipt(request) {

    return apiRequest(

        STOCK_IN_API,

        "POST",

        request.data,

        request.key

    );

}


// ======================================
// 18. SUBMIT PENDING RECEIPT
// ======================================

async function submitPendingReceipt() {

    if (isSubmitting || !pendingRequest) {

        return;

    }

    isSubmitting = true;

    lockReceiptForm(true);

    retryButton.disabled = true;

    receiveButton.textContent = "Receiving...";

    try {

        const receipt = await createStockReceipt(

            pendingRequest

        );

        clearPendingRequest();

        retryButton.hidden = true;
        discardPendingButton.hidden = true;

        showMessage(

            `${receipt.receipt_number} created successfully. ` +

            "Inventory updated.",

            "success"

        );

        receiptForm.reset();

        pendingItems.replaceChildren();

        orderInformation.textContent = "";

        lockReceiptForm(false);

        currentPage = 1;

        // Refresh data after successful transaction
        await Promise.all([

            loadPurchaseOrders(),

            loadReceipts()

        ]);

    } catch (error) {

        // Receipt request was explicitly rejected
        if (

            pendingRequest &&

            [400, 403, 404, 409, 422].includes(error.status)

        ) {

            clearPendingRequest();

            retryButton.hidden = true;
            discardPendingButton.hidden = true;

            lockReceiptForm(false);

            showMessage(error.message, "error");

            await loadPendingItems();

        } else if (pendingRequest) {

            // Network failure: outcome may be unknown.
            // Keep the same request and idempotency key.
            retryButton.hidden = false;
            discardPendingButton.hidden = false;

            showMessage(

                "Receipt outcome is uncertain. " +

                "Retry the same receipt without creating " +

                "a new request.",

                "error"

            );

        } else {

            showMessage(

                "Receipt saved, but refresh failed: " +

                error.message,

                "error"

            );

        }

    } finally {

        isSubmitting = false;

        retryButton.disabled = false;

        receiveButton.textContent = "Receive Stock";

    }

}


// ======================================
// 19. HANDLE RECEIPT FORM SUBMISSION
// ======================================

async function handleReceiptSubmit(event) {

    event.preventDefault();

    if (isSubmitting || pendingRequest) {

        return;

    }

    try {

        const data = buildReceiptData();

        if (!confirm("Receive these quantities into inventory?")) {

            return;

        }

        // Save request before sending it to backend
        savePendingRequest({

            key: crypto.randomUUID(),

            data: data

        });

        await submitPendingReceipt();

    } catch (error) {

        showMessage(error.message, "error");

    }

}


// ======================================
// 20. RENDER RECEIPT HISTORY
// ======================================

function renderReceipts(receipts) {

    receiptTable.replaceChildren();

    receipts.forEach(function (receipt) {

        const row = document.createElement("tr");

        const products = receipt.items.map(

            item =>

                `${item.product_name}: ${item.received_quantity}`

        ).join(", ");

        row.append(

            createCell(receipt.receipt_number),

            createCell(receipt.order_number),

            createCell(receipt.warehouse_name),

            createCell(products),

            createCell(

                new Date(receipt.received_at)

                    .toLocaleString("en-IN")

            )

        );

        receiptTable.appendChild(row);

    });

}


// ======================================
// 21. LOAD STOCK RECEIPT HISTORY
// ======================================

async function loadReceipts() {

    if (isLoadingReceipts) {

        return;

    }

    isLoadingReceipts = true;

    previousButton.disabled = true;

    nextButton.disabled = true;

    const tableStatus = document.getElementById("tableStatus");

    try {

        const data = await apiRequest(

            `${STOCK_IN_API}?page=${currentPage}` +

            `&page_size=${PAGE_SIZE}`

        );

        totalReceipts = data.total;

        const maxPages = Math.max(
            1,
            Math.ceil(totalReceipts / PAGE_SIZE)
        );

        if (currentPage > maxPages) {

            currentPage = maxPages;
            isLoadingReceipts = false;
            return await loadReceipts();

        }

        renderReceipts(data.items);

        tableStatus.textContent = data.items.length

            ? `${totalReceipts} stock receipts`

            : "No stock receipts found";

    } catch (error) {

        receiptTable.replaceChildren();

        totalReceipts = 0;

        tableStatus.textContent = "Unable to load receipts";

        showMessage(error.message, "error");

    } finally {

        isLoadingReceipts = false;

        const totalPages = Math.max(

            1,

            Math.ceil(totalReceipts / PAGE_SIZE)

        );

        document.getElementById("pageInfo").textContent =

            `Page ${currentPage} of ${totalPages}`;

        previousButton.disabled = currentPage <= 1;

        nextButton.disabled = currentPage >= totalPages;

    }

}


// ======================================
// 22. EVENT LISTENERS
// ======================================

purchaseOrderSelect.addEventListener(

    "change",

    loadPendingItems

);

receiptForm.addEventListener(

    "submit",

    handleReceiptSubmit

);

retryButton.addEventListener(

    "click",

    submitPendingReceipt

);

discardPendingButton.addEventListener(

    "click",

    async function () {

        clearPendingRequest();

        retryButton.hidden = true;
        discardPendingButton.hidden = true;

        lockReceiptForm(false);

        showMessage(
            "Pending receipt request discarded.",
            "success"
        );

        await loadPendingItems();

    }

);

document.getElementById("refreshButton")

    .addEventListener("click", loadReceipts);

previousButton.addEventListener("click", function () {

    if (currentPage > 1 && !isLoadingReceipts) {

        currentPage--;

        loadReceipts();

    }

});

nextButton.addEventListener("click", function () {

    if (

        currentPage < Math.ceil(totalReceipts / PAGE_SIZE)

        && !isLoadingReceipts

    ) {

        currentPage++;

        loadReceipts();

    }

});

document.getElementById("logoutButton")

    .addEventListener("click", logout);


// ======================================
// 23. INITIALIZE STOCK IN MODULE
// ======================================

async function initializeStockIn() {

    try {

        await verifySession();

        loadingSection.hidden = true;

        appContent.hidden = false;

        await Promise.all([

            loadPurchaseOrders(),

            loadReceipts()

        ]);

        // Restore unfinished receipt request
        const savedRequest = sessionStorage.getItem(

            `stockflow_receipt_${currentUser.id}`

        );

        if (savedRequest) {

            try {

                const parsedRequest = JSON.parse(savedRequest);

                if (parsedRequest && parsedRequest.key && parsedRequest.data) {

                    pendingRequest = parsedRequest;

                    if (parsedRequest.data.purchase_order_id) {
                        purchaseOrderSelect.value = String(parsedRequest.data.purchase_order_id);
                        if (purchaseOrderSelect.value) {
                            await loadPendingItems();
                        }
                    }

                    deliveryReference.value = parsedRequest.data.delivery_reference || "";
                    notes.value = parsedRequest.data.notes || "";

                    lockReceiptForm(true);

                    retryButton.hidden = false;
                    discardPendingButton.hidden = false;

                    showMessage(
                        "An unfinished receipt request exists. " +
                        "Retry it or discard it before receiving new stock.",
                        "error"
                    );

                    return;

                }

                clearPendingRequest();

            } catch {

                clearPendingRequest();

            }

        }

        // Read purchase order ID from navigation URL
        const parameters = new URLSearchParams(

            window.location.search

        );

        const orderId = parameters.get("order_id");

        if (orderId) {

            purchaseOrderSelect.value = orderId;

            if (!purchaseOrderSelect.value) {

                showMessage(
                    "Selected purchase order is not eligible or available for receiving.",
                    "error"
                );

            } else {

                await loadPendingItems();

            }

        }

    } catch (error) {

        if (appContent.hidden) {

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

initializeStockIn();