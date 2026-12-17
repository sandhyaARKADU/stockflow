// ======================================
// 1. BACKEND API CONFIGURATION
// ======================================

const API_BASE_URL = window.STOCKFLOW_CONFIG.API_BASE_URL;

const INVENTORY_API = `${API_BASE_URL}/inventory`;

const PRODUCT_API = `${API_BASE_URL}/products`;

const WAREHOUSE_API = `${API_BASE_URL}/warehouses`;

const PROFILE_API = `${API_BASE_URL}/auth/me`;

const LOGIN_PAGE = "../authentication/login.html";

const TOKEN_KEY = "access_token";


// ======================================
// 2. GET HTML ELEMENTS
// ======================================

const loadingSection =
    document.getElementById("loadingSection");

const appContent =
    document.getElementById("appContent");

const currentUserName =
    document.getElementById("currentUserName");

const logoutButton =
    document.getElementById("logoutButton");

const message =
    document.getElementById("message");

const totalRecordsElement =
    document.getElementById("totalRecords");

const totalProductsElement =
    document.getElementById("totalProducts");

const totalWarehousesElement =
    document.getElementById("totalWarehouses");

const inStockRecords =
    document.getElementById("inStockRecords");

const lowStockRecords =
    document.getElementById("lowStockRecords");

const outOfStockRecords =
    document.getElementById("outOfStockRecords");

const availabilityForm =
    document.getElementById("availabilityForm");

const productSelect =
    document.getElementById("productSelect");

const warehouseSelect =
    document.getElementById("warehouseSelect");

const checkButton =
    document.getElementById("checkButton");

const availabilityResult =
    document.getElementById("availabilityResult");

const physicalQuantity =
    document.getElementById("physicalQuantity");

const reservedQuantity =
    document.getElementById("reservedQuantity");

const availableQuantity =
    document.getElementById("availableQuantity");

const availabilityStatus =
    document.getElementById("availabilityStatus");

const searchInput =
    document.getElementById("searchInput");

const productFilter =
    document.getElementById("productFilter");

const warehouseFilter =
    document.getElementById("warehouseFilter");

const statusFilter =
    document.getElementById("statusFilter");

const searchButton =
    document.getElementById("searchButton");

const resetButton =
    document.getElementById("resetButton");

const refreshButton =
    document.getElementById("refreshButton");

const lowStockButton =
    document.getElementById("lowStockButton");

const inventoryTableBody =
    document.getElementById("inventoryTableBody");

const tableStatus =
    document.getElementById("tableStatus");

const previousButton =
    document.getElementById("previousButton");

const nextButton =
    document.getElementById("nextButton");

const pageInfo =
    document.getElementById("pageInfo");


// ======================================
// 3. MODULE STATE MANAGEMENT
// ======================================

let currentUser = null;

let products = [];

let warehouses = [];

let currentPage = 1;

let totalRecords = 0;

let isLoadingInventory = false;

let isCheckingAvailability = false;

let isRefreshing = false;

let lowStockMode = false;

const PAGE_SIZE = 20;

const ALLOWED_ROLES = [

    "ADMIN",

    "MANAGER",

    "SALES_STAFF",

    "WAREHOUSE_STAFF"

];


// ======================================
// 4. AUTHENTICATION MANAGEMENT
// ======================================

function getAccessToken() {

    return sessionStorage.getItem(TOKEN_KEY);

}


function redirectToLogin() {

    sessionStorage.removeItem(TOKEN_KEY);

    window.location.replace(LOGIN_PAGE);

}


function handleLogout() {

    redirectToLogin();

}


// ======================================
// 5. MESSAGE MANAGEMENT
// ======================================

function showMessage(text, type) {

    message.textContent = text;

    message.className = `message ${type}`;

    message.hidden = false;

}


function clearMessage() {

    message.textContent = "";

    message.hidden = true;

}


// ======================================
// 6. API ERROR HANDLING
// ======================================

async function getErrorMessage(response) {

    try {

        const data = await response.json();

        if (typeof data.detail === "string") {

            return data.detail;

        }

    } catch (error) {

        // Use fallback message

    }

    if (response.status === 422) {

        return "Invalid search or filter values.";

    }

    if (response.status === 403) {

        return "You do not have permission.";

    }

    return `Request failed (${response.status}).`;

}


// ======================================
// 7. AUTHENTICATED GET REQUEST
// ======================================

