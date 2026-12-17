// ======================================
// 1. BACKEND API CONFIGURATION
// ======================================

const API_BASE_URL = window.STOCKFLOW_CONFIG.API_BASE_URL;

const USERS_API = `${API_BASE_URL}/users`;

const ROLES_API = `${API_BASE_URL}/roles`;

const PROFILE_API = `${API_BASE_URL}/auth/me`;

const LOGIN_PAGE = "../authentication/login.html";

const SESSION_PAGE = "../authentication/session.html";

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

const userForm =
    document.getElementById("userForm");

const formTitle =
    document.getElementById("formTitle");

const nameInput =
    document.getElementById("name");

const emailInput =
    document.getElementById("email");

const passwordInput =
    document.getElementById("password");

const roleInput =
    document.getElementById("role");

const isActiveInput =
    document.getElementById("isActive");

const passwordGroup =
    document.getElementById("passwordGroup");

const roleGroup =
    document.getElementById("roleGroup");

const activeGroup =
    document.getElementById("activeGroup");

const submitButton =
    document.getElementById("submitButton");

const cancelButton =
    document.getElementById("cancelButton");

const message =
    document.getElementById("message");

const usersTableBody =
    document.getElementById("usersTableBody");

const searchInput =
    document.getElementById("searchInput");

const roleFilter =
    document.getElementById("roleFilter");

const statusFilter =
    document.getElementById("statusFilter");

const searchButton =
    document.getElementById("searchButton");

const totalUsers =
    document.getElementById("totalUsers");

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

const roleDialog =
    document.getElementById("roleDialog");

const roleForm =
    document.getElementById("roleForm");

const roleUserName =
    document.getElementById("roleUserName");

const newRoleInput =
    document.getElementById("newRole");

const saveRoleButton =
    document.getElementById("saveRoleButton");

const closeRoleButton =
    document.getElementById("closeRoleButton");


// ======================================
// 3. MODULE STATE MANAGEMENT
// ======================================

let currentUser = null;

let editingUserId = null;

let selectedRoleUserId = null;

let currentPage = 1;

let totalRecords = 0;

let isSubmitting = false;

let isLoadingUsers = false;

let isRoleSubmitting = false;

let isEditingLoading = false;

let isStatusUpdating = false;

let pendingUsersReload = false;

const PAGE_SIZE = 20;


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

        return "Please enter valid information.";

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

    // Add JSON header only for request bodies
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

    // Handle invalid or expired session or inactive profile
    if (
        response.status === 401 ||
        (url === PROFILE_API && response.status === 403)
    ) {

        redirectToLogin();

        throw new Error("Session expired.");

    }

    // Handle failed API request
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
// 8. VERIFY ADMINISTRATOR SESSION
// ======================================

async function verifySession() {

    const token = getAccessToken();

    if (!token) {

        redirectToLogin();

        return false;

    }

    currentUser = await apiRequest(PROFILE_API);

    // Reject inactive accounts
    if (!currentUser.is_active) {

        redirectToLogin();

        return false;

    }

    // Restrict page to administrators
    if (currentUser.role !== "ADMIN") {

        window.location.replace(SESSION_PAGE);

        return false;

    }

    currentUserName.textContent =
        currentUser.name;

    return true;

}


// ======================================
// 9. CREATE DROPDOWN OPTIONS
// ======================================

function createOption(value, label) {

    const option =
        document.createElement("option");

    option.value = value;

    option.textContent = label;

    return option;

}


// ======================================
// 10. LOAD AVAILABLE ROLES
// ======================================

async function loadRoles() {

    const roles = await apiRequest(ROLES_API);

    roleInput.replaceChildren();

    roleFilter.replaceChildren();

    newRoleInput.replaceChildren();

    roleInput.appendChild(
        createOption("", "Select Role")
    );

    roleFilter.appendChild(
        createOption("", "All Roles")
    );

    // Populate role dropdowns from database
    roles.forEach(function (role) {

        roleInput.appendChild(
            createOption(role.name, role.name)
        );

        roleFilter.appendChild(
            createOption(role.name, role.name)
        );

        newRoleInput.appendChild(
            createOption(role.name, role.name)
        );

    });

}


// ======================================
// 11. LOAD USERS FROM BACKEND
// ======================================

