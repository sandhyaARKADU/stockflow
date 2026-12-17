// ======================================
// 1. BACKEND API CONFIGURATION
// ======================================

const API_BASE_URL = window.STOCKFLOW_CONFIG.API_BASE_URL;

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

const formSection =
    document.getElementById("formSection");

const warehouseForm =
    document.getElementById("warehouseForm");

const formTitle =
    document.getElementById("formTitle");

const warehouseCodeInput =
    document.getElementById("warehouseCode");

const warehouseNameInput =
    document.getElementById("warehouseName");

const managerNameInput =
    document.getElementById("managerName");

const emailInput =
    document.getElementById("email");

const phoneInput =
    document.getElementById("phone");

const addressInput =
    document.getElementById("address");

const cityInput =
    document.getElementById("city");

const stateInput =
    document.getElementById("state");

const postalCodeInput =
    document.getElementById("postalCode");

const submitButton =
    document.getElementById("submitButton");

const cancelButton =
    document.getElementById("cancelButton");

const message =
    document.getElementById("message");

const warehousesTableBody =
    document.getElementById("warehousesTableBody");

const searchInput =
    document.getElementById("searchInput");

const statusFilter =
    document.getElementById("statusFilter");

const searchButton =
    document.getElementById("searchButton");

const resetButton =
    document.getElementById("resetButton");

const totalWarehouses =
    document.getElementById("totalWarehouses");

const tableStatus =
    document.getElementById("tableStatus");

const previousButton =
    document.getElementById("previousButton");

const nextButton =
    document.getElementById("nextButton");

const pageInfo =
    document.getElementById("pageInfo");

const logoutButton =
    document.getElementById("logoutButton");

const warehouseDialog =
    document.getElementById("warehouseDialog");

const warehouseDetails =
    document.getElementById("warehouseDetails");

const closeDialogButton =
    document.getElementById("closeDialogButton");


// ======================================
// 3. MODULE STATE MANAGEMENT
// ======================================

let currentUser = null;

let editingWarehouseId = null;

let currentPage = 1;

let totalRecords = 0;

let isSubmitting = false;

let isLoadingWarehouses = false;

let isEditingLoading = false;

let isStatusUpdating = false;

let isViewingWarehouse = false;

const PAGE_SIZE = 20;

const READ_ALLOWED_ROLES = [

    "ADMIN",

    "MANAGER",

    "SALES_STAFF",

    "WAREHOUSE_STAFF"

];

const WRITE_ALLOWED_ROLES = [

    "ADMIN",

    "MANAGER"

];


// ======================================
// 4. AUTHENTICATION TOKEN MANAGEMENT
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


function canManageWarehouses() {

    return currentUser !== null &&
        WRITE_ALLOWED_ROLES.includes(
            currentUser.role
        );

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

        return "Please enter valid warehouse information.";

    }

    if (response.status === 403) {

        return "You do not have permission.";

    }

    return `Request failed (${response.status}).`;

}


// ======================================
// 7. AUTHENTICATED API REQUEST
// ======================================