async function apiRequest(url) {

    const token = getAccessToken();

    if (!token) {

        redirectToLogin();

        throw new Error(
            "Authentication required."
        );

    }

    const response = await fetch(url, {

        method: "GET",

        headers: {

            "Authorization": `Bearer ${token}`

        },

        cache: "no-store",

        signal: AbortSignal.timeout(15000)

    });

    if (

        response.status === 401 ||

        (

            url === PROFILE_API &&

            response.status === 403

        )

    ) {

        redirectToLogin();

        throw new Error(
            "Session expired or unavailable."
        );

    }

    if (!response.ok) {

        throw new Error(
            await getErrorMessage(response)
        );

    }

    return await response.json();

}


// ======================================
// 8. VERIFY USER SESSION
// ======================================

async function verifySession() {

    if (!getAccessToken()) {

        redirectToLogin();

        return false;

    }

    currentUser = await apiRequest(
        PROFILE_API
    );

    if (!currentUser.is_active) {

        redirectToLogin();

        return false;

    }

    if (
        !ALLOWED_ROLES.includes(
            currentUser.role
        )
    ) {

        loadingSection.textContent =
            "Access denied.";

        return false;

    }

    currentUserName.textContent =
        `${currentUser.name} (${currentUser.role})`;

    return true;

}


// ======================================
// 9. FORMAT STOCK STATUS
// ======================================

function getStockStatusLabel(status) {

    const labels = {

        "IN_STOCK": "In Stock",

        "LOW_STOCK": "Low Stock",

        "OUT_OF_STOCK": "Out of Stock"

    };

    return labels[status] || "Unknown";

}


function getStockStatusClass(status) {

    const classes = {

        "IN_STOCK": "in-stock",

        "LOW_STOCK": "low-stock",

        "OUT_OF_STOCK": "out-of-stock"

    };

    return classes[status] || "";

}


// ======================================
// 10. LOAD PAGINATED MASTER DATA
// ======================================

async function loadAllMasterRecords(apiUrl) {

    const records = [];

    let page = 1;

    const pageSize = 100;

    while (true) {

        const parameters = new URLSearchParams({

            page: String(page),

            page_size: String(pageSize)

        });

        const data = await apiRequest(

            `${apiUrl}?${parameters.toString()}`

        );

        // Support non-paginated response
        if (Array.isArray(data)) {

            return data;

        }

        if (

            !Array.isArray(data.items) ||

            !Number.isInteger(data.total)

        ) {

            throw new Error(
                "Invalid master data response."
            );

        }

        records.push(...data.items);

        if (

            records.length >= data.total ||

            data.items.length === 0

        ) {

            break;

        }

        page++;

    }

    return records;

}


// ======================================
// 11. CREATE DROPDOWN OPTION
// ======================================

function createOption(value, label) {

    const option =
        document.createElement("option");

    option.value = String(value);

    option.textContent = label;

    return option;

}


// ======================================
// 12. LOAD PRODUCTS
// ======================================

async function loadProducts() {

    products = await loadAllMasterRecords(
        PRODUCT_API
    );

    productSelect.replaceChildren(

        createOption("", "Select Product")

    );

    productFilter.replaceChildren(

        createOption("", "All Products")

    );

    products.forEach(function (product) {

        const label =
            `${product.sku} - ${product.product_name}`;

        // Active products for availability
        if (product.is_active) {

            productSelect.appendChild(

                createOption(
                    product.id,
                    label
                )

            );

        }

        // Include inactive products in filters
        productFilter.appendChild(

            createOption(

                product.id,

                product.is_active
                    ? label
                    : `${label} (Inactive)`

            )

        );

    });

}


// ======================================
// 13. LOAD WAREHOUSES
// ======================================

async function loadWarehouses() {

    warehouses = await loadAllMasterRecords(
        WAREHOUSE_API
    );

    warehouseSelect.replaceChildren(

        createOption("", "Select Warehouse")

    );

    warehouseFilter.replaceChildren(

        createOption("", "All Warehouses")

    );

    warehouses.forEach(function (warehouse) {

        const name =
            warehouse.warehouse_name;

        if (warehouse.is_active) {

            warehouseSelect.appendChild(

                createOption(
                    warehouse.id,
                    name
                )

            );

        }

        warehouseFilter.appendChild(

            createOption(

                warehouse.id,

                warehouse.is_active
                    ? name
                    : `${name} (Inactive)`

            )

        );

    });

}