async function loadUsers() {

    if (isLoadingUsers) {

        pendingUsersReload = true;

        return;

    }

    isLoadingUsers = true;

    searchButton.disabled = true;

    previousButton.disabled = true;

    nextButton.disabled = true;

    tableStatus.textContent =
        "Loading users...";

    try {

        const parameters = new URLSearchParams();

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

        // Add role filter
        if (roleFilter.value) {

            parameters.set(
                "role",
                roleFilter.value
            );

        }

        // Add account status filter
        if (statusFilter.value !== "") {

            parameters.set(
                "is_active",
                statusFilter.value
            );

        }

        // Retrieve user records
        const data = await apiRequest(
            `${USERS_API}?${parameters.toString()}`
        );

        totalRecords = data.total;

        const totalPages = Math.max(
            1,
            Math.ceil(totalRecords / PAGE_SIZE)
        );

        // Handle an empty last page after filtering
        if (currentPage > totalPages) {

            currentPage = totalPages;

            isLoadingUsers = false;

            return await loadUsers();

        }

        renderUsers(data.items);

        updatePagination();

        totalUsers.textContent =
            `Total: ${totalRecords}`;

        tableStatus.textContent =
            data.items.length === 0
                ? "No users found."
                : "";

    } catch (error) {

        usersTableBody.replaceChildren();

        tableStatus.textContent =
            "Unable to load users.";

        showMessage(
            error.message,
            "error"
        );

    } finally {

        isLoadingUsers = false;

        searchButton.disabled = false;

        updatePagination();

        if (pendingUsersReload) {
            pendingUsersReload = false;
            loadUsers();
        }

    }

}


// ======================================
// 12. CREATE TABLE CELL
// ======================================

function createCell(value) {

    const cell =
        document.createElement("td");

    cell.textContent = String(value);

    return cell;

}


// ======================================
// 13. CREATE ACTION BUTTON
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
// 14. RENDER USER RECORDS
// ======================================

function renderUsers(users) {

    usersTableBody.replaceChildren();

    users.forEach(function (user) {

        const row =
            document.createElement("tr");

        row.appendChild(
            createCell(user.id)
        );

        row.appendChild(
            createCell(user.name)
        );

        row.appendChild(
            createCell(user.email)
        );

        row.appendChild(
            createCell(user.role)
        );

        // Create account status
        const statusCell =
            document.createElement("td");

        const statusLabel =
            document.createElement("span");

        statusLabel.textContent =
            user.is_active
                ? "Active"
                : "Inactive";

        statusLabel.className =
            user.is_active
                ? "status active"
                : "status inactive";

        statusCell.appendChild(statusLabel);

        row.appendChild(statusCell);


        // Create action buttons
        const actionCell =
            document.createElement("td");

        const actionContainer =
            document.createElement("div");

        actionContainer.className =
            "table-actions";

        const editButton =
            createActionButton(
                "Edit",
                "button-primary",
                function () {

                    startEditUser(user.id);

                }
            );

        const roleButton =
            createActionButton(
                "Change Role",
                "button-secondary",
                function () {

                    openRoleDialog(user);

                }
            );

        const statusButton =
            createActionButton(
                user.is_active
                    ? "Deactivate"
                    : "Activate",

                user.is_active
                    ? "button-danger"
                    : "button-success",

                function () {

                    changeUserStatus(
                        user,
                        statusButton
                    );

                }
            );

        // Prevent administrator self-deactivation
        if (user.id === currentUser.id) {

            roleButton.disabled = true;

            statusButton.disabled = true;

        }

        actionContainer.appendChild(editButton);

        actionContainer.appendChild(roleButton);

        actionContainer.appendChild(statusButton);

        actionCell.appendChild(actionContainer);

        row.appendChild(actionCell);

        usersTableBody.appendChild(row);

    });

}


// ======================================
// 15. VALIDATE USER FORM
// ======================================

