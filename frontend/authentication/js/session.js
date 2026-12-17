// ==========================================
// 1. BACKEND API CONFIGURATION
// ==========================================

const API_BASE_URL = window.STOCKFLOW_CONFIG.API_BASE_URL;

const PROFILE_API = `${API_BASE_URL}/auth/me`;

const TOKEN_KEY = "access_token";

const LOGIN_PAGE = "login.html";


// ==========================================
// 2. GET HTML SECTION ELEMENTS
// ==========================================

const loadingSection =
    document.getElementById("loadingSection");

const errorSection =
    document.getElementById("errorSection");

const errorMessage =
    document.getElementById("errorMessage");

const sessionContent =
    document.getElementById("sessionContent");


// ==========================================
// 3. GET USER PROFILE ELEMENTS
// ==========================================

const welcomeName =
    document.getElementById("welcomeName");

const headerRole =
    document.getElementById("headerRole");

const userId =
    document.getElementById("userId");

const userName =
    document.getElementById("userName");

const userEmail =
    document.getElementById("userEmail");

const userRole =
    document.getElementById("userRole");

const accountStatus =
    document.getElementById("accountStatus");

const createdAt =
    document.getElementById("createdAt");


// ==========================================
// 4. GET WORKSPACE ELEMENTS
// ==========================================

const workspaceTitle =
    document.getElementById("workspaceTitle");

const workspaceDescription =
    document.getElementById("workspaceDescription");

const workspaceModules =
    document.getElementById("workspaceModules");

const logoutButton =
    document.getElementById("logoutButton");


// ==========================================
// 5. ROLE-BASED WORKSPACE CONFIGURATION
// ==========================================

const MODULE_CONFIG = {

    "Dashboard": {
        href: "../dashboard/dashboard.html",
        linkText: "Open Dashboard",
        description: "View operational KPIs, stock alerts, and trends."
    },

    "User Management": {
        href: "../users/users.html",
        linkText: "Open User Management",
        description: "Manage accounts, role assignments, and activation."
    },

    "Category Management": {
        href: "../categories/categories.html",
        linkText: "Open Category Management",
        description: "Browse and organize product categories."
    },

    "Supplier Management": {
        href: "../suppliers/suppliers.html",
        linkText: "Open Supplier Management",
        description: "Manage supplier profiles and contact records."
    },

    "Customer Management": {
        href: "../customers/customers.html",
        linkText: "Open Customer Management",
        description: "Manage customer accounts and billing details."
    },

    "Warehouse Management": {
        href: "../warehouses/warehouses.html",
        linkText: "Open Warehouse Management",
        description: "View and manage warehouse locations."
    },

    "Product Management": {
        href: "../products/products.html",
        linkText: "Open Product Management",
        description: "View and manage product catalog and pricing."
    },

    "Inventory Management": {
        href: "../inventory/inventory.html",
        linkText: "Open Inventory Management",
        description: "Monitor physical, reserved, and available stock."
    },

    "Purchase Orders": {
        href: "../purchase_orders/purchase_orders.html",
        linkText: "Open Purchase Orders",
        description: "Create, approve, and track purchase orders."
    },

    "Stock In": {
        href: "../stock_in/stock_in.html",
        linkText: "Open Stock In",
        description: "Receive approved purchase order deliveries."
    },

    "Sales Orders": {
        href: "../sales_orders/sales_orders.html",
        linkText: "Open Sales Orders",
        description: "Create, confirm, and track customer sales orders."
    },

    "Stock Out": {
        href: "../stock_out/stock_out.html",
        linkText: "Open Stock Out",
        description: "Dispatch confirmed sales order items."
    },

    "Billing & Payments": {
        href: "../billing/billing.html",
        linkText: "Open Billing & Payments",
        description: "Manage invoices, balances, and customer payments."
    },

    "Reports": {
        href: "../reports/reports.html",
        linkText: "Open Reports",
        description: "Generate operational reports and CSV exports."
    }

};