// ======================================
// 14. LOAD INVENTORY SUMMARY
// ======================================

async function loadInventorySummary() {

    try {

        const summary = await apiRequest(
            `${INVENTORY_API}/summary`
        );

        totalRecordsElement.textContent =
            summary.total_inventory_records;

        totalProductsElement.textContent =
            summary.total_products;

        totalWarehousesElement.textContent =
            summary.total_warehouses;

        inStockRecords.textContent =
            summary.in_stock_records;

        lowStockRecords.textContent =
            summary.low_stock_records;

        outOfStockRecords.textContent =
            summary.out_of_stock_records;

    } catch (error) {

        totalRecordsElement.textContent = "—";

        totalProductsElement.textContent = "—";

        totalWarehousesElement.textContent = "—";

        inStockRecords.textContent = "—";

        lowStockRecords.textContent = "—";

        outOfStockRecords.textContent = "—";

        showMessage(
            error.message,
            "error"
        );

    }

}


// ======================================
// 15. CREATE TABLE CELL
// ======================================

function createCell(value) {

    const cell =
        document.createElement("td");

    cell.textContent =
        String(value ?? "-");

    return cell;

}


// ======================================
// 16. CREATE STOCK STATUS CELL
// ======================================

function createStatusCell(record) {

    const cell =
        document.createElement("td");

    const status =
        document.createElement("span");

    status.textContent =
        getStockStatusLabel(
            record.stock_status
        );

    status.className =
        `status ${getStockStatusClass(record.stock_status)}`;

    cell.appendChild(status);

    // Display inactive master data
    if (

        !record.product_is_active ||

        !record.warehouse_is_active

    ) {

        const inactiveLabel =
            document.createElement("span");

        inactiveLabel.className =
            "inactive-label";

        inactiveLabel.textContent =
            "Inactive product or warehouse";

        cell.appendChild(inactiveLabel);

    }

    return cell;

}


// ======================================
// 17. RENDER INVENTORY RECORDS
// ======================================

function renderInventory(records) {

    inventoryTableBody.replaceChildren();

    records.forEach(function (record) {

        const row =
            document.createElement("tr");

        // SKU
        row.appendChild(
            createCell(record.sku)
        );

        // Product name
        row.appendChild(
            createCell(record.product_name)
        );

        // Warehouse
        row.appendChild(
            createCell(record.warehouse_name)
        );

        // Unit
        row.appendChild(
            createCell(record.unit)
        );

        // Physical quantity
        row.appendChild(
            createCell(record.physical_quantity)
        );

        // Reserved quantity
        row.appendChild(
            createCell(record.reserved_quantity)
        );

        // Available quantity
        const availableCell = createCell(
            record.available_quantity
        );

        availableCell.className =
            "available-cell";

        row.appendChild(availableCell);

        // Reorder level
        row.appendChild(
            createCell(record.reorder_level)
        );

        // Stock status
        row.appendChild(
            createStatusCell(record)
        );

        // Updated timestamp
        row.appendChild(

            createCell(

                new Date(
                    record.updated_at
                ).toLocaleString("en-IN")

            )

        );

        inventoryTableBody.appendChild(row);

    });

}


// ======================================
// 18. UPDATE PAGINATION
// ======================================

function updatePagination() {

    const totalPages = Math.max(

        1,

        Math.ceil(totalRecords / PAGE_SIZE)

    );

    pageInfo.textContent =
        `Page ${currentPage} of ${totalPages}`;

    previousButton.disabled =

        isLoadingInventory ||

        currentPage <= 1;

    nextButton.disabled =

        isLoadingInventory ||

        currentPage >= totalPages;

}


// ======================================
// 19. SET INVENTORY LOADING STATE
// ======================================

function setInventoryLoading(loading) {

    isLoadingInventory = loading;

    searchButton.disabled = loading;

    resetButton.disabled = loading;

    refreshButton.disabled = loading;

    lowStockButton.disabled = loading;

    searchInput.disabled = loading;

    productFilter.disabled = loading;

    warehouseFilter.disabled = loading;

    statusFilter.disabled = loading;

    updatePagination();

}


// ======================================
// 20. BUILD INVENTORY QUERY PARAMETERS
// ======================================

