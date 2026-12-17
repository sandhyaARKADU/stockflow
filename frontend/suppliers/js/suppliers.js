// ======================================
// 1. BACKEND API CONFIGURATION
// ======================================

const API_BASE_URL = window.STOCKFLOW_CONFIG.API_BASE_URL;

const SUPPLIER_API = `${API_BASE_URL}/suppliers`;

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

const supplierForm =
    document.getElementById("supplierForm");

const formTitle =
    document.getElementById("formTitle");

const companyNameInput =
    document.getElementById("companyName");

const contactPersonInput =
    document.getElementById("contactPerson");

const emailInput =
    document.getElementById("email");

const phoneInput =
    document.getElementById("phone");

const gstinInput =
    document.getElementById("gstin");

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

const suppliersTableBody =
    document.getElementById("suppliersTableBody");

const searchInput =
    document.getElementById("searchInput");

const statusFilter =
    document.getElementById("statusFilter");

const searchButton =
    document.getElementById("searchButton");

const resetButton =
    document.getElementById("resetButton");

const totalSuppliers =
    document.getElementById("totalSuppliers");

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

const supplierDialog =
    document.getElementById("supplierDialog");

const supplierDetails =
    document.getElementById("supplierDetails");

const closeDialogButton =
    document.getElementById("closeDialogButton");


// ======================================
// 3. MODULE STATE MANAGEMENT
// ======================================

let currentUser = null;

let editingSupplierId = null;

let currentPage = 1;

let totalRecords = 0;

let isSubmitting = false;

let isLoadingSuppliers = false;

let isEditingLoading = false;

let isStatusUpdating = false;

let isViewingSupplier = false;

const PAGE_SIZE = 20;

