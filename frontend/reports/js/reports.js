// ======================================
// 1. API CONFIGURATION
// ======================================

const API_BASE_URL = window.STOCKFLOW_CONFIG.API_BASE_URL;

const REPORTS_API = `${API_BASE_URL}/reports`;

const PROFILE_API = `${API_BASE_URL}/auth/me`;

const WAREHOUSES_API = `${API_BASE_URL}/warehouses`;


// ======================================
// 2. GET HTML ELEMENTS
// ======================================

const loadingSection = document.getElementById("loadingSection");
const appContent = document.getElementById("appContent");

const reportButtons = document.getElementById("reportButtons");
const filterForm = document.getElementById("filterForm");

const startDate = document.getElementById("startDate");
const endDate = document.getElementById("endDate");
const warehouseId = document.getElementById("warehouseId");

const generateButton = document.getElementById("generateButton");
const resetButton = document.getElementById("resetButton");

const summaryCards = document.getElementById("summaryCards");

const reportTableHead = document.getElementById("reportTableHead");
const reportTableBody = document.getElementById("reportTableBody");

const exportButton = document.getElementById("exportButton");
const printButton = document.getElementById("printButton");

const previousButton = document.getElementById("previousButton");
const nextButton = document.getElementById("nextButton");

const pageInfo = document.getElementById("pageInfo");
const tableStatus = document.getElementById("tableStatus");

const message = document.getElementById("message");


// ======================================
// 3. REPORT CONFIGURATION
// ======================================

const ALL_ROLES = [

    "ADMIN",
    "MANAGER",
    "SALES_STAFF",
    "WAREHOUSE_STAFF"

];

const MANAGEMENT_ROLES = [

    "ADMIN",
    "MANAGER"

];

const SALES_ROLES = [

    "ADMIN",
    "MANAGER",
    "SALES_STAFF"

];

const REPORT_CONFIG = [

    {
        type: "sales",
        title: "Sales Report",
        roles: SALES_ROLES,
        dateFilters: true
    },

    {
        type: "purchases",
        title: "Purchase Report",
        roles: MANAGEMENT_ROLES,
        dateFilters: true
    },

    {
        type: "inventory",
        title: "Inventory Report",
        roles: ALL_ROLES,
        dateFilters: false
    },

    {
        type: "stock-movements",
        title: "Stock Movements",
        roles: ALL_ROLES,
        dateFilters: true
    },

    {
        type: "payments",
        title: "Payment Report",
        roles: SALES_ROLES,
        dateFilters: true
    },

    {
        type: "outstanding",
        title: "Outstanding Report",
        roles: SALES_ROLES,
        dateFilters: true
    }

];


// ======================================
// 4. MODULE STATE
// ======================================

let currentUser = null;

let selectedReport = null;

let currentPage = 1;

let totalPages = 0;

let isLoading = false;

let isExporting = false;

let reportReady = false;

let appliedFilters = {};

const PAGE_SIZE = 20;


// ======================================
// 5. AUTHENTICATION FUNCTIONS
// ======================================

function getAccessToken() {

    return sessionStorage.getItem("access_token");

}

function logout() {

    sessionStorage.removeItem("access_token");

    window.location.replace(
        "../authentication/login.html"
    );

}


// ======================================
// 6. MESSAGE FUNCTIONS
// ======================================

function showMessage(text, type) {

    message.textContent = text;

    message.className = type;

    message.hidden = false;

}

function clearMessage() {

    message.textContent = "";

    message.hidden = true;

}


// ======================================
// 7. API REQUEST FUNCTION
// ======================================

