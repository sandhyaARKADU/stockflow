// ======================================
// 1. API CONFIGURATION
// ======================================

const API_BASE_URL = window.STOCKFLOW_CONFIG.API_BASE_URL;

const PROFILE_API = `${API_BASE_URL}/auth/me`;

const INVOICE_API = `${API_BASE_URL}/invoices`;

const PAYMENT_API = `${API_BASE_URL}/payments`;


// ======================================
// 2. GET HTML ELEMENTS
// ======================================

const paymentForm = document.getElementById("paymentForm");

const invoiceSelect = document.getElementById("invoice");

const amountInput = document.getElementById("amount");

const paymentMethod = document.getElementById("paymentMethod");

const paymentDate = document.getElementById("paymentDate");

const reference = document.getElementById("reference");

const notes = document.getElementById("notes");

const submitButton = document.getElementById("submitButton");

const retryButton = document.getElementById("retryButton");

const discardPendingButton = document.getElementById("discardPendingButton");

const paymentTable = document.getElementById("paymentTable");

const message = document.getElementById("message");

const previousButton = document.getElementById("previousButton");

const nextButton = document.getElementById("nextButton");


// ======================================
// 3. MODULE STATE
// ======================================

let currentUser = null;

let currentBalance = null;

let pendingRequest = null;

let isSubmitting = false;

let isLoading = false;

let balanceVersion = 0;

let currentPage = 1;

let totalRecords = 0;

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

        !["ADMIN", "MANAGER", "SALES_STAFF"]
            .includes(currentUser.role)

    ) {

        throw new Error("Access denied");

    }

}