const ALLOWED_ROLES = [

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

        return "Please enter valid supplier information.";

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

        throw new Error("Authentication required.");

    }

    const headers = {

        ...options.headers,

        "Authorization": `Bearer ${token}`

    };

    // Add content type for JSON requests
    if (options.body) {

        headers["Content-Type"] =
            "application/json";

    }

    // Send authenticated API request
    const response = await fetch(url, {

        ...options,

        headers: headers,

        cache: "no-store",

        signal: options.signal || AbortSignal.timeout(15000)

    });

    // Handle invalid or expired authentication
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
    currentUser = await apiRequest(PROFILE_API);

    // Verify active account
    if (!currentUser.is_active) {

        redirectToLogin();

        return false;

    }

    // Verify supplier access permission
    if (!ALLOWED_ROLES.includes(currentUser.role)) {

        loadingSection.textContent =
            "Access denied. Supplier Management requires ADMIN or MANAGER permission.";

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
// 10. LOAD ALL SUPPLIERS
// ======================================

async function loadSuppliers() {

    if (isLoadingSuppliers) {

        return;

    }

    isLoadingSuppliers = true;

    searchButton.disabled = true;

    resetButton.disabled = true;

    statusFilter.disabled = true;

    updatePagination();

    tableStatus.textContent =
        "Loading suppliers...";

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

            // Add status filter
            if (statusFilter.value !== "") {

                parameters.set(
                    "is_active",
                    statusFilter.value
                );

            }

            // Send GET request
            data = await apiRequest(
                `${SUPPLIER_API}?${parameters.toString()}`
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

        // Render supplier records
        renderSuppliers(data.items);

        totalSuppliers.textContent =
            `Total: ${totalRecords}`;

        tableStatus.textContent =
            data.items.length === 0
                ? "No suppliers found."
                : "";

    } catch (error) {

        suppliersTableBody.replaceChildren();

        totalRecords = 0;

        currentPage = 1;

        totalSuppliers.textContent = "Total: —";

        tableStatus.textContent =
            "Unable to load suppliers.";

        showMessage(
            error.message,
            "error"
        );

    } finally {

        isLoadingSuppliers = false;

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

    cell.textContent = String(value ?? "-");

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
// 13. RENDER SUPPLIER RECORDS
// ======================================

function renderSuppliers(suppliers) {

    suppliersTableBody.replaceChildren();

    suppliers.forEach(function (supplier) {

        const row =
            document.createElement("tr");

        // Display supplier information
        row.appendChild(
            createCell(supplier.id)
        );

        row.appendChild(
            createCell(supplier.company_name)
        );

        row.appendChild(
            createCell(supplier.contact_person)
        );

        row.appendChild(
            createCell(supplier.email)
        );

        row.appendChild(
            createCell(supplier.phone)
        );

        row.appendChild(
            createCell(supplier.gstin)
        );

        row.appendChild(
            createCell(supplier.city)
        );

        // Display supplier status
        const statusCell =
            document.createElement("td");

        const statusLabel =
            document.createElement("span");

        statusLabel.textContent =
            supplier.is_active
                ? "Active"
                : "Inactive";

        statusLabel.className =
            supplier.is_active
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

        // View supplier details button
        const viewButton =
            createActionButton(

                "View",

                "button-secondary",

                function () {

                    viewSupplier(supplier.id);

                }

            );

        // Edit supplier button
        const editButton =
            createActionButton(

                "Edit",

                "button-primary",

                function () {

                    startEditSupplier(supplier.id);

                }

            );

        // Activate or deactivate button
        const statusButton =
            createActionButton(

                supplier.is_active
                    ? "Deactivate"
                    : "Activate",

                supplier.is_active
                    ? "button-danger"
                    : "button-success",

                function () {

                    changeSupplierStatus(
                        supplier,
                        statusButton
                    );

                }

            );

        actionContainer.appendChild(viewButton);

        actionContainer.appendChild(editButton);

        actionContainer.appendChild(statusButton);

        actionCell.appendChild(actionContainer);

        row.appendChild(actionCell);

        suppliersTableBody.appendChild(row);

    });

}


// ======================================
// 14. VALIDATE SUPPLIER FORM
// ======================================

function validateSupplierForm() {

    const companyName =
        companyNameInput.value
            .trim()
            .replace(/\s+/g, " ");

    const contactPerson =
        contactPersonInput.value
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

    // Validate company name
    if (
        companyName.length < 2 ||
        companyName.length > 150
    ) {

        throw new Error(
            "Company name must contain 2 to 150 characters."
        );

    }

    // Validate contact person
    if (
        contactPerson.length < 2 ||
        contactPerson.length > 100
    ) {

        throw new Error(
            "Contact person must contain 2 to 100 characters."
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

    // Validate address length
    if (addressInput.value.trim().length > 500) {

        throw new Error(
            "Address cannot exceed 500 characters."
        );

    }

}


// ======================================
// 15. BUILD SUPPLIER REQUEST DATA
// ======================================

function getSupplierFormData() {

    return {

        company_name:
            companyNameInput.value
                .trim()
                .replace(/\s+/g, " "),

        contact_person:
            contactPersonInput.value
                .trim()
                .replace(/\s+/g, " "),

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

        address:
            addressInput.value.trim() || null,

        city:
            cityInput.value.trim() || null,

        state:
            stateInput.value.trim() || null,

        postal_code:
            postalCodeInput.value.trim() || null

    };

}


// ======================================
// 16. CREATE NEW SUPPLIER
// ======================================

async function createSupplier() {

    const supplierData =
        getSupplierFormData();

    // Send POST request
    return await apiRequest(
        SUPPLIER_API,
        {

            method: "POST",

            body: JSON.stringify(supplierData)

        }
    );

}


// ======================================
// 17. VIEW INDIVIDUAL SUPPLIER
// ======================================

async function viewSupplier(supplierId) {

    if (isViewingSupplier) {

        return;

    }

    isViewingSupplier = true;

    try {

        // Retrieve supplier information
        const supplier = await apiRequest(
            `${SUPPLIER_API}/${supplierId}`
        );

        supplierDetails.replaceChildren();

        // Prepare supplier detail fields
        const fields = [

            ["Supplier ID", supplier.id],

            ["Company Name", supplier.company_name],

            ["Contact Person", supplier.contact_person],

            ["Email", supplier.email],

            ["Phone", supplier.phone],

            ["GSTIN", supplier.gstin],

            ["Address", supplier.address],

            ["City", supplier.city],

            ["State", supplier.state],

            ["Postal Code", supplier.postal_code],

            [
                "Status",
                supplier.is_active
                    ? "Active"
                    : "Inactive"
            ],

            [
                "Created At",
                formatDate(supplier.created_at)
            ],

            [
                "Updated At",
                formatDate(supplier.updated_at)
            ]

        ];

        // Render details safely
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

            supplierDetails.appendChild(row);

        });

        // Display supplier details
        if (!supplierDialog.open) {

            supplierDialog.showModal();

        }

    } catch (error) {

        showMessage(
            error.message,
            "error"
        );

    } finally {

        isViewingSupplier = false;

    }

}


// ======================================
// 18. LOAD SUPPLIER FOR EDITING
// ======================================

async function startEditSupplier(supplierId) {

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

        // Retrieve selected supplier
        const supplier = await apiRequest(
            `${SUPPLIER_API}/${supplierId}`
        );

        // Store editing supplier ID
        editingSupplierId = supplier.id;

        // Populate supplier form
        companyNameInput.value =
            supplier.company_name;

        contactPersonInput.value =
            supplier.contact_person;

        emailInput.value =
            supplier.email || "";

        phoneInput.value =
            supplier.phone;

        gstinInput.value =
            supplier.gstin || "";

        addressInput.value =
            supplier.address || "";

        cityInput.value =
            supplier.city || "";

        stateInput.value =
            supplier.state || "";

        postalCodeInput.value =
            supplier.postal_code || "";

        // Change form title and button
        formTitle.textContent =
            "Update Supplier";

        submitButton.textContent =
            "Update Supplier";

        cancelButton.hidden = false;

        supplierForm.scrollIntoView({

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
// 19. UPDATE EXISTING SUPPLIER
// ======================================

async function updateSupplier() {

    const supplierData =
        getSupplierFormData();

    // Send PUT request
    return await apiRequest(
        `${SUPPLIER_API}/${editingSupplierId}`,
        {

            method: "PUT",

            body: JSON.stringify(supplierData)

        }
    );

}


// ======================================
// 20. RESET SUPPLIER FORM
// ======================================

function resetForm() {

    editingSupplierId = null;

    supplierForm.reset();

    formTitle.textContent =
        "Create New Supplier";

    submitButton.textContent =
        "Create Supplier";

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

        // Validate supplier information
        validateSupplierForm();

        // Determine create or update operation
        if (editingSupplierId !== null) {

            await updateSupplier();

            showMessage(
                "Supplier updated successfully.",
                "success"
            );

        } else {

            await createSupplier();

            currentPage = 1;

            searchInput.value = "";

            statusFilter.value = "";

            showMessage(
                "Supplier created successfully.",
                "success"
            );

        }

        // Reset form after successful operation
        resetForm();

        // Refresh supplier list
        await refreshSuppliers();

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
// 22. REFRESH SUPPLIER LIST
// ======================================

async function refreshSuppliers() {

    // Wait for an existing GET request
    while (isLoadingSuppliers) {

        await new Promise(function (resolve) {

            setTimeout(resolve, 50);

        });

    }

    await loadSuppliers();

}


// ======================================
// 23. ACTIVATE OR DEACTIVATE SUPPLIER
// ======================================

async function changeSupplierStatus(
    supplier,
    actionButton
) {

    if (
        isStatusUpdating ||
        isSubmitting ||
        isEditingLoading
    ) {

        return;

    }

    const action = supplier.is_active
        ? "deactivate"
        : "activate";

    // Confirm status modification
    const confirmed = window.confirm(
        `Are you sure you want to ${action} ${supplier.company_name}?`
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
            `${SUPPLIER_API}/${supplier.id}/${action}`,
            {

                method: "PATCH"

            }
        );

        showMessage(
            `Supplier ${action}d successfully.`,
            "success"
        );

        // Reload supplier records
        await refreshSuppliers();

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
        isLoadingSuppliers || currentPage <= 1;

    nextButton.disabled =
        isLoadingSuppliers || currentPage >= totalPages;

}


// ======================================
// 25. SEARCH SUPPLIERS
// ======================================

function searchSuppliers() {

    if (isLoadingSuppliers) {

        return;

    }

    currentPage = 1;

    loadSuppliers();

}


// ======================================
// 26. RESET SEARCH FILTERS
// ======================================

function resetFilters() {

    if (isLoadingSuppliers) {

        return;

    }

    searchInput.value = "";

    statusFilter.value = "";

    currentPage = 1;

    loadSuppliers();

}


// ======================================
// 27. EVENT LISTENERS
// ======================================

supplierForm.addEventListener(
    "submit",
    handleFormSubmit
);

cancelButton.addEventListener(
    "click",
    resetForm
);

searchButton.addEventListener(
    "click",
    searchSuppliers
);

resetButton.addEventListener(
    "click",
    resetFilters
);

statusFilter.addEventListener(
    "change",
    searchSuppliers
);

searchInput.addEventListener(
    "keydown",
    function (event) {

        if (event.key === "Enter") {

            event.preventDefault();

            searchSuppliers();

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
            !isLoadingSuppliers
        ) {

            currentPage--;

            loadSuppliers();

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
            !isLoadingSuppliers
        ) {

            currentPage++;

            loadSuppliers();

        }

    }
);

closeDialogButton.addEventListener(
    "click",
    function () {

        supplierDialog.close();

    }
);

logoutButton.addEventListener(
    "click",
    handleLogout
);


// ======================================
// 28. INITIALIZE SUPPLIER MODULE
// ======================================

async function initializeSuppliers() {

    try {

        // Verify authenticated user
        const authorized =
            await verifySession();

        if (!authorized) {

            return;

        }

        // Display supplier application
        loadingSection.hidden = true;

        appContent.hidden = false;

        // Load suppliers using GET request
        await loadSuppliers();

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
// 30. START SUPPLIER MODULE
// ======================================

initializeSuppliers();