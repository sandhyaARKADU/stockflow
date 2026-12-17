// ======================================
// 1. API CONFIGURATION
// ======================================

const API_BASE_URL = window.STOCKFLOW_CONFIG.API_BASE_URL;

const PROFILE_API = `${API_BASE_URL}/auth/me`;

const INVOICE_API = `${API_BASE_URL}/invoices`;


// ======================================
// 2. GET HTML ELEMENTS
// ======================================

const invoiceForm = document.getElementById("invoiceForm");

const salesOrderSelect = document.getElementById("salesOrder");

const generateButton = document.getElementById("generateButton");

const invoiceTable = document.getElementById("invoiceTable");

const message = document.getElementById("message");

const previousButton = document.getElementById("previousButton");

const nextButton = document.getElementById("nextButton");


// ======================================
// 3. MODULE STATE
// ======================================

let currentUser = null;

let eligibleOrders = [];

let currentPage = 1;

let totalRecords = 0;

let isSubmitting = false;

let isLoading = false;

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

    currentUser = await apiRequest(PROFILE_API);

    if (

        !currentUser.is_active ||

        !["ADMIN", "MANAGER", "SALES_STAFF"]
            .includes(currentUser.role)

    ) {

        throw new Error("Access denied");

    }

}

function canGenerateInvoice() {

    return ["ADMIN", "MANAGER"].includes(
        currentUser.role
    );

}


// ======================================
// 8. FORMAT CURRENCY
// ======================================

function formatCurrency(value) {

    const num = Number(value);

    if (!Number.isFinite(num)) {

        return "—";

    }

    return num.toLocaleString(

        "en-IN",

        {
            style: "currency",
            currency: "INR"
        }

    );

}


// ======================================
// 9. LOAD ELIGIBLE SALES ORDERS
// ======================================

async function loadEligibleOrders() {

    generateButton.disabled = true;

    const records = [];

    let page = 1;

    while (true) {

        const data = await apiRequest(

            `${INVOICE_API}/eligible-orders` +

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

    eligibleOrders = records;

    const placeholder = document.createElement("option");

    placeholder.value = "";

    placeholder.textContent = "Select Sales Order";

    salesOrderSelect.replaceChildren(placeholder);

    eligibleOrders.forEach(function (order) {

        const option = document.createElement("option");

        option.value = order.id;

        option.textContent =

            `${order.order_number} - ${order.customer_name}`;

        salesOrderSelect.appendChild(option);

    });

    displaySelectedOrder();

}


// ======================================
// 10. DISPLAY SELECTED ORDER
// ======================================

function displaySelectedOrder() {

    const order = eligibleOrders.find(

        record => String(record.id) === salesOrderSelect.value

    );

    document.getElementById("customerName").textContent =

        order?.customer_name ?? "—";

    document.getElementById("invoiceAmount").textContent =

        order ? formatCurrency(order.total_amount) : "—";

    generateButton.disabled = !order || isSubmitting;

}


// ======================================
// 11. CREATE INVOICE
// ======================================

async function createInvoice(salesOrderId) {

    return apiRequest(

        INVOICE_API,

        "POST",

        {
            sales_order_id: salesOrderId
        }

    );

}


// ======================================
// 12. HANDLE INVOICE SUBMISSION
// ======================================

async function handleInvoiceSubmit(event) {

    event.preventDefault();

    if (isSubmitting) {

        return;

    }

    const orderId = Number(salesOrderSelect.value);

    if (!Number.isSafeInteger(orderId) || orderId <= 0) {

        showMessage("Select a valid sales order", "error");

        return;

    }

    if (!confirm("Generate invoice for this sales order?")) {

        return;

    }

    isSubmitting = true;

    generateButton.disabled = true;

    try {

        const invoice = await createInvoice(orderId);

        window.location.replace(

            `invoice_details.html?id=${invoice.id}`

        );

    } catch (error) {

        showMessage(

            error.message + ". Refresh invoices before retrying.",

            "error"

        );

        try {

            await loadEligibleOrders();

            await loadInvoices();

        } catch (refreshError) {

            showMessage(refreshError.message, "error");

        }

    } finally {

        isSubmitting = false;

        displaySelectedOrder();

    }

}


// ======================================
// 13. CREATE TABLE CELL
// ======================================

function createCell(value) {

    const cell = document.createElement("td");

    cell.textContent = String(value ?? "");

    return cell;

}


// ======================================
// 14. RENDER INVOICES
// ======================================

function renderInvoices(invoices) {

    invoiceTable.replaceChildren();

    invoices.forEach(function (invoice) {

        const row = document.createElement("tr");

        row.append(

            createCell(invoice.invoice_number),

            createCell(invoice.customer_name),

            createCell(formatCurrency(invoice.total_amount)),

            createCell(formatCurrency(invoice.paid_amount)),

            createCell(
                formatCurrency(invoice.outstanding_balance)
            )

        );

        const statusCell = document.createElement("td");

        const status = document.createElement("span");

        status.className = `status ${invoice.payment_status}`;

        status.textContent = invoice.payment_status;

        statusCell.appendChild(status);

        row.appendChild(statusCell);

        const actionCell = document.createElement("td");

        const viewLink = document.createElement("a");

        viewLink.href = `invoice_details.html?id=${invoice.id}`;

        viewLink.className = "button";

        viewLink.textContent = "View";

        actionCell.appendChild(viewLink);

        row.appendChild(actionCell);

        invoiceTable.appendChild(row);

    });

}


// ======================================
// 15. LOAD ALL INVOICES
// ======================================

async function loadInvoices() {

    if (isLoading) {

        return;

    }

    isLoading = true;

    previousButton.disabled = true;

    nextButton.disabled = true;

    const tableStatus = document.getElementById("tableStatus");

    try {

        const data = await apiRequest(

            `${INVOICE_API}?page=${currentPage}` +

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
            return await loadInvoices();

        }

        renderInvoices(data.items);

        tableStatus.textContent = data.items.length

            ? `${data.total} invoices`

            : "No invoices found";

    } catch (error) {

        invoiceTable.replaceChildren();

        totalRecords = 0;

        tableStatus.textContent = "Unable to load invoices";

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
// 16. REFRESH BILLING DATA
// ======================================

async function refreshBilling() {

    if (isLoading) {

        return;

    }

    try {

        if (canGenerateInvoice()) {

            await loadEligibleOrders();

        }

        await loadInvoices();

    } catch (error) {

        showMessage(error.message, "error");

    }

}


// ======================================
// 17. EVENT LISTENERS
// ======================================

salesOrderSelect.addEventListener(
    "change",
    displaySelectedOrder
);

invoiceForm.addEventListener(
    "submit",
    handleInvoiceSubmit
);

document.getElementById("refreshButton")

    .addEventListener("click", refreshBilling);

previousButton.addEventListener("click", function () {

    if (currentPage > 1 && !isLoading) {

        currentPage--;

        loadInvoices();

    }

});

nextButton.addEventListener("click", function () {

    if (

        currentPage < Math.ceil(totalRecords / PAGE_SIZE) &&

        !isLoading

    ) {

        currentPage++;

        loadInvoices();

    }

});

document.getElementById("logoutButton")

    .addEventListener("click", logout);


// ======================================
// 18. INITIALIZE BILLING MODULE
// ======================================

async function initializeBilling() {

    try {

        await verifySession();

        document.getElementById("loadingSection").hidden = true;

        document.getElementById("appContent").hidden = false;

        document.getElementById("generateSection").hidden =

            !canGenerateInvoice();

        await refreshBilling();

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

initializeBilling();