const ROLE_WORKSPACES = {

    ADMIN: {

        title: "Administrator Workspace",

        description:
            "Manage users, inventory, orders, billing, and reports.",

        modules: [

            "Dashboard",
            "User Management",
            "Category Management",
            "Supplier Management",
            "Customer Management",
            "Warehouse Management",
            "Product Management",
            "Inventory Management",
            "Purchase Orders",
            "Stock In",
            "Sales Orders",
            "Stock Out",
            "Billing & Payments",
            "Reports"

        ]

    },

    MANAGER: {

        title: "Manager Workspace",

        description:
            "Manage inventory, procurement, sales, billing, and reports.",

        modules: [

            "Dashboard",
            "Category Management",
            "Supplier Management",
            "Customer Management",
            "Warehouse Management",
            "Product Management",
            "Inventory Management",
            "Purchase Orders",
            "Stock In",
            "Sales Orders",
            "Stock Out",
            "Billing & Payments",
            "Reports"

        ]

    },

    SALES_STAFF: {

        title: "Sales Workspace",

        description:
            "Manage customers, sales orders, billing views, and sales reports.",

        modules: [

            "Dashboard",
            "Category Management",
            "Customer Management",
            "Warehouse Management",
            "Product Management",
            "Inventory Management",
            "Sales Orders",
            "Billing & Payments",
            "Reports"

        ]

    },

    WAREHOUSE_STAFF: {

        title: "Warehouse Workspace",

        description:
            "Manage warehouse stock receipts, dispatches, and inventory views.",

        modules: [

            "Dashboard",
            "Category Management",
            "Warehouse Management",
            "Product Management",
            "Inventory Management",
            "Purchase Orders",
            "Stock In",
            "Stock Out",
            "Reports"

        ]

    }

};


// ==========================================
// 6. RETRIEVE ACCESS TOKEN
// ==========================================

function getAccessToken() {

    return sessionStorage.getItem(TOKEN_KEY);

}


// ==========================================
// 7. CLEAR AUTHENTICATION SESSION
// ==========================================

function clearSession() {

    sessionStorage.removeItem(TOKEN_KEY);

}


// ==========================================
// 8. REDIRECT TO LOGIN PAGE
// ==========================================

function redirectToLogin() {

    window.location.replace(LOGIN_PAGE);

}


// ==========================================
// 9. DISPLAY LOADING SECTION
// ==========================================

function showLoading() {

    loadingSection.hidden = false;

    errorSection.hidden = true;

    sessionContent.hidden = true;

}


// ==========================================
// 10. DISPLAY ERROR SECTION
// ==========================================

function showError(message) {

    loadingSection.hidden = true;

    sessionContent.hidden = true;

    errorMessage.textContent = message;

    errorSection.hidden = false;

}


// ==========================================
// 11. DISPLAY AUTHENTICATED CONTENT
// ==========================================

function showSessionContent() {

    loadingSection.hidden = true;

    errorSection.hidden = true;

    sessionContent.hidden = false;

}


// ==========================================
// 12. RETRIEVE AUTHENTICATED USER PROFILE
// ==========================================

async function getCurrentUser(accessToken) {

    const response = await fetch(PROFILE_API, {

        method: "GET",

        headers: {

            "Authorization": `Bearer ${accessToken}`,

            "Accept": "application/json"

        },

        cache: "no-store",

        signal: AbortSignal.timeout(15000)

    });


    // Invalid token or unauthorized account
    if (

        response.status === 401 ||

        response.status === 403

    ) {

        clearSession();

        redirectToLogin();

        return null;

    }


    // Read backend response
    const data = await response.json().catch(() => null);


    // Handle unsuccessful response
    if (!response.ok) {

        throw new Error(
            "Unable to retrieve your account information."
        );

    }


    // Validate required profile fields
    if (

        !data ||

        !data.id ||

        typeof data.name !== "string" ||

        typeof data.email !== "string" ||

        typeof data.role !== "string"

    ) {

        throw new Error("Invalid user profile response.");

    }


    // Verify account activation status
    if (data.is_active !== true) {

        clearSession();

        redirectToLogin();

        return null;

    }


    // Verify supported user role
    if (!Object.hasOwn(ROLE_WORKSPACES, data.role)) {

        clearSession();

        redirectToLogin();

        return null;

    }


    return data;

}


// ==========================================
// 13. FORMAT ACCOUNT CREATION DATE
// ==========================================