function buildInventoryParameters() {

    const parameters = new URLSearchParams({

        page: String(currentPage),

        page_size: String(PAGE_SIZE)

    });

    if (warehouseFilter.value) {

        parameters.set(

            "warehouse_id",

            warehouseFilter.value

        );

    }

    // Low stock endpoint supports warehouse filter
    if (lowStockMode) {

        return parameters;

    }

    if (searchInput.value.trim()) {

        parameters.set(

            "search",

            searchInput.value.trim()

        );

    }

    if (productFilter.value) {

        parameters.set(

            "product_id",

            productFilter.value

        );

    }

    if (statusFilter.value) {

        parameters.set(

            "stock_status",

            statusFilter.value

        );

    }

    return parameters;

}


// ======================================
// 21. LOAD ALL INVENTORY
// ======================================

async function loadInventory() {

    if (isLoadingInventory) {

        return;

    }

    setInventoryLoading(true);

    tableStatus.textContent =
        "Loading inventory...";

    try {

        const endpoint = lowStockMode

            ? `${INVENTORY_API}/low-stock`

            : INVENTORY_API;

        let data;

        do {

            const parameters =
                buildInventoryParameters();

            // GET inventory from backend
            data = await apiRequest(

                `${endpoint}?${parameters.toString()}`

            );

            totalRecords = data.total;

            const totalPages = Math.max(

                1,

                Math.ceil(totalRecords / PAGE_SIZE)

            );

            if (currentPage <= totalPages) {

                break;

            }

            currentPage = totalPages;

        } while (true);

        renderInventory(data.items);

        if (data.items.length === 0) {

            tableStatus.textContent =

                "No inventory records found. " +

                "Stock records are created through " +

                "authorized stock transactions.";

        } else {

            tableStatus.textContent =
                `${totalRecords} matching records`;

        }

    } catch (error) {

        inventoryTableBody.replaceChildren();

        totalRecords = 0;

        currentPage = 1;

        tableStatus.textContent =
            "Unable to load inventory.";

        showMessage(
            error.message,
            "error"
        );

    } finally {

        setInventoryLoading(false);

    }

}


// ======================================
// 22. RENDER AVAILABILITY RESULT
// ======================================

function renderAvailability(data) {

    physicalQuantity.textContent =
        data.physical_quantity;

    reservedQuantity.textContent =
        data.reserved_quantity;

    availableQuantity.textContent =
        data.available_quantity;

    let statusText = getStockStatusLabel(
        data.stock_status
    );

    if (!data.inventory_exists) {

        statusText +=
            " — No stock record exists yet.";

    }

    if (

        !data.product_is_active ||

        !data.warehouse_is_active

    ) {

        statusText +=
            " — Product or warehouse is inactive.";

    }

    availabilityStatus.textContent =
        statusText;

    availabilityStatus.className =
        `status ${getStockStatusClass(data.stock_status)}`;

    availabilityResult.hidden = false;

}


// ======================================
// 23. CHECK PRODUCT AVAILABILITY
// ======================================

async function checkAvailability(event) {

    event.preventDefault();

    if (isCheckingAvailability) {

        return;

    }

    clearMessage();

    availabilityResult.hidden = true;

    if (

        !productSelect.value ||

        !warehouseSelect.value

    ) {

        showMessage(

            "Select a product and warehouse.",

            "error"

        );

        return;

    }

    isCheckingAvailability = true;

    checkButton.disabled = true;

    productSelect.disabled = true;

    warehouseSelect.disabled = true;

    checkButton.textContent =
        "Checking...";

    try {

        const parameters = new URLSearchParams({

            product_id: productSelect.value,

            warehouse_id: warehouseSelect.value

        });

        // GET product availability
        const data = await apiRequest(

            `${INVENTORY_API}/availability?${parameters.toString()}`

        );

        renderAvailability(data);

    } catch (error) {

        showMessage(
            error.message,
            "error"
        );

    } finally {

        isCheckingAvailability = false;

        checkButton.disabled = false;

        productSelect.disabled = false;

        warehouseSelect.disabled = false;

        checkButton.textContent =
            "Check Availability";

    }

}


// ======================================
// 24. SEARCH INVENTORY
// ======================================

function searchInventory() {

    if (isLoadingInventory) {

        return;

    }

    clearMessage();

    lowStockMode = false;

    currentPage = 1;

    loadInventory();

}


// ======================================
// 25. LOAD LOW STOCK RECORDS
// ======================================

