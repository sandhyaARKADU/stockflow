// ======================================
// 1. BACKEND API CONFIGURATION
// ======================================

const API_BASE_URL = window.STOCKFLOW_CONFIG.API_BASE_URL;

const CATEGORY_API = `${API_BASE_URL}/categories`;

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

const categoryForm =
    document.getElementById("categoryForm");

const formTitle =
    document.getElementById("formTitle");

const nameInput =
    document.getElementById("name");

const descriptionInput =
    document.getElementById("description");

const submitButton =
    document.getElementById("submitButton");

const cancelButton =
    document.getElementById("cancelButton");

const message =
    document.getElementById("message");

const categoriesTableBody =
    document.getElementById("categoriesTableBody");

const searchInput =
    document.getElementById("searchInput");

const statusFilter =
    document.getElementById("statusFilter");

const statusFilterGroup =
    document.getElementById("statusFilterGroup");

const searchButton =
    document.getElementById("searchButton");

const resetButton =
    document.getElementById("resetButton");

const totalCategories =
    document.getElementById("totalCategories");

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

const actionsHeading =
    document.getElementById("actionsHeading");


// ======================================
// 3. MODULE STATE MANAGEMENT
// ======================================

let currentUser = null;

let editingCategoryId = null;

let currentPage = 1;

let totalRecords = 0;

let canManageCategories = false;

let isSubmitting = false;

let isLoadingCategories = false;

let isEditingLoading = false;

let isStatusUpdating = false;

const PAGE_SIZE = 20;