function formatDate(dateValue) {

    const date = new Date(dateValue);


    // Handle invalid date values
    if (Number.isNaN(date.getTime())) {

        return "Unavailable";

    }


    // Format date for display
    return date.toLocaleString("en-IN", {

        year: "numeric",

        month: "short",

        day: "numeric",

        hour: "2-digit",

        minute: "2-digit"

    });

}


// ==========================================
// 14. DISPLAY USER PROFILE
// ==========================================

function renderUserProfile(user) {

    welcomeName.textContent = user.name;

    headerRole.textContent = user.role;

    userId.textContent = user.id;

    userName.textContent = user.name;

    userEmail.textContent = user.email;

    userRole.textContent = user.role;


    // Display account status
    accountStatus.textContent = user.is_active

        ? "Active"

        : "Inactive";


    // Apply account status styling
    accountStatus.classList.toggle(

        "inactive",

        !user.is_active

    );


    // Display formatted creation date
    createdAt.textContent = formatDate(

        user.created_at

    );

}


// ==========================================
// 15. CREATE WORKSPACE MODULE CARD
// ==========================================

function createModuleCard(moduleName) {

    const config = MODULE_CONFIG[moduleName];

    // Create card container
    const card = document.createElement("div");

    card.className = "module-card";


    // Create module heading
    const heading = document.createElement("h3");

    heading.textContent = moduleName;


    // Create module description
    const description = document.createElement("p");

    description.textContent = config
        ? config.description
        : "Module unavailable";


    // Connect elements
    card.appendChild(heading);

    card.appendChild(description);


    // Attach module navigation link when configured
    if (config && config.href) {

        const moduleLink = document.createElement("a");

        moduleLink.href = config.href;

        moduleLink.textContent = config.linkText;

        moduleLink.className = "module-link";

        card.appendChild(moduleLink);

    }


    return card;

}


// ==========================================
// 16. RENDER ROLE-BASED WORKSPACE
// ==========================================

function renderWorkspace(role) {

    const workspace = ROLE_WORKSPACES[role];


    // Display workspace heading
    workspaceTitle.textContent = workspace.title;


    // Display workspace description
    workspaceDescription.textContent =
        workspace.description;


    // Remove previously rendered cards
    workspaceModules.replaceChildren();


    // Render role-specific module cards
    workspace.modules.forEach(function (moduleName) {

        const card = createModuleCard(moduleName);

        workspaceModules.appendChild(card);

    });

}


// ==========================================
// 17. HANDLE LOGOUT
// ==========================================

function handleLogout() {

    logoutButton.disabled = true;


    // Hide authenticated information
    sessionContent.hidden = true;


    // Remove access token
    clearSession();


    // Redirect to login page
    redirectToLogin();

}


// ==========================================
// 18. CONNECT LOGOUT BUTTON
// ==========================================

logoutButton.addEventListener(

    "click",

    handleLogout

);


// ==========================================
// 19. INITIALIZE AUTHENTICATED SESSION
// ==========================================

async function initializeSession() {

    showLoading();


    try {

        // Step 1: Retrieve JWT access token
        const accessToken = getAccessToken();


        // Step 2: Check whether token exists
        if (!accessToken) {

            redirectToLogin();

            return;

        }


        // Step 3: Verify token using backend
        const currentUser = await getCurrentUser(

            accessToken

        );


        // Stop if authentication failed
        if (!currentUser) {

            return;

        }


        // Ensure session has not changed
        if (getAccessToken() !== accessToken) {

            redirectToLogin();

            return;

        }


        // Step 4: Display authenticated profile
        renderUserProfile(currentUser);


        // Step 5: Display role-based workspace
        renderWorkspace(currentUser.role);


        // Step 6: Show authenticated content
        showSessionContent();

    } catch (error) {

        // Handle backend connection failure
        if (error instanceof TypeError) {

            showError(

                "Unable to connect to the backend server."

            );

        } else {

            showError(

                error.message || "Session verification failed."

            );

        }

    }

}


// ==========================================
// 20. REVALIDATE RESTORED BROWSER PAGE
// ==========================================

window.addEventListener("pageshow", function (event) {

    // Verify session when restored from browser cache
    if (event.persisted) {

        initializeSession();

    }

});


// ==========================================
// 21. START SESSION VERIFICATION
// ==========================================

initializeSession();