function validateUserForm() {

    const name = nameInput.value.trim();

    const email =
        emailInput.value.trim().toLowerCase();

    if (name.length < 2 || name.length > 100) {

        throw new Error(
            "Name must contain 2 to 100 characters."
        );

    }

    if (
        !email ||
        email.length > 255 ||
        !emailInput.validity.valid
    ) {

        throw new Error(
            "Enter a valid email address."
        );

    }

    // Validate password and role for creation
    if (editingUserId === null) {

        const password = passwordInput.value;

        if (
            password.length < 8 ||
            password.length > 128 ||
            !password.trim()
        ) {

            throw new Error(
                "Password must contain 8 to 128 characters."
            );

        }

        if (!roleInput.value) {

            throw new Error(
                "Please select a role."
            );

        }

    }

}


// ======================================
// 16. CREATE NEW USER
// ======================================

async function createUser() {

    const userData = {

        name: nameInput.value.trim(),

        email:
            emailInput.value.trim().toLowerCase(),

        password: passwordInput.value,

        role: roleInput.value,

        is_active:
            isActiveInput.value === "true"

    };

    return await apiRequest(USERS_API, {

        method: "POST",

        body: JSON.stringify(userData)

    });

}


// ======================================
// 17. LOAD USER FOR EDITING
// ======================================

