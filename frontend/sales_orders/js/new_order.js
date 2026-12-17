// ======================================
// 1. API CONFIGURATION
// ======================================

const API_BASE_URL = window.STOCKFLOW_CONFIG.API_BASE_URL;

const PROFILE_API = `${API_BASE_URL}/auth/me`;

const SALES_API = `${API_BASE_URL}/sales-orders`;

const CUSTOMER_API = `${API_BASE_URL}/customers`;

const WAREHOUSE_API = `${API_BASE_URL}/warehouses`;

const PRODUCT_API = `${API_BASE_URL}/products`;

const INVENTORY_API = `${API_BASE_URL}/inventory`;


// ======================================
// 2. GET HTML ELEMENTS
// ======================================

const orderForm = document.getElementById("orderForm");

const customerSelect = document.getElementById("customer");

const warehouseSelect = document.getElementById("warehouse");

const orderDate = document.getElementById("orderDate");

const orderItems = document.getElementById("orderItems");

const notes = document.getElementById("notes");

const totalAmount = document.getElementById("totalAmount");

const submitButton = document.getElementById("submitButton");

const message = document.getElementById("message");

const loadingSection = document.getElementById("loadingSection");

const appContent = document.getElementById("appContent");


// ======================================
// 3. MODULE STATE
// ======================================

let products = [];

let editingOrderId = null;

let isSubmitting = false;

let masterDataReady = false;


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
    body = null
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

    const user = await apiRequest(PROFILE_API);

    if (

        !user.is_active ||

        !["ADMIN", "MANAGER", "SALES_STAFF"]
            .includes(user.role)

    ) {

        throw new Error("Access denied");

    }

}


// ======================================
// 8. LOAD MASTER RECORDS
// ======================================