const ALLOWED_ROLES = [
    "ADMIN",
    "MANAGER",
    "SALES_STAFF",
    "WAREHOUSE_STAFF"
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

        return "Please enter valid category information.";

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

    // Add JSON content type for request bodies
    if (options.body) {

        headers["Content-Type"] =
            "application/json";

    }

    const response = await fetch(url, {

        ...options,

        headers: headers,

        cache: "no-store",

        signal: options.signal || AbortSignal.timeout(15000)

    });

    // Handle expired or invalid session
    if (
        response.status === 401 ||
        (
            url === PROFILE_API &&
            response.status === 403
        )
    ) {

        redirectToLogin();

        throw new Error("Session expired or unavailable.");

    }

    // Handle failed request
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

    const token = getAccessToken();

    if (!token) {

        redirectToLogin();

        return false;

    }

    // Retrieve authenticated user
    currentUser = await apiRequest(PROFILE_API);

    // Validate account status and role
    if (
        !currentUser.is_active ||
        !ALLOWED_ROLES.includes(currentUser.role)
    ) {

        redirectToLogin();

        return false;

    }

    // Determine write permission
    canManageCategories = [

        "ADMIN",

        "MANAGER"

    ].includes(currentUser.role);

    currentUserName.textContent =
        `${currentUser.name} (${currentUser.role})`;

    // Hide management controls for read-only users
    formSection.hidden = !canManageCategories;

    actionsHeading.hidden = !canManageCategories;

    statusFilterGroup.hidden = !canManageCategories;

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
// 10. LOAD ALL CATEGORIES
// ======================================

async function loadCategories() {

    if (isLoadingCategories) {

        return;

    }

    isLoadingCategories = true;

    searchButton.disabled = true;

    resetButton.disabled = true;

    updatePagination();

    tableStatus.textContent =
        "Loading categories...";

    try {

        let data;

        // Retrieve the requested page
        // Adjust page if the result count has changed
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

            // Add search filter
            if (searchInput.value.trim()) {

                parameters.set(
                    "search",
                    searchInput.value.trim()
                );

            }

            // Add status filter
            if (!canManageCategories) {

                parameters.set(
                    "is_active",
                    "true"
                );

            } else if (statusFilter.value !== "") {

                parameters.set(
                    "is_active",
                    statusFilter.value
                );

            }

            // Send GET request
            data = await apiRequest(
                `${CATEGORY_API}?${parameters.toString()}`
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

        // Display category records
        renderCategories(data.items);

        totalCategories.textContent =
            `Total: ${totalRecords}`;

        tableStatus.textContent =
            data.items.length === 0
                ? "No categories found."
                : "";

    } catch (error) {

        categoriesTableBody.replaceChildren();

        totalRecords = 0;

        currentPage = 1;

        totalCategories.textContent = "Total: —";

        tableStatus.textContent =
            "Unable to load categories.";

        showMessage(
            error.message,
            "error"
        );

    } finally {

        isLoadingCategories = false;

        searchButton.disabled = false;

        resetButton.disabled = false;

        updatePagination();

    }

}


// ======================================
// 11. CREATE TABLE CELL
// ======================================

function createCell(value) {

    const cell =
        document.createElement("td");

    cell.textContent = String(value);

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
// 13. RENDER CATEGORY RECORDS
// ======================================

function renderCategories(categories) {

    categoriesTableBody.replaceChildren();

    categories.forEach(function (category) {

        const row =
            document.createElement("tr");

        // Category ID
        row.appendChild(
            createCell(category.id)
        );

        // Category name
        row.appendChild(
            createCell(category.name)
        );

        // Category description
        row.appendChild(
            createCell(
                category.description || "No description"
            )
        );

        // Category status
        const statusCell =
            document.createElement("td");

        const statusLabel =
            document.createElement("span");

        statusLabel.textContent =
            category.is_active
                ? "Active"
                : "Inactive";

        statusLabel.className =
            category.is_active
                ? "status active"
                : "status inactive";

        statusCell.appendChild(statusLabel);

        row.appendChild(statusCell);

        // Creation timestamp
        row.appendChild(
            createCell(
                formatDate(category.created_at)
            )
        );

        // Add management buttons
        if (canManageCategories) {

            const actionCell =
                document.createElement("td");

            const actionContainer =
                document.createElement("div");

            actionContainer.className =
                "table-actions";

            // Edit category button
            const editButton =
                createActionButton(

                    "Edit",

                    "button-primary",

                    function () {

                        startEditCategory(category.id);

                    }

                );

            // Activate or deactivate button
            const statusButton =
                createActionButton(

                    category.is_active
                        ? "Deactivate"
                        : "Activate",

                    category.is_active
                        ? "button-danger"
                        : "button-success",

                    function () {

                        changeCategoryStatus(
                            category,
                            statusButton
                        );

                    }

                );

            actionContainer.appendChild(editButton);

            actionContainer.appendChild(statusButton);

            actionCell.appendChild(actionContainer);

            row.appendChild(actionCell);

        }

        categoriesTableBody.appendChild(row);

    });

}


// ======================================
// 14. VALIDATE CATEGORY FORM
// ======================================

function validateCategoryForm() {

    const name = nameInput.value
        .trim()
        .replace(/\s+/g, " ");

    const description =
        descriptionInput.value.trim();

    if (name.length < 2 || name.length > 100) {

        throw new Error(
            "Category name must contain 2 to 100 characters."
        );

    }

    if (description.length > 255) {

        throw new Error(
            "Description cannot exceed 255 characters."
        );

    }

}


// ======================================
// 15. BUILD CATEGORY REQUEST DATA
// ======================================

function getCategoryFormData() {

    return {

        name: nameInput.value
            .trim()
            .replace(/\s+/g, " "),

        description:
            descriptionInput.value.trim() || null

    };

}


// ======================================
// 16. CREATE NEW CATEGORY
// ======================================

async function createCategory() {

    const categoryData =
        getCategoryFormData();

    // Send POST request
    return await apiRequest(
        CATEGORY_API,
        {

            method: "POST",

            body: JSON.stringify(categoryData)

        }
    );

}


// ======================================
// 17. LOAD CATEGORY FOR EDITING
// ======================================

async function startEditCategory(categoryId) {

    if (
        !canManageCategories ||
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

        // Retrieve selected category
        const category = await apiRequest(
            `${CATEGORY_API}/${categoryId}`
        );

        // Store category ID
        editingCategoryId = category.id;

        // Populate form
        nameInput.value = category.name;

        descriptionInput.value =
            category.description || "";

        formTitle.textContent =
            "Update Category";

        submitButton.textContent =
            "Update Category";

        cancelButton.hidden = false;

        categoryForm.scrollIntoView({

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
// 18. UPDATE EXISTING CATEGORY
// ======================================

async function updateCategory() {

    const categoryData =
        getCategoryFormData();

    // Send PUT request
    return await apiRequest(
        `${CATEGORY_API}/${editingCategoryId}`,
        {

            method: "PUT",

            body: JSON.stringify(categoryData)

        }
    );

}


// ======================================
// 19. RESET CATEGORY FORM
// ======================================

function resetForm() {

    editingCategoryId = null;

    categoryForm.reset();

    formTitle.textContent =
        "Create New Category";

    submitButton.textContent =
        "Create Category";

    cancelButton.hidden = true;

}


// ======================================
// 20. HANDLE FORM SUBMISSION
// ======================================

async function handleFormSubmit(event) {

    event.preventDefault();

    if (
        !canManageCategories ||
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

        // Validate form
        validateCategoryForm();

        // Check create or update operation
        if (editingCategoryId !== null) {

            await updateCategory();

            showMessage(
                "Category updated successfully.",
                "success"
            );

        } else {

            await createCategory();

            currentPage = 1;

            // Clear filters to display new category
            searchInput.value = "";

            statusFilter.value = "";

            showMessage(
                "Category created successfully.",
                "success"
            );

        }

        // Reset form
        resetForm();

        // Refresh categories after pending reads finish
        await refreshCategories();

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
// 21. REFRESH CATEGORY LIST
// ======================================

async function refreshCategories() {

    // Wait for an existing list request
    while (isLoadingCategories) {

        await new Promise(function (resolve) {

            setTimeout(resolve, 50);

        });

    }

    await loadCategories();

}


// ======================================
// 22. ACTIVATE OR DEACTIVATE CATEGORY
// ======================================

async function changeCategoryStatus(
    category,
    actionButton
) {

    if (
        !canManageCategories ||
        isStatusUpdating ||
        isSubmitting ||
        isEditingLoading
    ) {

        return;

    }

    const action = category.is_active
        ? "deactivate"
        : "activate";

    const confirmed = window.confirm(
        `Are you sure you want to ${action} ${category.name}?`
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
            `${CATEGORY_API}/${category.id}/${action}`,
            {

                method: "PATCH"

            }
        );

        showMessage(
            `Category ${action}d successfully.`,
            "success"
        );

        // Refresh category list
        await refreshCategories();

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
// 23. UPDATE PAGINATION
// ======================================

function updatePagination() {

    const totalPages = Math.max(

        1,

        Math.ceil(totalRecords / PAGE_SIZE)

    );

    pageInfo.textContent =
        `Page ${currentPage} of ${totalPages}`;

    previousButton.disabled =
        isLoadingCategories || currentPage <= 1;

    nextButton.disabled =
        isLoadingCategories || currentPage >= totalPages;

}


// ======================================
// 24. SEARCH CATEGORIES
// ======================================

function searchCategories() {

    if (isLoadingCategories) {

        return;

    }

    currentPage = 1;

    loadCategories();

}


// ======================================
// 25. RESET SEARCH FILTERS
// ======================================

function resetFilters() {

    if (isLoadingCategories) {

        return;

    }

    searchInput.value = "";

    statusFilter.value = "";

    currentPage = 1;

    loadCategories();

}


// ======================================
// 26. EVENT LISTENERS
// ======================================

categoryForm.addEventListener(
    "submit",
    handleFormSubmit
);

cancelButton.addEventListener(
    "click",
    resetForm
);

searchButton.addEventListener(
    "click",
    searchCategories
);

resetButton.addEventListener(
    "click",
    resetFilters
);

statusFilter.addEventListener(
    "change",
    searchCategories
);

searchInput.addEventListener(
    "keydown",
    function (event) {

        if (event.key === "Enter") {

            event.preventDefault();

            searchCategories();

        }

    }
);

previousButton.addEventListener(
    "click",
    function () {

        if (
            currentPage > 1 &&
            !isLoadingCategories
        ) {

            currentPage--;

            loadCategories();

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
            !isLoadingCategories
        ) {

            currentPage++;

            loadCategories();

        }

    }
);

logoutButton.addEventListener(
    "click",
    handleLogout
);


// ======================================
// 27. INITIALIZE CATEGORY MODULE
// ======================================

async function initializeCategories() {

    try {

        // Verify authenticated user
        const authorized = await verifySession();

        if (!authorized) {

            return;

        }

        // Display application
        loadingSection.hidden = true;

        appContent.hidden = false;

        // Load categories using GET request
        await loadCategories();

    } catch (error) {

        loadingSection.textContent =
            `Unable to initialize: ${error.message}`;

    }

}


// Revalidate restored browser pages
window.addEventListener(
    "pageshow",
    function (event) {

        if (event.persisted) {

            window.location.reload();

        }

    }
);


// Start category module
initializeCategories();