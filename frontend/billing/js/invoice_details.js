// ======================================
// 1. API AND PAGE CONFIGURATION
// ======================================

const API_BASE_URL = window.STOCKFLOW_CONFIG.API_BASE_URL;
const PROFILE_API = `${API_BASE_URL}/auth/me`;
const INVOICE_API = `${API_BASE_URL}/invoices`;
const LOGIN_PAGE = "../authentication/login.html";
const MAX_DATABASE_ID = 9223372036854775807n;


// ======================================
// 2. PAGE ELEMENTS AND MODULE STATE
// ======================================

const loadingSection = document.getElementById("loadingSection");
const appContent = document.getElementById("appContent");
const errorSection = document.getElementById("errorSection");
const errorMessage = document.getElementById("errorMessage");
const message = document.getElementById("message");
const invoiceItems = document.getElementById("invoiceItems");
const logoutButton = document.getElementById("logoutButton");
const printButton = document.getElementById("printButton");
const paymentLink = document.getElementById("paymentLink");

let currentUser = null;


// ======================================
// 3. ERROR TYPE FOR HTTP RESPONSES
// ======================================

class InvoicePageError extends Error {

    constructor(message, status = 0) {

        super(message);
        this.name = "InvoicePageError";
        this.status = status;

    }

}


// ======================================
// 4. SESSION AND LOGIN REDIRECTION
// ======================================

function clearSessionAndRedirect() {

    sessionStorage.removeItem("access_token");
    window.location.replace(LOGIN_PAGE);

}


// ======================================
// 5. AUTHENTICATED API REQUEST
// ======================================

async function apiRequest(url) {

    const accessToken = sessionStorage.getItem("access_token");

    if (!accessToken) {

        clearSessionAndRedirect();
        throw new InvoicePageError("Authentication is required.", 401);

    }

    let response;

    try {

        response = await fetch(url, {
            method: "GET",
            headers: {
                Accept: "application/json",
                Authorization: `Bearer ${accessToken}`
            },
            cache: "no-store",
            signal: AbortSignal.timeout(15000)
        });

    } catch (error) {

        if (error.name === "TimeoutError" || error.name === "AbortError") {
            throw new InvoicePageError(
                "The request timed out. Please try again."
            );
        }

        throw new InvoicePageError(
            "Unable to connect to the backend. Check the connection and try again."
        );

    }

    if (
        response.status === 401 ||
        (url === PROFILE_API && response.status === 403)
    ) {

        clearSessionAndRedirect();
        throw new InvoicePageError("Your session has expired. Please log in again.", 401);

    }

    if (response.status === 403) {

        throw new InvoicePageError(
            "Your account does not have permission to view this invoice.",
            403
        );

    }

    if (response.status === 404) {

        throw new InvoicePageError("Invoice not found.", 404);

    }

    if (!response.ok) {

        throw new InvoicePageError(
            `Unable to load invoice (HTTP ${response.status}).`,
            response.status
        );

    }

    try {

        return await response.json();

    } catch {

        throw new InvoicePageError(
            "The backend returned an invalid invoice response."
        );

    }

}


// ======================================
// 6. VALIDATE THE INVOICE ID FROM THE URL
// ======================================

function getInvoiceIdFromUrl() {

    const invoiceId = new URLSearchParams(window.location.search).get("id");

    if (!invoiceId || !/^\d{1,19}$/.test(invoiceId)) {
        throw new InvoicePageError("The invoice ID in the URL is invalid.", 422);
    }

    const numericId = BigInt(invoiceId);

    if (numericId <= 0n || numericId > MAX_DATABASE_ID) {
        throw new InvoicePageError("The invoice ID in the URL is invalid.", 422);
    }

    return invoiceId;

}


// ======================================
// 7. FORMAT DISPLAY VALUES
// ======================================

function formatCurrency(value) {

    const amount = Number(value);

    if (!Number.isFinite(amount)) {
        return "—";
    }

    return amount.toLocaleString("en-IN", {
        style: "currency",
        currency: "INR"
    });

}


function formatInvoiceDate(value) {

    if (typeof value !== "string" || !value) {
        return "—";
    }

    const createdAt = new Date(value);

    if (Number.isNaN(createdAt.getTime())) {
        return "—";
    }

    // InvoiceResponse has created_at rather than invoice_date; show its UTC date.
    return new Intl.DateTimeFormat("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        timeZone: "UTC"
    }).format(createdAt);

}


function createTextCell(value) {

    const cell = document.createElement("td");
    cell.textContent = String(value ?? "—");
    return cell;

}


// ======================================
// 8. RENDER THE INVOICE RESPONSE SAFELY
// ======================================