async function apiRequest(url, download = false) {

    const token = getAccessToken();

    if (!token) {

        logout();

        throw new Error("Authentication required");

    }

    const response = await fetch(url, {

        method: "GET",

        headers: {

            Authorization: `Bearer ${token}`

        },

        cache: "no-store",

        signal: AbortSignal.timeout(
            download ? 60000 : 15000
        )

    });

    if (
        response.status === 401 ||
        (url === PROFILE_API && response.status === 403)
    ) {

        logout();

        throw new Error("Session expired");

    }

    if (!response.ok) {

        let detail = `Request failed (${response.status})`;

        try {

            const data = await response.json();

            if (typeof data.detail === "string") {

                detail = data.detail;

            }

        } catch {

            // Use default error message

        }

        throw new Error(detail);

    }

    if (download) {

        return response.blob();

    }

    return response.json();

}


// ======================================
// 8. VERIFY USER SESSION
// ======================================

async function verifySession() {

    currentUser = await apiRequest(PROFILE_API);

    if (

        !currentUser.is_active ||

        !ALL_ROLES.includes(currentUser.role)

    ) {

        throw new Error("Access denied");

    }

    document.getElementById("currentUser")

        .textContent =

            `${currentUser.name} (${currentUser.role})`;

}


// ======================================
// 9. GET ALLOWED REPORTS
// ======================================

function getAllowedReports() {

    return REPORT_CONFIG.filter(

        report => report.roles.includes(
            currentUser.role
        )

    );

}


// ======================================
// 10. LOAD WAREHOUSE DROPDOWN
// ======================================

async function loadWarehouses() {

    const warehouses = [];

    let page = 1;

    while (true) {

        const data = await apiRequest(

            `${WAREHOUSES_API}?page=${page}&page_size=100`

        );

        const items = Array.isArray(data)

            ? data

            : data.items;

        if (!Array.isArray(items)) {

            throw new Error("Invalid warehouse response");

        }

        warehouses.push(...items);

        if (

            Array.isArray(data) ||

            items.length === 0 ||

            warehouses.length >= data.total ||

            items.length < 100

        ) {

            break;

        }

        page += 1;

    }

    warehouseId.replaceChildren();

    const defaultOption = document.createElement("option");

    defaultOption.value = "";

    defaultOption.textContent = "All Warehouses";

    warehouseId.appendChild(defaultOption);

    warehouses.forEach(function (warehouse) {

        const option = document.createElement("option");

        option.value = warehouse.id;

        const baseName =

            warehouse.warehouse_name

            ?? warehouse.name

            ?? `Warehouse ${warehouse.id}`;

        option.textContent = warehouse.is_active === false

            ? `${baseName} (Inactive)`

            : baseName;

        warehouseId.appendChild(option);

    });

}


// ======================================
// 11. RENDER REPORT BUTTONS
// ======================================

function renderReportButtons() {

    reportButtons.replaceChildren();

    getAllowedReports().forEach(function (report) {

        const button = document.createElement("button");

        button.type = "button";

        button.className = "report-button";

        button.textContent = report.title;

        button.disabled = isLoading || isExporting;

        if (report.type === selectedReport) {

            button.classList.add("active");

        }

        button.addEventListener("click", function () {

            selectReport(report.type);

        });

        reportButtons.appendChild(button);

    });

}


// ======================================
// 12. UPDATE FILTER AVAILABILITY
// ======================================

function updateFilterAvailability() {

    const config = REPORT_CONFIG.find(

        report => report.type === selectedReport

    );

    startDate.disabled = !config.dateFilters;

    endDate.disabled = !config.dateFilters;

    if (!config.dateFilters) {

        startDate.value = "";

        endDate.value = "";

    }

}


// ======================================
// 13. SELECT REPORT
// ======================================

async function selectReport(reportType) {

    if (isLoading || isExporting) {

        return;

    }

    if (!getAllowedReports().some(

        report => report.type === reportType

    )) {

        showMessage("Access denied", "error");

        return;

    }

    selectedReport = reportType;

    currentPage = 1;

    updateFilterAvailability();

    renderReportButtons();

    await generateNewReport();

}


// ======================================
// 14. VALIDATE FILTERS
// ======================================