async function loadMasterRecords(url) {

    const records = [];

    let page = 1;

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
// 10. LOAD CUSTOMERS
// ======================================

async function loadCustomers() {

    const customers = await loadMasterRecords(
        CUSTOMER_API
    );

    customerSelect.replaceChildren(
        createOption("", "Select Customer")
    );

    customers.filter(
        customer => customer.is_active
    ).forEach(function (customer) {

        customerSelect.appendChild(

            createOption(
                customer.id,
                customer.customer_name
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

    const records = await loadMasterRecords(
        PRODUCT_API
    );

    products = records.filter(
        product => product.is_active
    );

}


// ======================================
// 13. FORMAT CURRENCY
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
// 14. CREATE TABLE CELL
// ======================================

function createCell(value) {

    const cell = document.createElement("td");

    cell.textContent = String(value);

    return cell;

}


// ======================================
// 15. LOAD AVAILABLE STOCK
// ======================================

async function loadAvailableStock(row) {

    const productId = row.querySelector(
        ".product-select"
    ).value;

    const warehouseId = warehouseSelect.value;

    const stockCell = row.querySelector(
        ".available-stock"
    );

    const requestVersion = (
        Number(row.dataset.requestVersion || 0) + 1
    );

    row.dataset.requestVersion = requestVersion;

    delete row.dataset.available;

    stockCell.textContent = "—";

    if (!productId || !warehouseId) {

        return;

    }

    stockCell.textContent = "Loading...";

    try {

        const parameters = new URLSearchParams({

            product_id: productId,

            warehouse_id: warehouseId

        });

        const data = await apiRequest(

            `${INVENTORY_API}/availability?${parameters}`

        );

        if (

            Number(row.dataset.requestVersion)
            !== requestVersion ||

            !row.isConnected

        ) {

            return;

        }

        const available = Number(
            data.available_quantity
        );

        if (!Number.isFinite(available)) {

            throw new Error("Invalid inventory response");

        }

        row.dataset.available = available;

        stockCell.textContent = available;

        updateItemQuantity(row);

    } catch (error) {

        if (

            Number(row.dataset.requestVersion)
            === requestVersion

        ) {

            stockCell.textContent = "Unavailable";

        }

    }

}


// ======================================
// 16. ADD ORDER ITEM
// ======================================

function addOrderItem(item = null) {

    if (orderItems.rows.length >= 100) {

        showMessage(
            "Maximum 100 products allowed",
            "error"
        );

        return;

    }

    const row = document.createElement("tr");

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

    const stockCell = createCell("—");

    stockCell.className = "available-stock";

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

    const priceCell = createCell("₹0.00");

    priceCell.className = "unit-price";

    const lineTotal = createCell("₹0.00");

    lineTotal.className = "line-total";

    const actionCell = document.createElement("td");

    const removeButton = document.createElement("button");

    removeButton.type = "button";

    removeButton.className = "danger";

    removeButton.textContent = "Remove";

    removeButton.addEventListener("click", function () {

        removeOrderItem(row);

    });

    actionCell.appendChild(removeButton);

    row.append(

        productCell,

        stockCell,

        quantityCell,

        priceCell,

        lineTotal,

        actionCell

    );

    orderItems.appendChild(row);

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
        if (item.unit_price !== undefined && item.unit_price !== null) {
            row.dataset.fallbackPrice = String(item.unit_price);
        }

    }

    productSelect.addEventListener("change", function () {

        updateProductPrice(row);

        loadAvailableStock(row);

    });

    quantityInput.addEventListener("input", function () {

        updateItemQuantity(row);

    });

    updateProductPrice(row);

    loadAvailableStock(row);

}


// ======================================
// 17. REMOVE ORDER ITEM
// ======================================

function removeOrderItem(row) {

    row.remove();

    calculateOrderTotal();

}


// ======================================
// 18. UPDATE PRODUCT PRICE
// ======================================

function updateProductPrice(row) {

    const productId = row.querySelector(
        ".product-select"
    ).value;

    const product = products.find(

        record => String(record.id) === productId

    );

    row.dataset.price = product?.selling_price ?? row.dataset.fallbackPrice ?? 0;

    row.querySelector(".unit-price").textContent =

        formatCurrency(row.dataset.price);

    calculateOrderTotal();

}


// ======================================
// 19. UPDATE ITEM QUANTITY
// ======================================

function updateItemQuantity(row) {

    const quantity = Number(

        row.querySelector(".quantity-input").value

    );

    const available = Number(row.dataset.available);

    const stockCell = row.querySelector(
        ".available-stock"
    );

    stockCell.classList.toggle(

        "insufficient-stock",

        Number.isFinite(available) && quantity > available

    );

    calculateOrderTotal();

}


// ======================================
// 20. CALCULATE LINE TOTAL
// ======================================

function calculateLineTotal(row) {

    const quantity = Number(

        row.querySelector(".quantity-input").value

    );

    const price = Number(row.dataset.price || 0);

    return quantity * price;

}


// ======================================
// 21. CALCULATE ORDER TOTAL
// ======================================

function calculateOrderTotal() {

    let total = 0;

    Array.from(orderItems.rows).forEach(function (row) {

        const lineTotal = calculateLineTotal(row);

        row.querySelector(".line-total").textContent =

            formatCurrency(lineTotal);

        total += lineTotal;

    });

    // Preview only; backend calculates actual total
    totalAmount.textContent = formatCurrency(total);

}


// ======================================
// 22. VALIDATE ORDER FORM
// ======================================

function validateOrderForm() {

    if (!customerSelect.value || !warehouseSelect.value) {

        throw new Error(
            "Select customer and warehouse"
        );

    }

    if (orderItems.rows.length === 0) {

        throw new Error("Add at least one product");

    }

    const items = Array.from(orderItems.rows).map(
        function (row) {

            const productId = Number(

                row.querySelector(".product-select").value

            );

            const quantity = Number(

                row.querySelector(".quantity-input").value

            );

            if (

                !Number.isSafeInteger(productId) ||

                productId <= 0 ||

                !Number.isInteger(quantity) ||

                quantity <= 0 ||

                quantity > 1000000

            ) {

                throw new Error("Invalid product or quantity");

            }

            return {

                product_id: productId,

                ordered_quantity: quantity

            };

        }

    );

    const ids = items.map(item => item.product_id);

    if (new Set(ids).size !== ids.length) {

        throw new Error("Duplicate products are not allowed");

    }

    return {

        customer_id: Number(customerSelect.value),

        warehouse_id: Number(warehouseSelect.value),

        order_date: orderDate.value,

        notes: notes.value.trim() || null,

        items

    };

}


// ======================================
// 23. CREATE SALES ORDER
// ======================================

async function createSalesOrder(data) {

    return apiRequest(
        SALES_API,
        "POST",
        data
    );

}


// ======================================
// 24. UPDATE SALES ORDER
// ======================================

async function updateSalesOrder(data) {

    return apiRequest(

        `${SALES_API}/${editingOrderId}`,

        "PUT",

        data

    );

}


// ======================================
// 25. LOAD DRAFT FOR EDITING
// ======================================

async function loadDraftOrder(orderId) {

    const order = await apiRequest(
        `${SALES_API}/${orderId}`
    );

    if (order.status !== "DRAFT") {

        throw new Error("Only draft orders can be edited");

    }

    editingOrderId = order.id;

    const customerIdStr = String(order.customer_id);
    if (!Array.from(customerSelect.options).some(opt => opt.value === customerIdStr)) {
        const opt = createOption(
            customerIdStr,
            `${order.customer_name || "Customer #" + customerIdStr} (Inactive)`
        );
        opt.disabled = true;
        customerSelect.appendChild(opt);
    }
    customerSelect.value = customerIdStr;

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

    notes.value = order.notes || "";

    orderItems.replaceChildren();

    order.items.forEach(addOrderItem);

    document.getElementById("pageTitle").textContent =

        "Edit Sales Order";

    submitButton.textContent = "Update Draft Order";

}


// ======================================
// 26. HANDLE FORM SUBMISSION
// ======================================

async function handleOrderSubmit(event) {

    event.preventDefault();

    if (isSubmitting || !masterDataReady) {

        return;

    }

    isSubmitting = true;

    submitButton.disabled = true;

    try {

        const data = validateOrderForm();

        const order = editingOrderId === null

            ? await createSalesOrder(data)

            : await updateSalesOrder(data);

        showMessage(

            `${order.order_number} saved successfully`,

            "success"

        );

        // Prevent another submission before navigation
        masterDataReady = false;

        window.location.replace("sales_orders.html");

    } catch (error) {

        showMessage(error.message, "error");

    } finally {

        isSubmitting = false;

        submitButton.disabled = !masterDataReady;

    }

}


// ======================================
// 27. EVENT LISTENERS
// ======================================

orderForm.addEventListener(
    "submit",
    handleOrderSubmit
);

document.getElementById("addItemButton")

    .addEventListener("click", function () {

        addOrderItem();

    });

warehouseSelect.addEventListener("change", function () {

    Array.from(orderItems.rows).forEach(
        loadAvailableStock
    );

});

document.getElementById("logoutButton")

    .addEventListener("click", logout);


// ======================================
// 28. INITIALIZE NEW ORDER PAGE
// ======================================

async function initializeNewOrder() {

    try {

        await verifySession();

        await Promise.all([

            loadCustomers(),

            loadWarehouses(),

            loadProducts()

        ]);

        loadingSection.hidden = true;

        appContent.hidden = false;

        const today = new Date();

        orderDate.value =

            `${today.getFullYear()}-` +

            `${String(today.getMonth() + 1).padStart(2, "0")}-` +

            `${String(today.getDate()).padStart(2, "0")}`;

        const parameters = new URLSearchParams(
            window.location.search
        );

        const orderId = parameters.get("edit");

        if (orderId) {

            if (!/^[1-9][0-9]*$/.test(orderId)) {

                throw new Error("Invalid sales order ID");

            }

            await loadDraftOrder(orderId);

        } else {

            addOrderItem();

        }

        masterDataReady =

            products.length > 0 &&

            customerSelect.options.length > 1 &&

            warehouseSelect.options.length > 1;

        submitButton.disabled = !masterDataReady;

        if (!masterDataReady) {

            showMessage(

                "Create active customers, warehouses and products first",

                "error"

            );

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

initializeNewOrder();