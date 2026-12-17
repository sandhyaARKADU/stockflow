// ======================================
// 1. BACKEND API CONFIGURATION
// ======================================

const API_BASE_URL = window.STOCKFLOW_CONFIG.API_BASE_URL;

const CUSTOMER_API = `${API_BASE_URL}/customers`;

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

const customerForm =
    document.getElementById("customerForm");

const formTitle =
    document.getElementById("formTitle");

const customerNameInput =
    document.getElementById("customerName");

const customerTypeInput =
    document.getElementById("customerType");

const contactPersonInput =
    document.getElementById("contactPerson");

const emailInput =
    document.getElementById("email");

const phoneInput =
    document.getElementById("phone");

const gstinInput =
    document.getElementById("gstin");

const billingAddressInput =
    document.getElementById("billingAddress");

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

const customersTableBody =
    document.getElementById("customersTableBody");

const searchInput =
    document.getElementById("searchInput");

const typeFilter =
    document.getElementById("typeFilter");

const statusFilter =
    document.getElementById("statusFilter");

const searchButton =
    document.getElementById("searchButton");

const resetButton =
    document.getElementById("resetButton");

const totalCustomers =
    document.getElementById("totalCustomers");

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

const customerDialog =
    document.getElementById("customerDialog");

const customerDetails =
    document.getElementById("customerDetails");

const closeDialogButton =
    document.getElementById("closeDialogButton");


// ======================================
// 3. MODULE STATE MANAGEMENT
// ======================================

let currentUser = null;

let editingCustomerId = null;

let currentPage = 1;

let totalRecords = 0;

let isSubmitting = false;

let isLoadingCustomers = false;

let isEditingLoading = false;

let isStatusUpdating = false;

let isViewingCustomer = false;

const PAGE_SIZE = 20;

const ALLOWED_ROLES = [

    "ADMIN",

    "MANAGER",

    "SALES_STAFF"

];