function validateFilters() {

    if (

        startDate.value &&

        endDate.value &&

        startDate.value > endDate.value

    ) {

        throw new Error(

            "Start date cannot be after end date"

        );

    }

}


// ======================================
// 15. GET FILTER VALUES
// ======================================

function getFilterValues() {

    return {

        start_date: startDate.disabled
            ? ""
            : startDate.value,

        end_date: endDate.disabled
            ? ""
            : endDate.value,

        warehouse_id: warehouseId.value

    };

}


// ======================================
// 16. BUILD REPORT URL
// ======================================

function buildReportUrl(download = false) {

    const parameters = new URLSearchParams();

    Object.entries(appliedFilters).forEach(

        function ([key, value]) {

            if (value) {

                parameters.set(key, value);

            }

        }

    );

    if (download) {

        parameters.set("export_csv", "true");

    } else {

        parameters.set("page", currentPage);

        parameters.set("page_size", PAGE_SIZE);

    }

    return `${REPORTS_API}/${selectedReport}?${parameters}`;

}


// ======================================
// 17. FORMAT DISPLAY VALUES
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

function formatValue(value, dataType) {

    if (value === null || value === undefined) {

        return "—";

    }

    if (dataType === "currency") {

        return formatCurrency(value);

    }

    if (dataType === "number") {

        const num = Number(value);

        return Number.isFinite(num) ? num.toLocaleString("en-IN") : "—";

    }

    if (dataType === "date") {

        if (/^\d{4}-\d{2}-\d{2}$/.test(value)) {

            const [year, month, day] = value.split("-");

            return `${day}/${month}/${year}`;

        }

        const parsedDate = new Date(value);

        return Number.isNaN(parsedDate.getTime())
            ? String(value)
            : parsedDate.toLocaleDateString("en-IN");

    }

    if (dataType === "datetime") {

        const parsedDateTime = new Date(value);

        return Number.isNaN(parsedDateTime.getTime())
            ? String(value)
            : parsedDateTime.toLocaleString("en-IN", {
                year: "numeric",
                month: "short",
                day: "2-digit",
                hour: "2-digit",
                minute: "2-digit",
                second: "2-digit"
            });

    }

    return String(value);

}


// ======================================
// 18. CREATE SUMMARY CARD
// ======================================

function createSummaryCard(label, value) {

    const card = document.createElement("article");

    card.className = "summary-card";

    const title = document.createElement("p");

    title.textContent = label;

    const amount = document.createElement("h2");

    amount.textContent = value;

    card.append(title, amount);

    return card;

}


// ======================================
// 19. RENDER REPORT SUMMARY
// ======================================

function renderSummary(summary) {

    summaryCards.replaceChildren();

    const fields = [

        ["Total Records", summary.total_records, "number"],

        ["Total Amount", summary.total_amount, "currency"],

        ["Physical Stock", summary.physical_stock, "number"],

        ["Reserved Stock", summary.reserved_stock, "number"],

        ["Available Stock", summary.available_stock, "number"]

    ];

    fields.forEach(function ([label, value, type]) {

        if (value === null || value === undefined) {

            return;

        }

        summaryCards.appendChild(

            createSummaryCard(

                label,

                formatValue(value, type)

            )

        );

    });

}


// ======================================
// 20. RENDER TABLE HEADERS
// ======================================

function renderTableHeaders(columns) {

    reportTableHead.replaceChildren();

    const row = document.createElement("tr");

    columns.forEach(function (column) {

        const header = document.createElement("th");

        header.textContent = column.label;

        header.scope = "col";

        if (column.data_type === "currency") {

            header.className = "currency";

        }

        row.appendChild(header);

    });

    reportTableHead.appendChild(row);

}


// ======================================
// 21. RENDER TABLE RECORDS
// ======================================