async function apiRequest(url, options = {}) {

    const token = getAccessToken();

    if (!token) {

        redirectToLogin();

        throw new Error(
            "Authentication required."
        );

    }

    const headers = {

        ...options.headers,

        "Authorization": `Bearer ${token}`

    };

    if (options.body) {

        headers["Content-Type"] =
            "application/json";

    }

    // Send API request
    const response = await fetch(url, {

        ...options,

        headers: headers,

        cache: "no-store",

        signal: AbortSignal.timeout(15000)

    });

    // Handle expired or inactive session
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

    // Handle API errors
    if (!response.ok) {

        const errorMessage =
            await getErrorMessage(response);

        throw new Error(errorMessage);

    }

    if (response.status === 204) {

        return null;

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

    // Retrieve authenticated user
    currentUser = await apiRequest(
        PROFILE_API
    );

    if (!currentUser.is_active) {

        redirectToLogin();

        return false;

    }

    // Verify module access
    if (
        !READ_ALLOWED_ROLES.includes(
            currentUser.role
        )
    ) {

        loadingSection.textContent =
            "Access denied.";

        return false;

    }

    currentUserName.textContent =
        `${currentUser.name} (${currentUser.role})`;

    // Only Admin and Manager can create or edit
    formSection.hidden =
        !canManageWarehouses();

    return true;

}


// ======================================
// 9. FORMAT DATE
// ======================================

function formatDate(value) {

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {

        return "-";

    }

    return date.toLocaleString("en-IN");

}


// ======================================
// 10. LOAD ALL WAREHOUSES
// ======================================

async function loadWarehouses() {

    if (isLoadingWarehouses) {

        return;

    }

    isLoadingWarehouses = true;

    searchButton.disabled = true;

    resetButton.disabled = true;

    statusFilter.disabled = true;

    updatePagination();

    tableStatus.textContent =
        "Loading warehouses...";

    try {

        let data;

        do {

            const parameters =
                new URLSearchParams();

            parameters.set(
                "page",
                currentPage
            );

            parameters.set(
                "page_size",
                PAGE_SIZE
            );

            // Add search parameter
            if (searchInput.value.trim()) {

                parameters.set(
                    "search",
                    searchInput.value.trim()
                );

            }

            // Add status filter
            if (statusFilter.value !== "") {

                parameters.set(
                    "is_active",
                    statusFilter.value
                );

            }

            // Send GET request
            data = await apiRequest(
                `${WAREHOUSE_API}?${parameters.toString()}`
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

        // Render warehouse records
        renderWarehouses(data.items);

        totalWarehouses.textContent =
            `Total: ${totalRecords}`;

        tableStatus.textContent =
            data.items.length === 0
                ? "No warehouses found."
                : "";

    } catch (error) {

        warehousesTableBody.replaceChildren();

        totalRecords = 0;

        currentPage = 1;

        totalWarehouses.textContent = "Total: —";

        tableStatus.textContent =
            "Unable to load warehouses.";

        showMessage(
            error.message,
            "error"
        );

    } finally {

        isLoadingWarehouses = false;

        searchButton.disabled = false;

        resetButton.disabled = false;

        statusFilter.disabled = false;

        updatePagination();

    }

}


// ======================================
// 11. CREATE TABLE CELL
// ======================================

function createCell(value) {

    const cell =
        document.createElement("td");

    cell.textContent =
        String(value ?? "-");

    return cell;

}


// ======================================
// 12. CREATE ACTION BUTTON
// ======================================

function createActionButton(
    label,
    className,
    callback
) {

    const button =
        document.createElement("button");

    button.type = "button";

    button.textContent = label;

    button.className =
        `button ${className}`;

    button.addEventListener(
        "click",
        callback
    );

    return button;

}


// ======================================
// 13. RENDER WAREHOUSE RECORDS
// ======================================

function renderWarehouses(warehouses) {

    warehousesTableBody.replaceChildren();

    warehouses.forEach(function (warehouse) {

        const row =
            document.createElement("tr");

        // Display warehouse information
        row.appendChild(
            createCell(warehouse.id)
        );

        row.appendChild(
            createCell(warehouse.warehouse_code)
        );

        row.appendChild(
            createCell(warehouse.warehouse_name)
        );

        row.appendChild(
            createCell(warehouse.manager_name)
        );

        row.appendChild(
            createCell(warehouse.city)
        );

        row.appendChild(
            createCell(warehouse.phone)
        );

        // Display warehouse status
        const statusCell =
            document.createElement("td");

        const statusLabel =
            document.createElement("span");

        statusLabel.textContent =
            warehouse.is_active
                ? "Active"
                : "Inactive";

        statusLabel.className =
            warehouse.is_active
                ? "status active"
                : "status inactive";

        statusCell.appendChild(statusLabel);

        row.appendChild(statusCell);

        // Create action container
        const actionCell =
            document.createElement("td");

        const actionContainer =
            document.createElement("div");

        actionContainer.className =
            "table-actions";

        // View button for all authorized roles
        const viewButton =
            createActionButton(

                "View",

                "button-secondary",

                function () {

                    viewWarehouse(warehouse.id);

                }

            );

        actionContainer.appendChild(
            viewButton
        );

        // Edit and status buttons
        if (canManageWarehouses()) {

            const editButton =
                createActionButton(

                    "Edit",

                    "button-primary",

                    function () {

                        startEditWarehouse(
                            warehouse.id
                        );

                    }

                );

            actionContainer.appendChild(
                editButton
            );

            const statusButton =
                createActionButton(

                    warehouse.is_active
                        ? "Deactivate"
                        : "Activate",

                    warehouse.is_active
                        ? "button-danger"
                        : "button-success",

                    function () {

                        changeWarehouseStatus(
                            warehouse,
                            statusButton
                        );

                    }

                );

            actionContainer.appendChild(
                statusButton
            );

        }

        actionCell.appendChild(
            actionContainer
        );

        row.appendChild(actionCell);

        warehousesTableBody.appendChild(row);

    });

}


// ======================================
// 14. VALIDATE WAREHOUSE FORM
// ======================================

function validateWarehouseForm() {

    const warehouseCode =
        warehouseCodeInput.value
            .trim()
            .toUpperCase();

    const warehouseName =
        warehouseNameInput.value.trim();

    const phone =
        phoneInput.value
            .trim()
            .replace(/[\s()-]/g, "");

    const postalCode =
        postalCodeInput.value.trim();

    // Validate warehouse code
    if (!/^[A-Z0-9_-]{2,30}$/.test(warehouseCode)) {

        throw new Error(
            "Enter a valid warehouse code."
        );

    }

    // Validate warehouse name
    if (
        warehouseName.length < 2 ||
        warehouseName.length > 150
    ) {

        throw new Error(
            "Warehouse name must contain 2 to 150 characters."
        );

    }

    // Validate email
    if (
        emailInput.value.trim() &&
        !emailInput.validity.valid
    ) {

        throw new Error(
            "Please enter a valid email address."
        );

    }

    // Validate optional phone number
    if (
        phone &&
        !/^\+?[0-9]{7,15}$/.test(phone)
    ) {

        throw new Error(
            "Please enter a valid phone number."
        );

    }

    // Validate city
    if (cityInput.value.trim().length < 2) {

        throw new Error(
            "Please enter a valid city."
        );

    }

    // Validate state
    if (stateInput.value.trim().length < 2) {

        throw new Error(
            "Please enter a valid state."
        );

    }

    // Validate postal code
    if (
        postalCode &&
        !/^[1-9][0-9]{5}$/.test(postalCode)
    ) {

        throw new Error(
            "Postal code must contain 6 digits."
        );

    }

    // Validate warehouse address
    if (
        addressInput.value.trim().length < 5 ||
        addressInput.value.trim().length > 500
    ) {

        throw new Error(
            "Address must contain 5 to 500 characters."
        );

    }

}


// ======================================
// 15. BUILD WAREHOUSE REQUEST DATA
// ======================================

function getWarehouseFormData() {

    return {

        warehouse_code:
            warehouseCodeInput.value
                .trim()
                .toUpperCase(),

        warehouse_name:
            warehouseNameInput.value.trim(),

        manager_name:
            managerNameInput.value.trim() || null,

        email:
            emailInput.value
                .trim()
                .toLowerCase() || null,

        phone:
            phoneInput.value
                .trim()
                .replace(/[\s()-]/g, "") || null,

        address:
            addressInput.value.trim(),

        city:
            cityInput.value.trim(),

        state:
            stateInput.value.trim(),

        postal_code:
            postalCodeInput.value.trim() || null

    };

}


// ======================================
// 16. CREATE WAREHOUSE
// ======================================

async function createWarehouse() {

    const warehouseData =
        getWarehouseFormData();

    // Send POST request
    return await apiRequest(
        WAREHOUSE_API,
        {

            method: "POST",

            body: JSON.stringify(warehouseData)

        }
    );

}


// ======================================
// 17. VIEW WAREHOUSE DETAILS
// ======================================

async function viewWarehouse(warehouseId) {

    if (isViewingWarehouse) {

        return;

    }

    isViewingWarehouse = true;

    try {

        // Retrieve warehouse using GET
        const warehouse = await apiRequest(
            `${WAREHOUSE_API}/${warehouseId}`
        );

        warehouseDetails.replaceChildren();

        const fields = [

            ["Warehouse ID", warehouse.id],

            ["Warehouse Code", warehouse.warehouse_code],

            ["Warehouse Name", warehouse.warehouse_name],

            ["Manager Name", warehouse.manager_name],

            ["Email", warehouse.email],

            ["Phone", warehouse.phone],

            ["Address", warehouse.address],

            ["City", warehouse.city],

            ["State", warehouse.state],

            ["Postal Code", warehouse.postal_code],

            [
                "Status",
                warehouse.is_active
                    ? "Active"
                    : "Inactive"
            ],

            [
                "Created At",
                formatDate(warehouse.created_at)
            ],

            [
                "Updated At",
                formatDate(warehouse.updated_at)
            ]

        ];

        // Display details safely
        fields.forEach(function ([label, value]) {

            const row =
                document.createElement("div");

            row.className = "detail-row";

            const labelElement =
                document.createElement("span");

            labelElement.className =
                "detail-label";

            labelElement.textContent =
                `${label}: `;

            const valueElement =
                document.createElement("span");

            valueElement.textContent =
                String(value ?? "-");

            row.appendChild(labelElement);

            row.appendChild(valueElement);

            warehouseDetails.appendChild(row);

        });

        if (!warehouseDialog.open) {

            warehouseDialog.showModal();

        }

    } catch (error) {

        showMessage(
            error.message,
            "error"
        );

    } finally {

        isViewingWarehouse = false;

    }

}


// ======================================
// 18. LOAD WAREHOUSE FOR EDITING
// ======================================

async function startEditWarehouse(warehouseId) {

    if (
        !canManageWarehouses() ||
        isSubmitting ||
        isEditingLoading ||
        isStatusUpdating
    ) {

        return;

    }

    clearMessage();

    isEditingLoading = true;

    submitButton.disabled = true;

    cancelButton.disabled = true;

    try {

        // Retrieve selected warehouse
        const warehouse = await apiRequest(
            `${WAREHOUSE_API}/${warehouseId}`
        );

        // Store editing warehouse ID
        editingWarehouseId = warehouse.id;

        // Populate form fields
        warehouseCodeInput.value =
            warehouse.warehouse_code;

        warehouseNameInput.value =
            warehouse.warehouse_name;

        managerNameInput.value =
            warehouse.manager_name || "";

        emailInput.value =
            warehouse.email || "";

        phoneInput.value =
            warehouse.phone || "";

        addressInput.value =
            warehouse.address;

        cityInput.value =
            warehouse.city;

        stateInput.value =
            warehouse.state;

        postalCodeInput.value =
            warehouse.postal_code || "";

        // Change form mode
        formTitle.textContent =
            "Update Warehouse";

        submitButton.textContent =
            "Update Warehouse";

        cancelButton.hidden = false;

        warehouseForm.scrollIntoView({

            behavior: "smooth"

        });

    } catch (error) {

        showMessage(
            error.message,
            "error"
        );

    } finally {

        isEditingLoading = false;

        submitButton.disabled = false;

        cancelButton.disabled = false;

    }

}


// ======================================
// 19. UPDATE WAREHOUSE
// ======================================

async function updateWarehouse() {

    const warehouseData =
        getWarehouseFormData();

    // Send PUT request
    return await apiRequest(
        `${WAREHOUSE_API}/${editingWarehouseId}`,
        {

            method: "PUT",

            body: JSON.stringify(warehouseData)

        }
    );

}


// ======================================
// 20. RESET WAREHOUSE FORM
// ======================================

function resetForm() {

    editingWarehouseId = null;

    warehouseForm.reset();

    formTitle.textContent =
        "Create New Warehouse";

    submitButton.textContent =
        "Create Warehouse";

    cancelButton.hidden = true;

}


// ======================================
// 21. REFRESH WAREHOUSE LIST
// ======================================

async function refreshWarehouses() {

    while (isLoadingWarehouses) {

        await new Promise(function (resolve) {

            setTimeout(resolve, 50);

        });

    }

    await loadWarehouses();

}


// ======================================
// 22. HANDLE FORM SUBMISSION
// ======================================

async function handleFormSubmit(event) {

    event.preventDefault();

    if (
        !canManageWarehouses() ||
        isSubmitting ||
        isEditingLoading ||
        isStatusUpdating
    ) {

        return;

    }

    clearMessage();

    isSubmitting = true;

    submitButton.disabled = true;

    cancelButton.disabled = true;

    try {

        // Validate form data
        validateWarehouseForm();

        // Check create or update mode
        if (editingWarehouseId !== null) {

            await updateWarehouse();

            showMessage(
                "Warehouse updated successfully.",
                "success"
            );

        } else {

            await createWarehouse();

            currentPage = 1;

            searchInput.value = "";

            statusFilter.value = "";

            showMessage(
                "Warehouse created successfully.",
                "success"
            );

        }

        // Reset form after success
        resetForm();

        // Reload database records
        await refreshWarehouses();

    } catch (error) {

        showMessage(
            error.message,
            "error"
        );

    } finally {

        isSubmitting = false;

        submitButton.disabled = false;

        cancelButton.disabled = false;

    }

}


// ======================================
// 23. ACTIVATE OR DEACTIVATE WAREHOUSE
// ======================================

async function changeWarehouseStatus(
    warehouse,
    actionButton
) {

    if (
        !canManageWarehouses() ||
        isStatusUpdating ||
        isSubmitting ||
        isEditingLoading
    ) {

        return;

    }

    const action = warehouse.is_active
        ? "deactivate"
        : "activate";

    // Confirm status modification
    const confirmed = window.confirm(
        `Are you sure you want to ${action} ${warehouse.warehouse_name}?`
    );

    if (!confirmed) {

        return;

    }

    clearMessage();

    isStatusUpdating = true;

    actionButton.disabled = true;

    try {

        // Send PATCH request
        await apiRequest(
            `${WAREHOUSE_API}/${warehouse.id}/${action}`,
            {

                method: "PATCH"

            }
        );

        showMessage(
            `Warehouse ${action}d successfully.`,
            "success"
        );

        // Reload warehouse list
        await refreshWarehouses();

    } catch (error) {

        showMessage(
            error.message,
            "error"
        );

    } finally {

        isStatusUpdating = false;

        actionButton.disabled = false;

    }

}


// ======================================
// 24. UPDATE PAGINATION
// ======================================

function updatePagination() {

    const totalPages = Math.max(

        1,

        Math.ceil(totalRecords / PAGE_SIZE)

    );

    pageInfo.textContent =
        `Page ${currentPage} of ${totalPages}`;

    previousButton.disabled =
        isLoadingWarehouses || currentPage <= 1;

    nextButton.disabled =
        isLoadingWarehouses || currentPage >= totalPages;

}


// ======================================
// 25. SEARCH WAREHOUSES
// ======================================

function searchWarehouses() {

    if (isLoadingWarehouses) {

        return;

    }

    currentPage = 1;

    loadWarehouses();

}


// ======================================
// 26. RESET FILTERS
// ======================================

function resetFilters() {

    if (isLoadingWarehouses) {

        return;

    }

    searchInput.value = "";

    statusFilter.value = "";

    currentPage = 1;

    loadWarehouses();

}


// ======================================
// 27. EVENT LISTENERS
// ======================================

warehouseForm.addEventListener(
    "submit",
    handleFormSubmit
);

cancelButton.addEventListener(
    "click",
    resetForm
);

searchButton.addEventListener(
    "click",
    searchWarehouses
);

resetButton.addEventListener(
    "click",
    resetFilters
);

statusFilter.addEventListener(
    "change",
    searchWarehouses
);

warehouseCodeInput.addEventListener(
    "input",
    function () {

        warehouseCodeInput.value =
            warehouseCodeInput.value.toUpperCase();

    }
);

searchInput.addEventListener(
    "keydown",
    function (event) {

        if (event.key === "Enter") {

            event.preventDefault();

            searchWarehouses();

        }

    }
);

previousButton.addEventListener(
    "click",
    function () {

        if (
            currentPage > 1 &&
            !isLoadingWarehouses
        ) {

            currentPage--;

            loadWarehouses();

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
            !isLoadingWarehouses
        ) {

            currentPage++;

            loadWarehouses();

        }

    }
);

closeDialogButton.addEventListener(
    "click",
    function () {

        warehouseDialog.close();

    }
);

logoutButton.addEventListener(
    "click",
    handleLogout
);


// ======================================
// 28. INITIALIZE WAREHOUSE MODULE
// ======================================

async function initializeWarehouses() {

    try {

        // Verify user authentication
        const authorized =
            await verifySession();

        if (!authorized) {

            return;

        }

        // Display warehouse application
        loadingSection.hidden = true;

        appContent.hidden = false;

        // Load warehouse records using GET
        await loadWarehouses();

    } catch (error) {

        loadingSection.textContent =
            `Unable to initialize: ${error.message}`;

    }

}


// ======================================
// 29. REVALIDATE RESTORED BROWSER PAGE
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
// 30. START WAREHOUSE MODULE
// ======================================

initializeWarehouses();