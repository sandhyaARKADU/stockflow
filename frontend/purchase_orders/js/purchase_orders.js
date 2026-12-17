// ======================================
// 1. BACKEND API CONFIGURATION
// ======================================

const API_BASE_URL = window.STOCKFLOW_CONFIG.API_BASE_URL;

const PROFILE_API = `${API_BASE_URL}/auth/me`;

const PURCHASE_API = `${API_BASE_URL}/purchase-orders`;

const SUPPLIER_API = `${API_BASE_URL}/suppliers`;

const WAREHOUSE_API = `${API_BASE_URL}/warehouses`;

const PRODUCT_API = `${API_BASE_URL}/products`;


// ======================================
// 2. GET HTML ELEMENTS
// ======================================

const loadingSection = document.getElementById("loadingSection");

const appContent = document.getElementById("appContent");

const createSection = document.getElementById("createSection");

const purchaseForm = document.getElementById("purchaseForm");

const supplierSelect = document.getElementById("supplier");

const warehouseSelect = document.getElementById("warehouse");

const orderDate = document.getElementById("orderDate");

const deliveryDate = document.getElementById("deliveryDate");

const notes = document.getElementById("notes");

const purchaseItems = document.getElementById("purchaseItems");

const totalAmount = document.getElementById("totalAmount");

const addItemButton = document.getElementById("addItemButton");

const submitButton = document.getElementById("submitButton");

const cancelEditButton = document.getElementById("cancelEditButton");

const formTitle = document.getElementById("formTitle");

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

let products = [];

let currentUser = null;

let editingOrderId = null;

let currentPage = 1;

let totalRecords = 0;

let isSubmitting = false;

let isLoadingOrders = false;

let isStatusUpdating = false;

let masterDataReady = false;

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