function renderTableRows(columns, items) {

    reportTableBody.replaceChildren();

    if (items.length === 0) {

        tableStatus.textContent =

            "No records found for selected filters.";

        return;

    }

    items.forEach(function (item) {

        const row = document.createElement("tr");

        columns.forEach(function (column) {

            const cell = document.createElement("td");

            const value = item[column.key];

            cell.textContent = formatValue(

                value,

                column.data_type

            );

            if (column.data_type === "currency") {

                cell.classList.add("currency");

            }

            if (value === "LOW STOCK") {

                cell.classList.add("low-stock");

            }

            if (value === "OUT OF STOCK") {

                cell.classList.add("negative");

            }

            if (value === "IN STOCK") {

                cell.classList.add("positive");

            }

            row.appendChild(cell);

        });

        reportTableBody.appendChild(row);

    });

}


// ======================================
// 22. UPDATE PAGINATION
// ======================================

function updatePagination() {

    pageInfo.textContent = totalPages === 0

        ? "Page 0 of 0"

        : `Page ${currentPage} of ${totalPages}`;

    previousButton.disabled =

        isLoading ||

        isExporting ||

        !reportReady ||

        currentPage <= 1;

    nextButton.disabled =

        isLoading ||

        isExporting ||

        !reportReady ||

        currentPage >= totalPages;

}


// ======================================
// 23. RENDER COMPLETE REPORT
// ======================================

function renderReport(data) {

    document.getElementById("reportTitle")

        .textContent = data.title;

    document.getElementById("generatedAt")

        .textContent =

            `Generated: ${formatValue(data.generated_at, "datetime")}`;

    const warehouseLabel =

        Array.from(warehouseId.options).find(

            option => option.value === appliedFilters.warehouse_id

        )?.textContent ?? "All Warehouses";

    document.getElementById("appliedFilters")

        .textContent =

            `From: ${appliedFilters.start_date || "Any date"} | ` +

            `To: ${appliedFilters.end_date || "Any date"} | ` +

            `Warehouse: ${warehouseLabel}`;

    renderSummary(data.summary);

    renderTableHeaders(data.columns);

    renderTableRows(data.columns, data.items);

    currentPage = data.page;

    totalPages = data.total_pages;

    if (data.items.length > 0) {

        const first = (currentPage - 1) * PAGE_SIZE + 1;

        const last = first + data.items.length - 1;

        tableStatus.textContent =

            `Showing ${first}–${last} of ` +

            `${data.summary.total_records} records`;

    }

    reportReady = true;

}


// ======================================
// 24. CLEAR OLD REPORT
// ======================================

function clearReport() {

    reportReady = false;

    totalPages = 0;

    summaryCards.replaceChildren();

    reportTableHead.replaceChildren();

    reportTableBody.replaceChildren();

    document.getElementById("reportTitle")

        .textContent = "Report";

    document.getElementById("generatedAt")

        .textContent = "";

    document.getElementById("appliedFilters")

        .textContent = "";

    tableStatus.textContent = "";

}


// ======================================
// 25. UPDATE CONTROL STATE
// ======================================

function updateControls() {

    const busy = isLoading || isExporting;

    generateButton.disabled = busy;

    resetButton.disabled = busy;

    warehouseId.disabled = busy;

    const config = REPORT_CONFIG.find(

        report => report.type === selectedReport

    );

    startDate.disabled = busy || !config?.dateFilters;

    endDate.disabled = busy || !config?.dateFilters;

    exportButton.disabled = busy || !reportReady;

    printButton.disabled = busy || !reportReady;

    generateButton.textContent = isLoading

        ? "Generating..."

        : "Generate Report";

    exportButton.textContent = isExporting

        ? "Exporting..."

        : "Download CSV";

    renderReportButtons();

    updatePagination();

}


// ======================================
// 26. LOAD REPORT DATA
// ======================================

async function loadReport() {

    if (isLoading || isExporting) {

        return;

    }

    isLoading = true;

    clearMessage();

    clearReport();

    updateControls();

    tableStatus.textContent = "Loading report...";

    try {

        const data = await apiRequest(

            buildReportUrl()

        );

        renderReport(data);

        showMessage(

            "Report generated successfully",

            "success"

        );

    } catch (error) {

        clearReport();

        tableStatus.textContent = "Report unavailable";

        showMessage(error.message, "error");

    } finally {

        isLoading = false;

        updateControls();

    }

}