function loadLowStock() {

    if (isLoadingInventory) {

        return;

    }

    clearMessage();

    // Clear filters not supported by low stock API
    searchInput.value = "";

    productFilter.value = "";

    statusFilter.value = "";

    lowStockMode = true;

    currentPage = 1;

    loadInventory();

}


// ======================================
// 26. RESET INVENTORY FILTERS
// ======================================

function resetFilters() {

    if (isLoadingInventory) {

        return;

    }

    clearMessage();

    searchInput.value = "";

    productFilter.value = "";

    warehouseFilter.value = "";

    statusFilter.value = "";

    lowStockMode = false;

    currentPage = 1;

    loadInventory();

}


// ======================================
// 27. REFRESH INVENTORY DATA
// ======================================

async function refreshInventory() {

    if (

        isRefreshing ||

        isLoadingInventory

    ) {

        return;

    }

    isRefreshing = true;

    clearMessage();

    availabilityResult.hidden = true;

    try {

        await Promise.all([

            loadInventorySummary(),

            loadInventory()

        ]);

    } finally {

        isRefreshing = false;

    }

}


// ======================================
// 28. EVENT LISTENERS
// ======================================

availabilityForm.addEventListener(

    "submit",

    checkAvailability

);

productSelect.addEventListener(

    "change",

    function () {

        availabilityResult.hidden = true;

    }

);

warehouseSelect.addEventListener(

    "change",

    function () {

        availabilityResult.hidden = true;

    }

);

searchButton.addEventListener(

    "click",

    searchInventory

);

resetButton.addEventListener(

    "click",

    resetFilters

);

refreshButton.addEventListener(

    "click",

    refreshInventory

);

lowStockButton.addEventListener(

    "click",

    loadLowStock

);

productFilter.addEventListener(

    "change",

    searchInventory

);

warehouseFilter.addEventListener(

    "change",

    function () {

        currentPage = 1;

        loadInventory();

    }

);

statusFilter.addEventListener(

    "change",

    searchInventory

);

searchInput.addEventListener(

    "keydown",

    function (event) {

        if (event.key === "Enter") {

            event.preventDefault();

            searchInventory();

        }

    }

);

previousButton.addEventListener(

    "click",

    function () {

        if (

            currentPage > 1 &&

            !isLoadingInventory

        ) {

            currentPage--;

            loadInventory();

        }

    }

);

nextButton.addEventListener(

    "click",

    function () {

        const totalPages = Math.ceil(

            totalRecords / PAGE_SIZE

        );

        if (

            currentPage < totalPages &&

            !isLoadingInventory

        ) {

            currentPage++;

            loadInventory();

        }

    }

);

logoutButton.addEventListener(

    "click",

    handleLogout

);


// ======================================
// 29. INITIALIZE INVENTORY MODULE
// ======================================

async function initializeInventory() {

    try {

        const authorized =
            await verifySession();

        if (!authorized) {

            return;

        }

        // Display application
        loadingSection.hidden = true;

        appContent.hidden = false;

        // Load summary and inventory
        await Promise.all([

            loadInventorySummary(),

            loadInventory()

        ]);

        // Load product and warehouse dropdowns
        const results = await Promise.allSettled([

            loadProducts(),

            loadWarehouses()

        ]);

        const productsLoaded =
            results[0].status === "fulfilled";

        const warehousesLoaded =
            results[1].status === "fulfilled";

        if (!productsLoaded) {

            productSelect.replaceChildren(

                createOption(
                    "",
                    "Products unavailable"
                )

            );

            showMessage(

                results[0].reason.message,

                "error"

            );

        }

        if (!warehousesLoaded) {

            warehouseSelect.replaceChildren(

                createOption(
                    "",
                    "Warehouses unavailable"
                )

            );

            showMessage(

                results[1].reason.message,

                "error"

            );

        }

        // Enable availability checker
        checkButton.disabled =

            !productsLoaded ||

            !warehousesLoaded ||

            !products.some(
                product => product.is_active
            ) ||

            !warehouses.some(
                warehouse => warehouse.is_active
            );

    } catch (error) {

        loadingSection.textContent =
            `Unable to initialize: ${error.message}`;

    }

}


// ======================================
// 30. REVALIDATE RESTORED PAGE
// ======================================

window.addEventListener(

    "pageshow",

    function (event) {

        if (event.persisted) {

            window.location.reload();

        }

    }

);


// ======================================
// 31. START INVENTORY MODULE
// ======================================

initializeInventory();