const STATUS_ALLOWED_ROLES = [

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


// ======================================
// 5. SUCCESS AND ERROR MESSAGES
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

        // Use fallback error message

    }

    if (response.status === 422) {

        return "Please enter valid customer information.";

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

    // Add JSON content type
    if (options.body) {

        headers["Content-Type"] =
            "application/json";

    }

    // Send authenticated request
    const response = await fetch(url, {

        ...options,

        headers: headers,

        cache: "no-store",

        signal: AbortSignal.timeout(15000)

    });

    // Handle expired authentication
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

    // Handle unsuccessful requests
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

    // Retrieve current user profile
    currentUser = await apiRequest(
        PROFILE_API
    );

    if (!currentUser.is_active) {

        redirectToLogin();

        return false;

    }

    // Verify customer module permission
    if (!ALLOWED_ROLES.includes(currentUser.role)) {

        loadingSection.textContent =
            "Access denied. You cannot access Customer Management.";

        return false;

    }

    currentUserName.textContent =
        `${currentUser.name} (${currentUser.role})`;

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
// 10. LOAD ALL CUSTOMERS
// ======================================

async function loadCustomers() {

    if (isLoadingCustomers) {

        return;

    }

    isLoadingCustomers = true;

    searchButton.disabled = true;

    resetButton.disabled = true;

    typeFilter.disabled = true;

    statusFilter.disabled = true;

    updatePagination();

    tableStatus.textContent =
        "Loading customers...";

    try {

        let data;

        // Retrieve requested page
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

            // Add customer type filter
            if (typeFilter.value) {

                parameters.set(
                    "customer_type",
                    typeFilter.value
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
                `${CUSTOMER_API}?${parameters.toString()}`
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

        // Render customer records
        renderCustomers(data.items);

        totalCustomers.textContent =
            `Total: ${totalRecords}`;

        tableStatus.textContent =
            data.items.length === 0
                ? "No customers found."
                : "";

    } catch (error) {

        customersTableBody.replaceChildren();

        totalRecords = 0;

        currentPage = 1;

        totalCustomers.textContent = "Total: —";

        tableStatus.textContent =
            "Unable to load customers.";

        showMessage(
            error.message,
            "error"
        );

    } finally {

        isLoadingCustomers = false;

        searchButton.disabled = false;

        resetButton.disabled = false;

        typeFilter.disabled = false;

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
// 13. RENDER CUSTOMER RECORDS
// ======================================

function renderCustomers(customers) {

    customersTableBody.replaceChildren();

    customers.forEach(function (customer) {

        const row =
            document.createElement("tr");

        // Display customer information
        row.appendChild(
            createCell(customer.id)
        );

        row.appendChild(
            createCell(customer.customer_name)
        );

        row.appendChild(
            createCell(customer.customer_type)
        );

        row.appendChild(
            createCell(customer.email)
        );

        row.appendChild(
            createCell(customer.phone)
        );

        row.appendChild(
            createCell(customer.city)
        );

        // Display customer status
        const statusCell =
            document.createElement("td");

        const statusLabel =
            document.createElement("span");

        statusLabel.textContent =
            customer.is_active
                ? "Active"
                : "Inactive";

        statusLabel.className =
            customer.is_active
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

        // View customer button
        const viewButton =
            createActionButton(

                "View",

                "button-secondary",

                function () {

                    viewCustomer(customer.id);

                }

            );

        // Edit customer button
        const editButton =
            createActionButton(

                "Edit",

                "button-primary",

                function () {

                    startEditCustomer(customer.id);

                }

            );

        actionContainer.appendChild(viewButton);

        actionContainer.appendChild(editButton);

        // Only ADMIN and MANAGER can change status
        if (
            STATUS_ALLOWED_ROLES.includes(
                currentUser.role
            )
        ) {

            const statusButton =
                createActionButton(

                    customer.is_active
                        ? "Deactivate"
                        : "Activate",

                    customer.is_active
                        ? "button-danger"
                        : "button-success",

                    function () {

                        changeCustomerStatus(
                            customer,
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

        customersTableBody.appendChild(row);

    });

}


// ======================================
// 14. VALIDATE CUSTOMER FORM
// ======================================

function validateCustomerForm() {

    const customerName =
        customerNameInput.value
            .trim()
            .replace(/\s+/g, " ");

    const phone =
        phoneInput.value
            .trim()
            .replace(/[\s()-]/g, "");

    const gstin =
        gstinInput.value.trim().toUpperCase();

    const postalCode =
        postalCodeInput.value.trim();

    // Validate customer name
    if (
        customerName.length < 2 ||
        customerName.length > 150
    ) {

        throw new Error(
            "Customer name must contain 2 to 150 characters."
        );

    }

    // Validate customer type
    if (
        !["INDIVIDUAL", "BUSINESS"].includes(
            customerTypeInput.value
        )
    ) {

        throw new Error(
            "Please select a valid customer type."
        );

    }

    // Validate email address
    if (
        emailInput.value.trim() &&
        !emailInput.validity.valid
    ) {

        throw new Error(
            "Please enter a valid email address."
        );

    }

    // Validate phone number
    if (!/^\+?[0-9]{7,15}$/.test(phone)) {

        throw new Error(
            "Please enter a valid phone number."
        );

    }

    // Validate GSTIN format
    const gstinPattern =
        /^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$/;

    if (
        gstin &&
        !gstinPattern.test(gstin)
    ) {

        throw new Error(
            "Please enter a valid GSTIN format."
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

    // Validate billing address
    if (
        billingAddressInput.value.trim().length > 500
    ) {

        throw new Error(
            "Billing address cannot exceed 500 characters."
        );

    }

}


// ======================================
// 15. BUILD CUSTOMER REQUEST DATA
// ======================================

function getCustomerFormData() {

    return {

        customer_name:
            customerNameInput.value
                .trim()
                .replace(/\s+/g, " "),

        customer_type:
            customerTypeInput.value,

        contact_person:
            contactPersonInput.value.trim() || null,

        email:
            emailInput.value
                .trim()
                .toLowerCase() || null,

        phone:
            phoneInput.value
                .trim()
                .replace(/[\s()-]/g, ""),

        gstin:
            gstinInput.value
                .trim()
                .toUpperCase() || null,

        billing_address:
            billingAddressInput.value.trim() || null,

        city:
            cityInput.value.trim() || null,

        state:
            stateInput.value.trim() || null,

        postal_code:
            postalCodeInput.value.trim() || null

    };

}


// ======================================
// 16. CREATE CUSTOMER
// ======================================

async function createCustomer() {

    const customerData =
        getCustomerFormData();

    // Send POST request
    return await apiRequest(
        CUSTOMER_API,
        {

            method: "POST",

            body: JSON.stringify(customerData)

        }
    );

}


// ======================================
// 17. VIEW CUSTOMER DETAILS
// ======================================

async function viewCustomer(customerId) {

    if (isViewingCustomer) {

        return;

    }

    isViewingCustomer = true;

    try {

        // Retrieve customer using GET request
        const customer = await apiRequest(
            `${CUSTOMER_API}/${customerId}`
        );

        customerDetails.replaceChildren();

        // Prepare customer details
        const fields = [

            ["Customer ID", customer.id],

            ["Customer Name", customer.customer_name],

            ["Customer Type", customer.customer_type],

            ["Contact Person", customer.contact_person],

            ["Email", customer.email],

            ["Phone", customer.phone],

            ["GSTIN", customer.gstin],

            ["Billing Address", customer.billing_address],

            ["City", customer.city],

            ["State", customer.state],

            ["Postal Code", customer.postal_code],

            [
                "Status",
                customer.is_active
                    ? "Active"
                    : "Inactive"
            ],

            [
                "Created At",
                formatDate(customer.created_at)
            ],

            [
                "Updated At",
                formatDate(customer.updated_at)
            ]

        ];

        // Render customer details safely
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

            customerDetails.appendChild(row);

        });

        // Display customer dialog
        if (!customerDialog.open) {

            customerDialog.showModal();

        }

    } catch (error) {

        showMessage(
            error.message,
            "error"
        );

    } finally {

        isViewingCustomer = false;

    }

}


// ======================================
// 18. LOAD CUSTOMER FOR EDITING
// ======================================

async function startEditCustomer(customerId) {

    if (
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

        // Retrieve selected customer
        const customer = await apiRequest(
            `${CUSTOMER_API}/${customerId}`
        );

        // Store editing customer ID
        editingCustomerId = customer.id;

        // Populate customer form
        customerNameInput.value =
            customer.customer_name;

        customerTypeInput.value =
            customer.customer_type;

        contactPersonInput.value =
            customer.contact_person || "";

        emailInput.value =
            customer.email || "";

        phoneInput.value =
            customer.phone;

        gstinInput.value =
            customer.gstin || "";

        billingAddressInput.value =
            customer.billing_address || "";

        cityInput.value =
            customer.city || "";

        stateInput.value =
            customer.state || "";

        postalCodeInput.value =
            customer.postal_code || "";

        // Update form title
        formTitle.textContent =
            "Update Customer";

        submitButton.textContent =
            "Update Customer";

        cancelButton.hidden = false;

        customerForm.scrollIntoView({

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
// 19. UPDATE CUSTOMER
// ======================================

async function updateCustomer() {

    const customerData =
        getCustomerFormData();

    // Send PUT request
    return await apiRequest(
        `${CUSTOMER_API}/${editingCustomerId}`,
        {

            method: "PUT",

            body: JSON.stringify(customerData)

        }
    );

}


// ======================================
// 20. RESET CUSTOMER FORM
// ======================================

function resetForm() {

    editingCustomerId = null;

    customerForm.reset();

    formTitle.textContent =
        "Create New Customer";

    submitButton.textContent =
        "Create Customer";

    cancelButton.hidden = true;

}


// ======================================
// 21. HANDLE FORM SUBMISSION
// ======================================

async function handleFormSubmit(event) {

    event.preventDefault();

    if (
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

        // Validate customer form
        validateCustomerForm();

        // Determine create or update operation
        if (editingCustomerId !== null) {

            await updateCustomer();

            showMessage(
                "Customer updated successfully.",
                "success"
            );

        } else {

            await createCustomer();

            currentPage = 1;

            searchInput.value = "";

            typeFilter.value = "";

            statusFilter.value = "";

            showMessage(
                "Customer created successfully.",
                "success"
            );

        }

        // Reset form
        resetForm();

        // Reload customer records
        await refreshCustomers();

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
// 22. REFRESH CUSTOMER LIST
// ======================================

async function refreshCustomers() {

    // Wait for an existing GET request
    while (isLoadingCustomers) {

        await new Promise(function (resolve) {

            setTimeout(resolve, 50);

        });

    }

    await loadCustomers();

}


// ======================================
// 23. CHANGE CUSTOMER STATUS
// ======================================

async function changeCustomerStatus(
    customer,
    actionButton
) {

    if (
        isStatusUpdating ||
        isSubmitting ||
        isEditingLoading
    ) {

        return;

    }

    // Verify frontend role permission
    if (
        !STATUS_ALLOWED_ROLES.includes(
            currentUser.role
        )
    ) {

        showMessage(
            "You do not have permission.",
            "error"
        );

        return;

    }

    const action = customer.is_active
        ? "deactivate"
        : "activate";

    // Confirm status modification
    const confirmed = window.confirm(
        `Are you sure you want to ${action} ${customer.customer_name}?`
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
            `${CUSTOMER_API}/${customer.id}/${action}`,
            {

                method: "PATCH"

            }
        );

        showMessage(
            `Customer ${action}d successfully.`,
            "success"
        );

        // Reload customer records
        await refreshCustomers();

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
        isLoadingCustomers || currentPage <= 1;

    nextButton.disabled =
        isLoadingCustomers || currentPage >= totalPages;

}


// ======================================
// 25. SEARCH CUSTOMERS
// ======================================

function searchCustomers() {

    if (isLoadingCustomers) {

        return;

    }

    currentPage = 1;

    loadCustomers();

}


// ======================================
// 26. RESET SEARCH FILTERS
// ======================================

function resetFilters() {

    if (isLoadingCustomers) {

        return;

    }

    searchInput.value = "";

    typeFilter.value = "";

    statusFilter.value = "";

    currentPage = 1;

    loadCustomers();

}


// ======================================
// 27. EVENT LISTENERS
// ======================================

customerForm.addEventListener(
    "submit",
    handleFormSubmit
);

cancelButton.addEventListener(
    "click",
    resetForm
);

searchButton.addEventListener(
    "click",
    searchCustomers
);

resetButton.addEventListener(
    "click",
    resetFilters
);

typeFilter.addEventListener(
    "change",
    searchCustomers
);

statusFilter.addEventListener(
    "change",
    searchCustomers
);

searchInput.addEventListener(
    "keydown",
    function (event) {

        if (event.key === "Enter") {

            event.preventDefault();

            searchCustomers();

        }

    }
);

gstinInput.addEventListener(
    "input",
    function () {

        gstinInput.value =
            gstinInput.value.toUpperCase();

    }
);

previousButton.addEventListener(
    "click",
    function () {

        if (
            currentPage > 1 &&
            !isLoadingCustomers
        ) {

            currentPage--;

            loadCustomers();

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
            !isLoadingCustomers
        ) {

            currentPage++;

            loadCustomers();

        }

    }
);

closeDialogButton.addEventListener(
    "click",
    function () {

        customerDialog.close();

    }
);

logoutButton.addEventListener(
    "click",
    handleLogout
);


// ======================================
// 28. INITIALIZE CUSTOMER MODULE
// ======================================

async function initializeCustomers() {

    try {

        // Verify authenticated user
        const authorized =
            await verifySession();

        if (!authorized) {

            return;

        }

        // Display customer application
        loadingSection.hidden = true;

        appContent.hidden = false;

        // Load customer records using GET
        await loadCustomers();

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
// 30. START CUSTOMER MODULE
// ======================================

initializeCustomers();