function canRecordPayment() {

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
// 9. SET DEFAULT PAYMENT DATE
// ======================================

function setDefaultDate() {

    const now = new Date();
    const localToday =
        `${now.getFullYear()}-` +
        `${String(now.getMonth() + 1).padStart(2, "0")}-` +
        `${String(now.getDate()).padStart(2, "0")}`;

    paymentDate.value = localToday;

    paymentDate.max = localToday;

}

function toPaise(amountValue) {

    const normalized = String(amountValue ?? "").trim();

    if (!/^\d+(\.\d{1,2})?$/.test(normalized)) {
        return null;
    }

    const [rupeesPart, paisePart = ""] = normalized.split(".");
    return BigInt(rupeesPart) * 100n + BigInt(paisePart.padEnd(2, "0"));

}


// ======================================
// 10. LOAD UNPAID INVOICES
// ======================================

async function loadInvoices() {

    const records = [];

    let page = 1;

    while (true) {

        const data = await apiRequest(

            `${INVOICE_API}?page=${page}&page_size=100`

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

    const placeholder = document.createElement("option");

    placeholder.value = "";

    placeholder.textContent = "Select Invoice";

    invoiceSelect.replaceChildren(placeholder);

    records.filter(

        invoice => Number(invoice.outstanding_balance) > 0

    ).forEach(function (invoice) {

        const option = document.createElement("option");

        option.value = invoice.id;

        option.textContent =

            `${invoice.invoice_number} - ${invoice.customer_name}`;

        invoiceSelect.appendChild(option);

    });

}


// ======================================
// 11. DISPLAY INVOICE BALANCE
// ======================================

function displayBalance(balance) {

    document.getElementById("invoiceTotal").textContent =

        balance ? formatCurrency(balance.total_amount) : "—";

    document.getElementById("alreadyPaid").textContent =

        balance ? formatCurrency(balance.paid_amount) : "—";

    document.getElementById("outstanding").textContent =

        balance

            ? formatCurrency(balance.outstanding_balance)

            : "—";

}


// ======================================
// 12. LOAD INVOICE BALANCE
// ======================================

async function loadInvoiceBalance() {

    const version = ++balanceVersion;

    const invoiceId = invoiceSelect.value;

    currentBalance = null;

    amountInput.value = "";

    amountInput.removeAttribute("max");

    submitButton.disabled = true;

    displayBalance(null);

    if (!invoiceId) {

        return;

    }

    try {

        const balance = await apiRequest(

            `${INVOICE_API}/${invoiceId}/balance`

        );

        if (version !== balanceVersion) {

            return;

        }

        currentBalance = balance;

        displayBalance(balance);

        amountInput.max = balance.outstanding_balance;

        submitButton.disabled =

            Number(balance.outstanding_balance) <= 0 ||

            pendingRequest !== null ||

            isSubmitting;

    } catch (error) {

        if (version === balanceVersion) {

            showMessage(error.message, "error");

        }

    }

}


// ======================================
// 13. VALIDATE PAYMENT FORM
// ======================================

function validatePaymentForm() {

    if (!invoiceSelect.value || !currentBalance) {

        throw new Error("Select an invoice");

    }

    const invoiceId = Number(invoiceSelect.value);

    const amount = amountInput.value.trim();

    if (

        !Number.isSafeInteger(invoiceId) ||

        invoiceId <= 0

    ) {

        throw new Error("Invalid invoice ID");

    }

    if (

        !/^\d+(\.\d{1,2})?$/.test(amount) ||

        Number(amount) <= 0

    ) {

        throw new Error("Enter a valid payment amount");

    }

    const enteredPaise = toPaise(amount);
    const outstandingPaise = toPaise(currentBalance.outstanding_balance);

    if (
        enteredPaise === null ||
        outstandingPaise === null ||
        enteredPaise > outstandingPaise
    ) {

        throw new Error(
            "Payment exceeds outstanding balance"
        );

    }

    return {

        invoice_id: invoiceId,

        // Send decimal as string
        amount,

        payment_method: paymentMethod.value,

        payment_date: paymentDate.value,

        transaction_reference: reference.value.trim() || null,

        notes: notes.value.trim() || null

    };

}


// ======================================
// 14. PENDING PAYMENT STORAGE
// ======================================

function getPendingStorageKey() {

    return `stockflow_payment_${currentUser.id}`;

}

function savePendingRequest(request) {

    sessionStorage.setItem(

        getPendingStorageKey(),

        JSON.stringify(request)

    );

    pendingRequest = request;

}

function clearPendingRequest() {

    sessionStorage.removeItem(
        getPendingStorageKey()
    );

    pendingRequest = null;

}


// ======================================
// 15. LOCK PAYMENT FORM
// ======================================

function lockPaymentForm(locked) {

    invoiceSelect.disabled = locked;

    amountInput.disabled = locked;

    paymentMethod.disabled = locked;

    paymentDate.disabled = locked;

    reference.disabled = locked;

    notes.disabled = locked;

    submitButton.disabled =

        locked ||

        !currentBalance ||

        Number(currentBalance.outstanding_balance) <= 0;

}


// ======================================
// 16. CREATE PAYMENT
// ======================================

async function createPayment(request) {

    return apiRequest(

        PAYMENT_API,

        "POST",

        request.data,

        request.key

    );

}


// ======================================
// 17. SUBMIT PENDING PAYMENT
// ======================================

async function submitPendingPayment() {

    if (isSubmitting || !pendingRequest) {

        return;

    }

    isSubmitting = true;

    lockPaymentForm(true);

    retryButton.disabled = true;

    submitButton.textContent = "Recording...";

    try {

        const payment = await createPayment(
            pendingRequest
        );

        clearPendingRequest();

        retryButton.hidden = true;
        discardPendingButton.hidden = true;

        showMessage(

            `${payment.payment_number} recorded successfully`,

            "success"

        );

        paymentForm.reset();

        currentBalance = null;

        displayBalance(null);

        setDefaultDate();

        currentPage = 1;

        await Promise.all([

            loadInvoices(),

            loadPayments()

        ]);

        invoiceSelect.value = String(payment.invoice_id);

        if (invoiceSelect.value) {

            await loadInvoiceBalance();

        }

        lockPaymentForm(false);

    } catch (error) {

        if (

            pendingRequest &&

            [400, 403, 404, 409, 422].includes(error.status)

        ) {

            clearPendingRequest();

            retryButton.hidden = true;
            discardPendingButton.hidden = true;

            showMessage(error.message, "error");

            await loadInvoiceBalance();

            lockPaymentForm(false);

        } else if (pendingRequest) {

            retryButton.hidden = false;
            discardPendingButton.hidden = false;

            showMessage(

                "Payment outcome uncertain. Retry the same payment.",

                "error"

            );

        } else {

            lockPaymentForm(false);

            showMessage(

                "Payment saved, but refresh failed: " + error.message,

                "error"

            );

        }

    } finally {

        isSubmitting = false;

        retryButton.disabled = false;

        submitButton.textContent = "Record Payment";

        if (!pendingRequest) {

            lockPaymentForm(false);

        }

    }

}


// ======================================
// 18. HANDLE PAYMENT SUBMISSION
// ======================================

async function handlePaymentSubmit(event) {

    event.preventDefault();

    if (isSubmitting || pendingRequest) {

        return;

    }

    try {

        const data = validatePaymentForm();

        if (!confirm("Record this customer payment?")) {

            return;

        }

        savePendingRequest({

            key: crypto.randomUUID(),

            data

        });

        await submitPendingPayment();

    } catch (error) {

        showMessage(error.message, "error");

    }

}


// ======================================
// 19. CREATE TABLE CELL
// ======================================

function createCell(value) {

    const cell = document.createElement("td");

    cell.textContent = String(value ?? "");

    return cell;

}


// ======================================
// 20. RENDER PAYMENT HISTORY
// ======================================

function renderPayments(payments) {

    paymentTable.replaceChildren();

    payments.forEach(function (payment) {

        const row = document.createElement("tr");

        row.append(

            createCell(payment.payment_number),

            createCell(payment.invoice_number),

            createCell(formatCurrency(payment.amount)),

            createCell(payment.payment_method),

            createCell(payment.payment_date),

            createCell(payment.transaction_reference || "—")

        );

        paymentTable.appendChild(row);

    });

}


// ======================================
// 21. LOAD PAYMENT HISTORY
// ======================================

async function loadPayments() {

    if (isLoading) {

        return;

    }

    isLoading = true;

    previousButton.disabled = true;

    nextButton.disabled = true;

    const tableStatus = document.getElementById("tableStatus");

    try {

        const data = await apiRequest(

            `${PAYMENT_API}?page=${currentPage}` +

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
            return await loadPayments();

        }

        renderPayments(data.items);

        tableStatus.textContent = data.items.length

            ? `${data.total} payment records`

            : "No payments found";

    } catch (error) {

        paymentTable.replaceChildren();

        totalRecords = 0;

        tableStatus.textContent = "Unable to load payments";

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
// 22. EVENT LISTENERS
// ======================================

invoiceSelect.addEventListener(
    "change",
    loadInvoiceBalance
);

paymentForm.addEventListener(
    "submit",
    handlePaymentSubmit
);

retryButton.addEventListener(
    "click",
    submitPendingPayment
);

discardPendingButton.addEventListener(
    "click",
    async function () {

        clearPendingRequest();

        retryButton.hidden = true;
        discardPendingButton.hidden = true;

        lockPaymentForm(false);

        showMessage(
            "Pending payment request discarded.",
            "success"
        );

        await loadInvoiceBalance();

    }
);

document.getElementById("refreshButton")

    .addEventListener("click", loadPayments);

previousButton.addEventListener("click", function () {

    if (currentPage > 1 && !isLoading) {

        currentPage--;

        loadPayments();

    }

});

nextButton.addEventListener("click", function () {

    if (

        currentPage < Math.ceil(totalRecords / PAGE_SIZE) &&

        !isLoading

    ) {

        currentPage++;

        loadPayments();

    }

});

document.getElementById("logoutButton")

    .addEventListener("click", logout);


// ======================================
// 23. INITIALIZE PAYMENTS MODULE
// ======================================

async function initializePayments() {

    try {

        await verifySession();

        document.getElementById("loadingSection").hidden = true;

        document.getElementById("appContent").hidden = false;

        document.getElementById("paymentSection").hidden =

            !canRecordPayment();

        await loadPayments();

        if (!canRecordPayment()) {

            return;

        }

        setDefaultDate();

        await loadInvoices();

        const saved = sessionStorage.getItem(

            getPendingStorageKey()

        );

        if (saved) {

            try {

                const parsed = JSON.parse(saved);

                if (parsed && parsed.key && parsed.data) {

                    pendingRequest = parsed;

                    if (parsed.data.invoice_id) {
                        invoiceSelect.value = String(parsed.data.invoice_id);
                        if (invoiceSelect.value) {
                            await loadInvoiceBalance();
                        }
                    }

                    amountInput.value = parsed.data.amount || "";
                    paymentMethod.value = parsed.data.payment_method || "CASH";
                    paymentDate.value = parsed.data.payment_date || paymentDate.value;
                    reference.value = parsed.data.transaction_reference || "";
                    notes.value = parsed.data.notes || "";

                    lockPaymentForm(true);

                    retryButton.hidden = false;
                    discardPendingButton.hidden = false;

                    showMessage(
                        "An unfinished payment exists. Retry the same request or discard it.",
                        "error"
                    );

                    return;

                }

                clearPendingRequest();

            } catch {

                clearPendingRequest();

            }

        }

        const parameters = new URLSearchParams(

            window.location.search

        );

        const invoiceId = parameters.get("invoice_id");

        if (invoiceId) {

            invoiceSelect.value = invoiceId;

            if (!invoiceSelect.value) {

                showMessage(
                    "Selected invoice is already paid or unavailable.",
                    "error"
                );

            } else {

                await loadInvoiceBalance();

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

initializePayments();