// ======================================
// 27. GENERATE NEW FILTERED REPORT
// ======================================

async function generateNewReport() {

    if (isLoading || isExporting) {

        return;

    }

    try {

        validateFilters();

        appliedFilters = getFilterValues();

        currentPage = 1;

        await loadReport();

    } catch (error) {

        showMessage(error.message, "error");

    }

}


// ======================================
// 28. RESET FILTERS
// ======================================

async function resetFilters() {

    startDate.value = "";

    endDate.value = "";

    warehouseId.value = "";

    await generateNewReport();

}


// ======================================
// 29. EXPORT CSV REPORT
// ======================================

async function downloadReport() {

    if (

        isExporting ||

        isLoading ||

        !reportReady

    ) {

        return;

    }

    isExporting = true;

    updateControls();

    let downloadUrl = null;

    try {

        const blob = await apiRequest(

            buildReportUrl(true),

            true

        );

        downloadUrl = URL.createObjectURL(blob);

        const link = document.createElement("a");

        link.href = downloadUrl;

        link.download =

            `stockflow-${selectedReport}.csv`;

        document.body.appendChild(link);

        link.click();

        link.remove();

        showMessage(

            "CSV report downloaded successfully",

            "success"

        );

    } catch (error) {

        showMessage(error.message, "error");

    } finally {

        if (downloadUrl) {

            const url = downloadUrl;

            setTimeout(

                () => URL.revokeObjectURL(url),

                1000

            );

        }

        isExporting = false;

        updateControls();

    }

}


// ======================================
// 30. PRINT CURRENT REPORT PAGE
// ======================================

function printReport() {

    if (reportReady && !isLoading && !isExporting) {

        window.print();

    }

}


// ======================================
// 31. EVENT LISTENERS
// ======================================

filterForm.addEventListener(

    "submit",

    async function (event) {

        event.preventDefault();

        await generateNewReport();

    }

);

resetButton.addEventListener(

    "click",

    resetFilters

);

exportButton.addEventListener(

    "click",

    downloadReport

);

printButton.addEventListener(

    "click",

    printReport

);

previousButton.addEventListener(

    "click",

    async function () {

        if (currentPage > 1 && !isLoading && !isExporting) {

            currentPage -= 1;

            await loadReport();

        }

    }

);

nextButton.addEventListener(

    "click",

    async function () {

        if (currentPage < totalPages && !isLoading && !isExporting) {

            currentPage += 1;

            await loadReport();

        }

    }

);

document.getElementById("logoutButton")

    .addEventListener("click", logout);


// ======================================
// 32. INITIALIZE REPORTS MODULE
// ======================================

async function initializeReports() {

    try {

        await verifySession();

        const allowedReports = getAllowedReports();

        if (allowedReports.length === 0) {

            throw new Error("No report access");

        }

        selectedReport = allowedReports[0].type;

        updateFilterAvailability();

        renderReportButtons();

        await loadWarehouses();

        loadingSection.hidden = true;

        appContent.hidden = false;

        await generateNewReport();

    } catch (error) {

        appContent.hidden = true;

        loadingSection.hidden = false;

        loadingSection.replaceChildren();
        const errSpan = document.createElement("span");
        errSpan.textContent = `${error.message} `;
        const backLink = document.createElement("a");
        backLink.href = "../dashboard/dashboard.html";
        backLink.textContent = "Back to Dashboard";
        loadingSection.append(errSpan, backLink);

    }

}


// ======================================
// 33. BROWSER BACK BUTTON PROTECTION
// ======================================

window.addEventListener(

    "pageshow",

    function (event) {

        if (event.persisted) {

            window.location.reload();

        }

    }

);

initializeReports();