function canManagePurchases() {

    return ["ADMIN", "MANAGER"].includes(
        currentUser?.role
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
// 6. API REQUEST FUNCTION
// ======================================

async function apiRequest(
    url,
    method = "GET",
    body = null
) {

    const token = sessionStorage.getItem(
        "access_token"
    );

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

        !["ADMIN", "MANAGER", "WAREHOUSE_STAFF"]
            .includes(currentUser.role)

    ) {

        throw new Error("Access denied");

    }

    document.getElementById(
        "currentUser"
    ).textContent =

        `${currentUser.name} (${currentUser.role})`;

}


// ======================================
// 8. LOAD ALL MASTER RECORDS
// ======================================

async function loadMasterRecords(url) {

    let page = 1;

    const records = [];

    while (true) {

        const data = await apiRequest(

            `${url}?page=${page}&page_size=100`

        );

        if (Array.isArray(data)) {

            return data;

        }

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
// 9. CREATE DROPDOWN OPTION
// ======================================

function createOption(value, label) {

    const option = document.createElement("option");

    option.value = value;

    option.textContent = label;

    return option;

}


// ======================================
// 10. LOAD SUPPLIERS
// ======================================

async function loadSuppliers() {

    const suppliers = await loadMasterRecords(
        SUPPLIER_API
    );

    supplierSelect.replaceChildren(

        createOption("", "Select Supplier")

    );

    suppliers.filter(
        supplier => supplier.is_active
    ).forEach(function (supplier) {

        supplierSelect.appendChild(

            createOption(
                supplier.id,
                supplier.company_name
            )

        );

    });

}


// ======================================
// 11. LOAD WAREHOUSES
// ======================================

async function loadWarehouses() {

    const warehouses = await loadMasterRecords(
        WAREHOUSE_API
    );

    warehouseSelect.replaceChildren(

        createOption("", "Select Warehouse")

    );

    warehouses.filter(
        warehouse => warehouse.is_active
    ).forEach(function (warehouse) {

        warehouseSelect.appendChild(

            createOption(
                warehouse.id,
                warehouse.warehouse_name
            )

        );

    });

}


// ======================================
// 12. LOAD PRODUCTS
// ======================================

async function loadProducts() {

    products = await loadMasterRecords(
        PRODUCT_API
    );

    products = products.filter(
        product => product.is_active
    );

}


// ======================================
// 13. FORMAT CURRENCY
// ======================================

function formatCurrency(amount) {

    return Number(amount).toLocaleString(

        "en-IN",

        {

            style: "currency",

            currency: "INR"

        }

    );

}


// ======================================
// 14. CREATE TABLE CELL
// ======================================

function createCell(value) {

    const cell = document.createElement("td");

    cell.textContent = String(value ?? "");

    return cell;

}


// ======================================
// 15. ADD PURCHASE ORDER ITEM
// ======================================

function addOrderItem(item = null) {

    if (purchaseItems.rows.length >= 100) {

        showMessage(
            "Maximum 100 products allowed",
            "error"
        );

        return;

    }

    const row = document.createElement("tr");

    // Product dropdown
    const productCell = document.createElement("td");

    const productSelect = document.createElement("select");

    productSelect.className = "product-select";

    productSelect.required = true;

    productSelect.appendChild(

        createOption("", "Select Product")

    );

    products.forEach(function (product) {

        productSelect.appendChild(

            createOption(

                product.id,

                `${product.sku} - ${product.product_name}`

            )

        );

    });

    productCell.appendChild(productSelect);

    // Quantity input
    const quantityCell = document.createElement("td");

    const quantityInput = document.createElement("input");

    quantityInput.type = "number";

    quantityInput.className = "quantity-input";

    quantityInput.min = "1";

    quantityInput.max = "1000000";

    quantityInput.step = "1";

    quantityInput.required = true;

    quantityInput.value = item?.ordered_quantity ?? 1;

    quantityCell.appendChild(quantityInput);

    // Purchase price input
    const priceCell = document.createElement("td");

    const priceInput = document.createElement("input");

    priceInput.type = "number";

    priceInput.className = "price-input";

    priceInput.min = "0";

    priceInput.max = "9999999999.99";

    priceInput.step = "0.01";

    priceInput.required = true;

    priceInput.value = item?.unit_price ?? "";

    priceCell.appendChild(priceInput);

    // Line total
    const lineTotal = createCell("₹0.00");

    lineTotal.className = "line-total";

    // Remove button
    const actionCell = document.createElement("td");

    const removeButton = document.createElement("button");

    removeButton.type = "button";

    removeButton.textContent = "Remove";

    removeButton.className = "danger";

    removeButton.addEventListener("click", function () {

        removeOrderItem(row);

    });

    actionCell.appendChild(removeButton);

    // Append all cells
    row.append(

        productCell,

        quantityCell,

        priceCell,

        lineTotal,

        actionCell

    );

    purchaseItems.appendChild(row);

    if (item) {

        const targetId = String(item.product_id);
        if (!Array.from(productSelect.options).some(opt => opt.value === targetId)) {
            const inactiveOption = createOption(
                targetId,
                `${item.product_name || "Product #" + targetId} (Inactive)`
            );
            inactiveOption.disabled = true;
            productSelect.appendChild(inactiveOption);
        }
        productSelect.value = targetId;

    }

    // Load selected product purchase price
    productSelect.addEventListener("change", function () {

        const product = products.find(

            record => String(record.id) === productSelect.value

        );

        priceInput.value = product?.purchase_price ?? "";

        calculateOrderTotal();

    });

    quantityInput.addEventListener(
        "input",
        calculateOrderTotal
    );

    priceInput.addEventListener(
        "input",
        calculateOrderTotal
    );

    calculateOrderTotal();

}


// ======================================
// 16. REMOVE PURCHASE ORDER ITEM
// ======================================

function removeOrderItem(row) {

    row.remove();

    calculateOrderTotal();

}


// ======================================
// 17. CALCULATE ORDER TOTAL
// ======================================

function removeTemporaryOrderOptions() {

    supplierSelect.querySelectorAll("option:disabled").forEach(opt => opt.remove());

    warehouseSelect.querySelectorAll("option:disabled").forEach(opt => opt.remove());

}

function formatSafeCurrency(value) {

    const num = Number(value);

    return Number.isFinite(num) ? formatCurrency(num) : "—";

}

function calculateOrderTotal() {

    let total = 0;

    Array.from(purchaseItems.rows).forEach(function (row) {

        const quantity = Number(

            row.querySelector(".quantity-input").value

        );

        const price = Number(

            row.querySelector(".price-input").value

        );

        const lineTotal =
            Number.isFinite(quantity) && Number.isFinite(price)
                ? quantity * price
                : 0;

        row.querySelector(".line-total").textContent =

            formatSafeCurrency(lineTotal);

        total += lineTotal;

    });

    // Preview only. Backend calculates authoritative total.
    totalAmount.textContent = formatSafeCurrency(total);

}


// ======================================
// 18. BUILD PURCHASE REQUEST
// ======================================

function buildPurchaseData() {

    const items = Array.from(
        purchaseItems.rows
    ).map(function (row) {

        return {

            product_id: Number(

                row.querySelector(".product-select").value

            ),

            ordered_quantity: Number(

                row.querySelector(".quantity-input").value

            ),

            unit_price:

                row.querySelector(".price-input").value

        };

    });

    if (items.length === 0) {

        throw new Error("Add at least one product");

    }

    const productIds = items.map(
        item => item.product_id
    );

    if (new Set(productIds).size !== items.length) {

        throw new Error("Duplicate products are not allowed");

    }

    return {

        supplier_id: Number(supplierSelect.value),

        warehouse_id: Number(warehouseSelect.value),

        order_date: orderDate.value,

        expected_delivery_date: deliveryDate.value || null,

        notes: notes.value.trim() || null,

        items: items

    };

}


// ======================================
// 19. CREATE PURCHASE ORDER
// ======================================

async function createPurchaseOrder(data) {

    return apiRequest(

        PURCHASE_API,

        "POST",

        data

    );

}


// ======================================
// 20. UPDATE PURCHASE ORDER
// ======================================

async function updatePurchaseOrder(data) {

    return apiRequest(

        `${PURCHASE_API}/${editingOrderId}`,

        "PUT",

        data

    );

}


// ======================================
// 21. RESET PURCHASE FORM
// ======================================

function resetPurchaseForm() {

    purchaseForm.reset();

    removeTemporaryOrderOptions();

    purchaseItems.replaceChildren();

    editingOrderId = null;

    formTitle.textContent = "Create Purchase Order";

    submitButton.textContent = "Create Purchase Order";

    cancelEditButton.hidden = true;

    const today = new Date();

    orderDate.value =

        `${today.getFullYear()}-` +

        `${String(today.getMonth() + 1).padStart(2, "0")}-` +

        `${String(today.getDate()).padStart(2, "0")}`;

    addOrderItem();

}


// ======================================
// 22. HANDLE PURCHASE SUBMISSION
// ======================================

async function handlePurchaseSubmit(event) {

    event.preventDefault();

    if (isSubmitting || isEditingLoading || !masterDataReady) {

        return;

    }

    isSubmitting = true;

    submitButton.disabled = true;

    try {

        const data = buildPurchaseData();

        const order = editingOrderId === null

            ? await createPurchaseOrder(data)

            : await updatePurchaseOrder(data);

        showMessage(

            `${order.order_number} saved successfully`,

            "success"

        );

        resetPurchaseForm();

        currentPage = 1;

        await loadPurchaseOrders();

    } catch (error) {

        showMessage(error.message, "error");

    } finally {

        isSubmitting = false;

        submitButton.disabled = !masterDataReady;

    }

}


// ======================================
// 23. EDIT PURCHASE ORDER
// ======================================

let isEditingLoading = false;

async function editPurchaseOrder(orderId) {

    if (isEditingLoading) {

        return;

    }

    isEditingLoading = true;

    try {

        const order = await apiRequest(

            `${PURCHASE_API}/${orderId}`

        );

        if (order.status !== "DRAFT") {

            throw new Error("Only draft orders can be edited");

        }

        editingOrderId = order.id;

        removeTemporaryOrderOptions();

        const supplierIdStr = String(order.supplier_id);
        if (!Array.from(supplierSelect.options).some(opt => opt.value === supplierIdStr)) {
            const opt = createOption(
                supplierIdStr,
                `${order.supplier_name || "Supplier #" + supplierIdStr} (Inactive)`
            );
            opt.disabled = true;
            supplierSelect.appendChild(opt);
        }
        supplierSelect.value = supplierIdStr;

        const warehouseIdStr = String(order.warehouse_id);
        if (!Array.from(warehouseSelect.options).some(opt => opt.value === warehouseIdStr)) {
            const opt = createOption(
                warehouseIdStr,
                `${order.warehouse_name || "Warehouse #" + warehouseIdStr} (Inactive)`
            );
            opt.disabled = true;
            warehouseSelect.appendChild(opt);
        }
        warehouseSelect.value = warehouseIdStr;

        orderDate.value = order.order_date;

        deliveryDate.value = order.expected_delivery_date || "";

        notes.value = order.notes || "";

        purchaseItems.replaceChildren();

        order.items.forEach(addOrderItem);

        formTitle.textContent = "Edit Purchase Order";

        submitButton.textContent = "Update Purchase Order";

        cancelEditButton.hidden = false;

        createSection.scrollIntoView({
            behavior: "smooth"
        });

    } catch (error) {

        showMessage(error.message, "error");

    }

}


// ======================================
// 24. APPROVE PURCHASE ORDER
// ======================================

async function approvePurchaseOrder(orderId, button) {

    if (isStatusUpdating) {

        return;

    }

    if (!confirm("Approve this purchase order?")) {

        return;

    }

    isStatusUpdating = true;

    button.disabled = true;

    try {

        await apiRequest(

            `${PURCHASE_API}/${orderId}/approve`,

            "PATCH"

        );

        showMessage(

            "Purchase order approved successfully",

            "success"

        );

        await loadPurchaseOrders();

    } catch (error) {

        showMessage(error.message, "error");

    } finally {

        isStatusUpdating = false;

        button.disabled = false;

    }

}


// ======================================
// 25. CANCEL PURCHASE ORDER
// ======================================

async function cancelPurchaseOrder(orderId, button) {

    if (isStatusUpdating) {

        return;

    }

    if (!confirm("Cancel this purchase order?")) {

        return;

    }

    isStatusUpdating = true;

    button.disabled = true;

    try {

        await apiRequest(

            `${PURCHASE_API}/${orderId}/cancel`,

            "PATCH"

        );

        showMessage(

            "Purchase order cancelled",

            "success"

        );

        await loadPurchaseOrders();

    } catch (error) {

        showMessage(error.message, "error");

    } finally {

        isStatusUpdating = false;

        button.disabled = false;

    }

}


// ======================================
// 26. VIEW PURCHASE ORDER DETAILS
// ======================================

async function viewPurchaseOrder(orderId) {

    try {

        const order = await apiRequest(

            `${PURCHASE_API}/${orderId}`

        );

        document.getElementById(
            "detailsHeading"
        ).textContent =

            `${order.order_number} | ${order.status}`;

        detailsTable.replaceChildren();

        order.items.forEach(function (item) {

            const row = document.createElement("tr");

            row.append(

                createCell(item.product_name),

                createCell(item.ordered_quantity),

                createCell(item.received_quantity),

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
// 27. CREATE ACTION BUTTON
// ======================================

function createActionButton(label, handler, className = "") {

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
// 28. RENDER PURCHASE ORDERS
// ======================================

function renderPurchaseOrders(orders) {

    ordersTable.replaceChildren();

    orders.forEach(function (order) {

        const row = document.createElement("tr");

        row.append(

            createCell(order.order_number),

            createCell(order.supplier_name),

            createCell(order.warehouse_name),

            createCell(order.order_date),

            createCell(formatCurrency(order.total_amount)),

            createCell(order.status)

        );

        const actions = document.createElement("td");

        actions.appendChild(

            createActionButton(

                "View",

                () => viewPurchaseOrder(order.id)

            )

        );

        if (canManagePurchases()) {

            if (order.status === "DRAFT") {

                if (masterDataReady) {

                    actions.appendChild(

                        createActionButton(

                            "Edit",

                            () => editPurchaseOrder(order.id),

                            "secondary"

                        )

                    );

                }

                actions.appendChild(

                    createActionButton(

                        "Approve",

                        button => approvePurchaseOrder(
                            order.id,
                            button
                        ),

                        "success"

                    )

                );

            }

            if (["DRAFT", "APPROVED"].includes(order.status)) {

                actions.appendChild(

                    createActionButton(

                        "Cancel",

                        button => cancelPurchaseOrder(
                            order.id,
                            button
                        ),

                        "danger"

                    )

                );

            }

        }

        if (

            ["APPROVED", "PARTIALLY_RECEIVED"]
                .includes(order.status)

        ) {

            const link = document.createElement("a");

            link.href =

                `../stock_in/stock_in.html?order_id=${order.id}`;

            link.textContent = "Receive Stock";

            link.className = "button success";

            actions.appendChild(link);

        }

        row.appendChild(actions);

        ordersTable.appendChild(row);

    });

}


// ======================================
// 29. LOAD PURCHASE ORDERS
// ======================================

async function loadPurchaseOrders() {

    if (isLoadingOrders) {

        return;

    }

    isLoadingOrders = true;

    previousButton.disabled = true;

    nextButton.disabled = true;

    statusFilter.disabled = true;

    tableStatus.textContent = "Loading purchase orders...";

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

            `${PURCHASE_API}?${parameters.toString()}`

        );

        totalRecords = data.total;

        const maxPages = Math.max(
            1,
            Math.ceil(totalRecords / PAGE_SIZE)
        );

        if (currentPage > maxPages) {

            currentPage = maxPages;
            isLoadingOrders = false;
            return await loadPurchaseOrders();

        }

        renderPurchaseOrders(data.items);

        tableStatus.textContent = data.items.length

            ? `${totalRecords} purchase orders`

            : "No purchase orders found";

    } catch (error) {

        ordersTable.replaceChildren();

        totalRecords = 0;

        tableStatus.textContent = "Unable to load orders";

        showMessage(error.message, "error");

    } finally {

        isLoadingOrders = false;

        statusFilter.disabled = false;

        const totalPages = Math.max(

            1,

            Math.ceil(totalRecords / PAGE_SIZE)

        );

        pageInfo.textContent =

            `Page ${currentPage} of ${totalPages}`;

        previousButton.disabled = currentPage <= 1;

        nextButton.disabled = currentPage >= totalPages;

    }

}


// ======================================
// 30. EVENT LISTENERS
// ======================================

purchaseForm.addEventListener(

    "submit",

    handlePurchaseSubmit

);

addItemButton.addEventListener(

    "click",

    () => addOrderItem()

);

cancelEditButton.addEventListener(

    "click",

    resetPurchaseForm

);

statusFilter.addEventListener("change", function () {

    currentPage = 1;

    loadPurchaseOrders();

});

document.getElementById("refreshButton")

    .addEventListener("click", loadPurchaseOrders);

previousButton.addEventListener("click", function () {

    if (currentPage > 1 && !isLoadingOrders) {

        currentPage--;

        loadPurchaseOrders();

    }

});

nextButton.addEventListener("click", function () {

    if (

        currentPage < Math.ceil(totalRecords / PAGE_SIZE)

        && !isLoadingOrders

    ) {

        currentPage++;

        loadPurchaseOrders();

    }

});

document.getElementById("closeDetailsButton")

    .addEventListener("click", function () {

        detailsSection.hidden = true;

    });

document.getElementById("logoutButton")

    .addEventListener("click", logout);


// ======================================
// 31. INITIALIZE PURCHASE MODULE
// ======================================

async function initializePurchaseModule() {

    try {

        await verifySession();

        loadingSection.hidden = true;

        appContent.hidden = false;

        if (canManagePurchases()) {

            createSection.hidden = false;

            try {

                await Promise.all([

                    loadSuppliers(),

                    loadWarehouses(),

                    loadProducts()

                ]);

                masterDataReady =

                    products.length > 0 &&

                    supplierSelect.options.length > 1 &&

                    warehouseSelect.options.length > 1;

                resetPurchaseForm();

                submitButton.disabled = !masterDataReady;

                if (!masterDataReady) {

                    showMessage(

                        "Create active suppliers, warehouses " +

                        "and products first",

                        "error"

                    );

                }

            } catch (error) {

                showMessage(error.message, "error");

            }

        }

        await loadPurchaseOrders();

    } catch (error) {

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

initializePurchaseModule();