async function startEditUser(userId) {

    if (isEditingLoading || isSubmitting || isStatusUpdating) {

        return;

    }

    isEditingLoading = true;

    submitButton.disabled = true;

    cancelButton.disabled = true;

    clearMessage();

    try {

        // Retrieve latest user details
        const user = await apiRequest(
            `${USERS_API}/${userId}`
        );

        editingUserId = user.id;

        nameInput.value = user.name;

        emailInput.value = user.email;

        passwordInput.value = "";

        // Password and role use separate operations
        passwordGroup.hidden = true;

        roleGroup.hidden = true;

        activeGroup.hidden = true;

        passwordInput.required = false;

        roleInput.required = false;

        formTitle.textContent =
            "Update User";

        submitButton.textContent =
            "Update User";

        cancelButton.hidden = false;

        userForm.scrollIntoView({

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
// 18. UPDATE EXISTING USER
// ======================================

async function updateUser() {

    const userData = {

        name: nameInput.value.trim(),

        email:
            emailInput.value.trim().toLowerCase()

    };

    return await apiRequest(
        `${USERS_API}/${editingUserId}`,
        {

            method: "PUT",

            body: JSON.stringify(userData)

        }
    );

}


// ======================================
// 19. RESET USER FORM
// ======================================

function resetForm() {

    editingUserId = null;

    userForm.reset();

    passwordGroup.hidden = false;

    roleGroup.hidden = false;

    activeGroup.hidden = false;

    passwordInput.required = true;

    roleInput.required = true;

    formTitle.textContent =
        "Create New User";

    submitButton.textContent =
        "Create User";

    cancelButton.hidden = true;

}


// ======================================
// 20. HANDLE FORM SUBMISSION
// ======================================

async function handleFormSubmit(event) {

    event.preventDefault();

    if (isSubmitting) {

        return;

    }

    clearMessage();

    isSubmitting = true;

    submitButton.disabled = true;

    cancelButton.disabled = true;

    try {

        validateUserForm();

        const isEditing =
            editingUserId !== null;

        if (isEditing) {

            const updatedUser =
                await updateUser();

            // Update displayed administrator name
            if (updatedUser.id === currentUser.id) {

                currentUser = {

                    ...currentUser,

                    ...updatedUser

                };

                currentUserName.textContent =
                    currentUser.name;

            }

            showMessage(
                "User updated successfully.",
                "success"
            );

        } else {

            await createUser();

            currentPage = 1;

            showMessage(
                "User created successfully.",
                "success"
            );

        }

        resetForm();

        await loadUsers();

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
// 21. ACTIVATE OR DEACTIVATE USER
// ======================================

async function changeUserStatus(
    user,
    actionButton
) {

    if (isStatusUpdating || isSubmitting || isEditingLoading) {

        return;

    }

    const action = user.is_active
        ? "deactivate"
        : "activate";

    const confirmed = window.confirm(
        `Are you sure you want to ${action} ${user.name}?`
    );

    if (!confirmed) {

        return;

    }

    isStatusUpdating = true;

    actionButton.disabled = true;

    clearMessage();

    try {

        await apiRequest(
            `${USERS_API}/${user.id}/${action}`,
            {

                method: "PATCH"

            }
        );

        showMessage(
            `User ${action}d successfully.`,
            "success"
        );

        await loadUsers();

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
// 22. OPEN CHANGE ROLE DIALOG
// ======================================

function openRoleDialog(user) {

    selectedRoleUserId = user.id;

    roleUserName.textContent =
        `Change role for ${user.name}`;

    newRoleInput.value = user.role;

    roleDialog.showModal();

}


// ======================================
// 23. UPDATE USER ROLE
// ======================================

async function handleRoleSubmit(event) {

    event.preventDefault();

    if (
        isRoleSubmitting ||
        selectedRoleUserId === null
    ) {

        return;

    }

    isRoleSubmitting = true;

    saveRoleButton.disabled = true;

    closeRoleButton.disabled = true;

    clearMessage();

    try {

        await apiRequest(
            `${USERS_API}/${selectedRoleUserId}/role`,
            {

                method: "PATCH",

                body: JSON.stringify({

                    role: newRoleInput.value

                })

            }
        );

        roleDialog.close();

        selectedRoleUserId = null;

        showMessage(
            "User role updated successfully.",
            "success"
        );

        await loadUsers();

    } catch (error) {

        roleDialog.close();

        selectedRoleUserId = null;

        showMessage(
            error.message,
            "error"
        );

    } finally {

        isRoleSubmitting = false;

        saveRoleButton.disabled = false;

        closeRoleButton.disabled = false;

    }

}


// ======================================
// 24. UPDATE PAGINATION
// ======================================

function updatePagination() {

    const totalPages = Math.max(

        1,

        Math.ceil(
            totalRecords / PAGE_SIZE
        )

    );

    pageInfo.textContent =
        `Page ${currentPage} of ${totalPages}`;

    previousButton.disabled =
        isLoadingUsers || currentPage <= 1;

    nextButton.disabled =
        isLoadingUsers || currentPage >= totalPages;

}


// ======================================
// 25. SEARCH AND FILTER USERS
// ======================================

function searchUsers() {

    if (isLoadingUsers) {

        return;

    }

    currentPage = 1;

    loadUsers();

}


// ======================================
// 26. EVENT LISTENERS
// ======================================

userForm.addEventListener(
    "submit",
    handleFormSubmit
);

cancelButton.addEventListener(
    "click",
    resetForm
);

searchButton.addEventListener(
    "click",
    searchUsers
);

roleFilter.addEventListener(
    "change",
    searchUsers
);

statusFilter.addEventListener(
    "change",
    searchUsers
);

searchInput.addEventListener(
    "keydown",
    function (event) {

        if (event.key === "Enter") {

            event.preventDefault();

            searchUsers();

        }

    }
);

previousButton.addEventListener(
    "click",
    function () {

        if (
            currentPage > 1 &&
            !isLoadingUsers
        ) {

            currentPage--;

            loadUsers();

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
            !isLoadingUsers
        ) {

            currentPage++;

            loadUsers();

        }

    }
);

roleForm.addEventListener(
    "submit",
    handleRoleSubmit
);

closeRoleButton.addEventListener(
    "click",
    function () {

        roleDialog.close();

        selectedRoleUserId = null;

    }
);

roleDialog.addEventListener(
    "cancel",
    function (event) {

        if (isRoleSubmitting) {

            event.preventDefault();

        } else {

            selectedRoleUserId = null;

        }

    }
);

logoutButton.addEventListener(
    "click",
    handleLogout
);


// ======================================
// 27. INITIALIZE USER MANAGEMENT
// ======================================

async function initializeUsers() {

    try {

        // Verify authenticated administrator
        const authorized = await verifySession();

        if (!authorized) {

            return;

        }

        // Retrieve roles from database
        await loadRoles();

        // Display application
        loadingSection.hidden = true;

        appContent.hidden = false;

        // Retrieve existing users
        await loadUsers();

    } catch (error) {

        loadingSection.replaceChildren();
        const errSpan = document.createElement("span");
        errSpan.textContent = `Unable to initialize: ${error.message} `;
        const loginLink = document.createElement("a");
        loginLink.href = "../authentication/login.html";
        loginLink.textContent = "Back to Login";
        loadingSection.append(errSpan, loginLink);

    }

}


// Revalidate when restored from browser cache
window.addEventListener(
    "pageshow",
    function (event) {

        if (event.persisted) {

            window.location.reload();

        }

    }
);


// Start module
initializeUsers();