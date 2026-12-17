// ======================================
// 1. API CONFIGURATION
// ======================================

const API_BASE_URL = window.STOCKFLOW_CONFIG.API_BASE_URL;

const DASHBOARD_API = `${API_BASE_URL}/dashboard`;

const PROFILE_API = `${API_BASE_URL}/auth/me`;


// ======================================
// 2. GET HTML ELEMENTS
// ======================================

const loadingSection = document.getElementById("loadingSection");

const appContent = document.getElementById("appContent");

const summaryCards = document.getElementById("summaryCards");

const lowStockTable = document.getElementById("lowStockTable");

const transactionTable = document.getElementById("transactionTable");

const refreshButton = document.getElementById("refreshButton");

const message = document.getElementById("message");


// ======================================
// 3. MODULE STATE
// ======================================

let currentUser = null;

let isLoading = false;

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


// ======================================
// 4. NAVIGATION CONFIGURATION
// ======================================

const MODULE_LINKS = [

    {
        name: "Dashboard",
        href: "dashboard.html",
        roles: ALL_ROLES
    },

    {
        name: "Workspace",
        href: "../authentication/session.html",
        roles: ALL_ROLES
    },

    {
        name: "Users",
        href: "../users/users.html",
        roles: ["ADMIN"]
    },

    {
        name: "Categories",
        href: "../categories/categories.html",
        roles: ALL_ROLES
    },

    {
        name: "Suppliers",
        href: "../suppliers/suppliers.html",
        roles: MANAGEMENT_ROLES
    },

    {
        name: "Customers",
        href: "../customers/customers.html",
        roles: SALES_ROLES
    },

    {
        name: "Warehouses",
        href: "../warehouses/warehouses.html",
        roles: ALL_ROLES
    },

    {
        name: "Products",
        href: "../products/products.html",
        roles: ALL_ROLES
    },

    {
        name: "Inventory",
        href: "../inventory/inventory.html",
        roles: ALL_ROLES
    },

    {
        name: "Purchase Orders",
        href: "../purchase_orders/purchase_orders.html",
        roles: [
            "ADMIN",
            "MANAGER",
            "WAREHOUSE_STAFF"
        ]
    },

    {
        name: "Stock In",
        href: "../stock_in/stock_in.html",
        roles: [
            "ADMIN",
            "MANAGER",
            "WAREHOUSE_STAFF"
        ]
    },

    {
        name: "Sales Orders",
        href: "../sales_orders/sales_orders.html",
        roles: SALES_ROLES
    },

    {
        name: "Stock Out",
        href: "../stock_out/stock_out.html",
        roles: [
            "ADMIN",
            "MANAGER",
            "WAREHOUSE_STAFF"
        ]
    },

    {
        name: "Billing & Payments",
        href: "../billing/billing.html",
        roles: SALES_ROLES
    },

    {
        name: "Reports",
        href: "../reports/reports.html",
        roles: ALL_ROLES
    },

    {
        name: "Change Password",
        href: "../authentication/change_password.html",
        roles: ALL_ROLES
    }

];


// ======================================
// 5. GET ACCESS TOKEN
// ======================================

function getAccessToken() {

    return sessionStorage.getItem("access_token");

}


// ======================================
// 6. LOGOUT FUNCTION
// ======================================

function logout() {

    sessionStorage.removeItem("access_token");

    window.location.replace(

        "../authentication/login.html"

    );

}


// ======================================
// 7. MESSAGE MANAGEMENT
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
// 8. API REQUEST FUNCTION
// ======================================