function renderInvoice(invoice) {

    if (!invoice || !Array.isArray(invoice.items)) {
        throw new InvoicePageError(
            "The backend returned an incomplete invoice response."
        );
    }

    document.getElementById("invoiceNumber").textContent =
        String(invoice.invoice_number ?? "—");
    document.getElementById("orderNumber").textContent =
        String(invoice.order_number ?? "—");
    document.getElementById("salesOrderId").textContent =
        String(invoice.sales_order_id ?? "—");
    document.getElementById("customerName").textContent =
        String(invoice.customer_name ?? "—");
    document.getElementById("customerId").textContent =
        String(invoice.customer_id ?? "—");
    document.getElementById("invoiceDate").textContent =
        formatInvoiceDate(invoice.created_at);
    document.getElementById("totalAmount").textContent =
        formatCurrency(invoice.total_amount);
    document.getElementById("paidAmount").textContent =
        formatCurrency(invoice.paid_amount);
    document.getElementById("outstandingBalance").textContent =
        formatCurrency(invoice.outstanding_balance);

    const paymentStatus = document.getElementById("paymentStatus");
    const allowedStatuses = ["UNPAID", "PARTIALLY_PAID", "PAID"];
    const statusValue = String(invoice.payment_status ?? "");

    paymentStatus.textContent = statusValue || "Unknown";
    paymentStatus.className = allowedStatuses.includes(statusValue)
        ? `status ${statusValue}`
        : "status";

    invoiceItems.replaceChildren();

    if (invoice.items.length === 0) {

        const emptyRow = document.createElement("tr");
        const emptyCell = document.createElement("td");
        emptyCell.colSpan = 5;
        emptyCell.textContent = "No invoice items are available.";
        emptyRow.appendChild(emptyCell);
        invoiceItems.appendChild(emptyRow);

    } else {

        invoice.items.forEach(function (item) {

            const row = document.createElement("tr");

            row.append(
                createTextCell(item.sku),
                createTextCell(item.product_name),
                createTextCell(item.quantity),
                createTextCell(formatCurrency(item.unit_price)),
                createTextCell(formatCurrency(item.line_total))
            );

            invoiceItems.appendChild(row);

        });

    }

    const canRecordPayment =
        ["ADMIN", "MANAGER"].includes(currentUser.role) &&
        Number(invoice.outstanding_balance) > 0;

    if (canRecordPayment) {

        paymentLink.href =
            `payments.html?invoice_id=${encodeURIComponent(String(invoice.id))}`;
        paymentLink.hidden = false;

    } else {

        paymentLink.removeAttribute("href");
        paymentLink.hidden = true;

    }

}


// ======================================
// 9. ERROR AND LOADING STATES
// ======================================

function showError(error) {

    loadingSection.hidden = true;
    appContent.hidden = true;
    errorSection.hidden = false;
    errorMessage.textContent = error.message || "Unable to load invoice.";

}


function showLoading() {

    errorSection.hidden = true;
    appContent.hidden = true;
    loadingSection.hidden = false;
    loadingSection.textContent = "Loading invoice...";

}


// ======================================
// 10. INITIALIZE THE AUTHENTICATED PAGE
// ======================================

async function initializeInvoicePage() {

    showLoading();

    if (!sessionStorage.getItem("access_token")) {
        clearSessionAndRedirect();
        return;
    }

    try {

        currentUser = await apiRequest(PROFILE_API);

        // Invoice reads are allowed to ADMIN, MANAGER, and SALES_STAFF.
        if (!currentUser || !["ADMIN", "MANAGER", "SALES_STAFF"].includes(currentUser.role)) {
            throw new InvoicePageError(
                "Your account does not have permission to view this invoice.",
                403
            );
        }

        const invoiceId = getInvoiceIdFromUrl();
        const invoice = await apiRequest(
            `${INVOICE_API}/${encodeURIComponent(invoiceId)}`
        );

        renderInvoice(invoice);
        loadingSection.hidden = true;
        errorSection.hidden = true;
        appContent.hidden = false;
        message.textContent = "Invoice details loaded.";
        message.className = "success";
        message.hidden = false;

    } catch (error) {

        if (error.status === 401) {
            return;
        }

        showError(error);

    }

}


// ======================================
// 11. PAGE ACTIONS AND SESSION REVALIDATION
// ======================================

logoutButton.addEventListener("click", clearSessionAndRedirect);
printButton.addEventListener("click", function () {
    window.print();
});

window.addEventListener("pageshow", function (event) {

    if (event.persisted) {
        window.location.reload();
    }

});

initializeInvoicePage();