async function apiRequest(url) {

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
// 9. VERIFY USER SESSION
// ======================================

async function verifySession() {

    currentUser = await apiRequest(PROFILE_API);

    if (

        !currentUser.is_active ||

        !ALL_ROLES.includes(currentUser.role)

    ) {

        throw new Error("Access denied");

    }

}


// ======================================
// 10. DISPLAY USER INFORMATION
// ======================================

function displayUserInformation() {

    document.getElementById("welcomeMessage")

        .textContent = `Welcome, ${currentUser.name}`;

    document.getElementById("userRole")

        .textContent = currentUser.role.replaceAll("_", " ");

}


// ======================================
// 11. BUILD ROLE-BASED NAVIGATION
// ======================================

function renderNavigation() {

    const navigation = document.getElementById("navigation");

    navigation.replaceChildren();

    MODULE_LINKS.forEach(function (module) {

        if (!module.roles.includes(currentUser.role)) {

            return;

        }

        const link = document.createElement("a");

        link.href = module.href;

        link.textContent = module.name;

        if (module.name === "Dashboard") {

            link.className = "active";

        }

        navigation.appendChild(link);

    });

}


// ======================================
// 12. FORMAT NUMBERS AND CURRENCY
// ======================================

function formatNumber(value) {

    const num = Number(value);

    return Number.isFinite(num) ? num.toLocaleString("en-IN") : "—";

}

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

function formatDate(value) {

    if (!value) {

        return "—";

    }

    const parsed = new Date(value);

    return Number.isNaN(parsed.getTime())
        ? String(value)
        : parsed.toLocaleString("en-IN");

}


// ======================================
// 13. CREATE SUMMARY CARD
// ======================================

function createSummaryCard(

    title,

    value,

    type = ""

) {

    const card = document.createElement("article");

    card.className = `summary-card ${type}`;

    const label = document.createElement("p");

    label.textContent = title;

    const amount = document.createElement("h2");

    amount.textContent = value;

    card.append(label, amount);

    return card;

}


// ======================================
// 14. RENDER DASHBOARD SUMMARY
// ======================================

function renderSummary(data) {

    summaryCards.replaceChildren();

    const cards = [

        ["Total Products", data.total_products, false, ""],

        ["Total Categories", data.total_categories, false, ""],

        ["Total Suppliers", data.total_suppliers, false, ""],

        ["Total Customers", data.total_customers, false, ""],

        ["Total Warehouses", data.total_warehouses, false, ""],

        ["Total Sales", data.total_sales, true, "success"],

        ["Total Purchases", data.total_purchases, true, ""],

        ["Total Invoiced", data.total_invoiced, true, ""],

        ["Payments Received", data.total_payments, true, "success"],

        ["Outstanding Balance", data.outstanding_balance, true, "warning"],

        ["Available Stock", data.available_stock, false, "success"],

        ["Low Stock Items", data.low_stock_count, false, "danger"],

        ["Pending Sales Orders", data.pending_sales_orders, false, "warning"],

        ["Pending Purchase Orders", data.pending_purchase_orders, false, "warning"]

    ];

    cards.forEach(function (item) {

        const [title, value, currency, type] = item;

        // Restricted values are not displayed

        if (value === null || value === undefined) {

            return;

        }

        const formattedValue = currency

            ? formatCurrency(value)

            : formatNumber(value);

        summaryCards.appendChild(

            createSummaryCard(

                title,

                formattedValue,

                type

            )

        );

    });

    document.getElementById("lastUpdated")

        .textContent =

            `Summary generated: ${formatDate(data.generated_at)}`;

}


// ======================================
// 15. RENDER INVENTORY OVERVIEW
// ======================================

function renderInventory(data) {

    const physical = Number(data.physical_stock);

    const reserved = Number(data.reserved_stock);

    const available = Number(data.available_stock);

    document.getElementById("physicalStock")

        .textContent = formatNumber(physical);

    document.getElementById("reservedStock")

        .textContent = formatNumber(reserved);

    document.getElementById("availableStock")

        .textContent = formatNumber(available);

    const reservedPercentage = physical > 0

        ? reserved / physical * 100

        : 0;

    const availablePercentage = physical > 0

        ? available / physical * 100

        : 0;

    document.getElementById("reservedBar")

        .style.width = `${reservedPercentage}%`;

    document.getElementById("availableBar")

        .style.width = `${availablePercentage}%`;

}


// ======================================
// 16. CREATE TABLE CELL
// ======================================

function createCell(value, className = "") {

    const cell = document.createElement("td");

    cell.textContent = String(value ?? "—");

    cell.className = className;

    return cell;

}


// ======================================
// 17. RENDER LOW STOCK PRODUCTS
// ======================================

function renderLowStock(products) {

    lowStockTable.replaceChildren();

    const statusMessage = document.getElementById(

        "lowStockMessage"

    );

    if (products.length === 0) {

        statusMessage.textContent =

            "No low stock alerts found.";

        return;

    }

    statusMessage.textContent =

        `Showing ${products.length} low stock entries`;

    products.forEach(function (product) {

        const row = document.createElement("tr");

        const isOutOfStock =

            Number(product.available_quantity) === 0;

        row.append(

            createCell(product.sku),

            createCell(product.product_name),

            createCell(product.warehouse_name),

            createCell(

                product.available_quantity,

                "low-stock"

            ),

            createCell(product.reorder_level),

            createCell(

                isOutOfStock

                    ? "OUT OF STOCK"

                    : "LOW STOCK",

                isOutOfStock

                    ? "out-of-stock"

                    : "low-stock"

            )

        );

        lowStockTable.appendChild(row);

    });

}


// ======================================
// 18. FORMAT STOCK MOVEMENT
// ======================================

function formatMovement(value) {

    const quantity = Number(value);

    return quantity > 0

        ? `+${quantity}`

        : String(quantity);

}

function movementClass(value) {

    if (Number(value) > 0) {

        return "positive";

    }

    if (Number(value) < 0) {

        return "negative";

    }

    return "";

}


// ======================================
// 19. RENDER RECENT TRANSACTIONS
// ======================================

function renderTransactions(transactions) {

    transactionTable.replaceChildren();

    const statusMessage = document.getElementById(

        "transactionMessage"

    );

    if (transactions.length === 0) {

        statusMessage.textContent =

            "No stock transactions found.";

        return;

    }

    statusMessage.textContent =

        `Showing ${transactions.length} recent transactions`;

    transactions.forEach(function (transaction) {

        const row = document.createElement("tr");

        row.append(

            createCell(transaction.product_name),

            createCell(transaction.warehouse_name),

            createCell(transaction.movement_type),

            createCell(

                formatMovement(transaction.physical_change),

                movementClass(transaction.physical_change)

            ),

            createCell(

                formatMovement(transaction.reserved_change),

                movementClass(transaction.reserved_change)

            ),

            createCell(formatDate(transaction.created_at))

        );

        transactionTable.appendChild(row);

    });

}


// ======================================
// 20. CREATE CHART BAR
// ======================================

function createChartBar(

    value,

    maximum,

    className,

    label

) {

    const bar = document.createElement("div");

    bar.className = `chart-bar ${className}`;

    const percentage = maximum > 0

        ? Number(value) / maximum * 100

        : 0;

    bar.style.height = `${percentage}%`;

    bar.title = `${label}: ${formatCurrency(value)}`;

    bar.setAttribute("role", "img");

    bar.setAttribute("aria-label", bar.title);

    return bar;

}


// ======================================
// 21. RENDER MONTHLY TRENDS
// ======================================

function renderTrends(sales, purchases) {

    const chart = document.getElementById("trendChart");

    const legend = document.getElementById("trendLegend");

    chart.replaceChildren();

    legend.replaceChildren();

    const months = [

        ...new Set([

            ...sales.map(item => item.month),

            ...purchases.map(item => item.month)

        ])

    ].sort();

    const maximum = Math.max(

        1,

        ...sales.map(item => Number(item.total_amount)),

        ...purchases.map(item => Number(item.total_amount))

    );

    months.forEach(function (month) {

        const salesRecord = sales.find(

            item => item.month === month

        );

        const purchaseRecord = purchases.find(

            item => item.month === month

        );

        const column = document.createElement("div");

        column.className = "chart-column";

        const bars = document.createElement("div");

        bars.className = "chart-bars";

        if (sales.length > 0) {

            bars.appendChild(

                createChartBar(

                    salesRecord?.total_amount ?? 0,

                    maximum,

                    "sales-bar",

                    `${month} Sales`

                )

            );

        }

        if (purchases.length > 0) {

            bars.appendChild(

                createChartBar(

                    purchaseRecord?.total_amount ?? 0,

                    maximum,

                    "purchase-bar",

                    `${month} Purchases`

                )

            );

        }

        const label = document.createElement("p");

        label.className = "month-label";

        label.textContent = new Date(

            `${month}-01T00:00:00Z`

        ).toLocaleDateString(

            "en-IN",

            {

                month: "short",

                year: "2-digit",

                timeZone: "UTC"

            }

        );

        column.append(bars, label);

        chart.appendChild(column);

    });

    if (sales.length > 0) {

        const item = document.createElement("span");

        item.className = "legend-sales";

        item.textContent = "Sales";

        legend.appendChild(item);

    }

    if (purchases.length > 0) {

        const item = document.createElement("span");

        item.className = "legend-purchases";

        item.textContent = "Purchases";

        legend.appendChild(item);

    }

    document.getElementById("trendSection").hidden =

        months.length === 0;

}


// ======================================
// 22. LOAD DASHBOARD SUMMARY
// ======================================

async function loadSummary() {

    const data = await apiRequest(

        `${DASHBOARD_API}/summary`

    );

    renderSummary(data);

    renderInventory(data);

}


// ======================================
// 23. LOAD LOW STOCK PRODUCTS
// ======================================

async function loadLowStock() {

    const data = await apiRequest(

        `${DASHBOARD_API}/low-stock?limit=10`

    );

    renderLowStock(data);

}


// ======================================
// 24. LOAD RECENT TRANSACTIONS
// ======================================

async function loadRecentTransactions() {

    const data = await apiRequest(

        `${DASHBOARD_API}/recent-transactions?limit=10`

    );

    renderTransactions(data);

}


// ======================================
// 25. LOAD MONTHLY TRENDS
// ======================================

async function loadTrends() {

    const canViewSales = SALES_ROLES.includes(

        currentUser.role

    );

    const canViewPurchases = MANAGEMENT_ROLES.includes(

        currentUser.role

    );

    const [sales, purchases] = await Promise.all([

        canViewSales

            ? apiRequest(`${DASHBOARD_API}/sales-trend`)

            : Promise.resolve([]),

        canViewPurchases

            ? apiRequest(`${DASHBOARD_API}/purchase-trend`)

            : Promise.resolve([])

    ]);

    renderTrends(sales, purchases);

}


// ======================================
// 26. CLEAR FAILED DASHBOARD SECTIONS
// ======================================

function clearFailedSection(section) {

    if (section === "summary") {

        summaryCards.replaceChildren();

        document.getElementById("physicalStock")

            .textContent = "—";

        document.getElementById("reservedStock")

            .textContent = "—";

        document.getElementById("availableStock")

            .textContent = "—";

        document.getElementById("reservedBar")

            .style.width = "0%";

        document.getElementById("availableBar")

            .style.width = "0%";

        document.getElementById("lastUpdated")

            .textContent = "Summary unavailable";

    }

    if (section === "low stock") {

        lowStockTable.replaceChildren();

        document.getElementById("lowStockMessage")

            .textContent = "Unable to load low stock alerts";

    }

    if (section === "transactions") {

        transactionTable.replaceChildren();

        document.getElementById("transactionMessage")

            .textContent = "Unable to load transactions";

    }

    if (section === "trends") {

        document.getElementById("trendSection")

            .hidden = true;

    }

}


// ======================================
// 27. LOAD COMPLETE DASHBOARD
// ======================================

async function loadDashboard({ skipSessionVerify = false } = {}) {

    if (isLoading) {

        return;

    }

    isLoading = true;

    refreshButton.disabled = true;

    refreshButton.textContent = "Loading...";

    clearMessage();

    try {

        if (!skipSessionVerify) {

            // Recheck active user and role on manual refresh
            await verifySession();

            displayUserInformation();

            renderNavigation();

        }

        // Remove old data before loading

        clearFailedSection("summary");

        clearFailedSection("low stock");

        clearFailedSection("transactions");

        clearFailedSection("trends");

        const sections = [

            ["summary", loadSummary],

            ["low stock", loadLowStock],

            ["transactions", loadRecentTransactions],

            ["trends", loadTrends]

        ];

        const results = await Promise.allSettled(

            sections.map(item => item[1]())

        );

        const failedSections = [];

        results.forEach(function (result, index) {

            if (result.status === "rejected") {

                const section = sections[index][0];

                clearFailedSection(section);

                failedSections.push(section);

                console.error(

                    section,

                    result.reason

                );

            }

        });

        if (failedSections.length > 0) {

            showMessage(

                `Unable to load: ${failedSections.join(", ")}`,

                "error"

            );

        } else {

            showMessage(

                "Dashboard updated successfully",

                "success"

            );

        }

    } catch (error) {

        appContent.hidden = true;

        loadingSection.hidden = false;

        loadingSection.replaceChildren();
        const errText = document.createElement("span");
        errText.textContent = `${error.message} `;
        const loginLink = document.createElement("a");
        loginLink.href = "../authentication/login.html";
        loginLink.textContent = "Back to Login";
        loadingSection.append(errText, loginLink);

    } finally {

        isLoading = false;

        refreshButton.disabled = false;

        refreshButton.textContent = "Refresh Dashboard";

    }

}


// ======================================
// 28. EVENT LISTENERS
// ======================================

refreshButton.addEventListener(

    "click",

    () => loadDashboard()

);

document.getElementById("logoutButton")

    .addEventListener("click", logout);


// ======================================
// 29. INITIALIZE DASHBOARD
// ======================================

async function initializeDashboard() {

    try {

        await verifySession();

        displayUserInformation();

        renderNavigation();

        loadingSection.hidden = true;

        appContent.hidden = false;

        await loadDashboard({ skipSessionVerify: true });

    } catch (error) {

        loadingSection.replaceChildren();
        const errText = document.createElement("span");
        errText.textContent = `${error.message} `;
        const loginLink = document.createElement("a");
        loginLink.href = "../authentication/login.html";
        loginLink.textContent = "Back to Login";
        loadingSection.append(errText, loginLink);

    }

}


// ======================================
// 30. BROWSER BACK BUTTON PROTECTION
// ======================================

window.addEventListener("pageshow", function (event) {

    if (event.persisted) {

        window.location.reload();

    }

});

initializeDashboard();