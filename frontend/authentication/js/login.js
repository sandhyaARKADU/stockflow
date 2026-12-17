// ==========================================
// 1. BACKEND API CONFIGURATION
// ==========================================

const API_BASE_URL = window.STOCKFLOW_CONFIG.API_BASE_URL;

const LOGIN_API = `${API_BASE_URL}/auth/login`;

const PROFILE_API = `${API_BASE_URL}/auth/me`;


// ==========================================
// 2. GET HTML ELEMENTS
// ==========================================

const loginForm = document.getElementById("loginForm");

const emailInput = document.getElementById("email");

const passwordInput = document.getElementById("password");

const message = document.getElementById("message");

const loginButton = document.getElementById("loginButton");


// ==========================================
// 3. APPLICATION STATE
// ==========================================

let isSubmitting = false;

const TOKEN_KEY = "access_token";


// ==========================================
// 4. SUPPORTED USER ROLES
// ==========================================

const ALLOWED_ROLES = [

    "ADMIN",

    "MANAGER",

    "SALES_STAFF",

    "WAREHOUSE_STAFF"

];


// ==========================================
// 5. DISPLAY RESPONSE MESSAGE
// ==========================================

function showMessage(text, type) {

    message.textContent = text;

    message.className = `message ${type}`;

    message.hidden = false;

}


// ==========================================
// 6. CLEAR PREVIOUS MESSAGE
// ==========================================

function clearMessage() {

    message.textContent = "";

    message.className = "message";

    message.hidden = true;

}


// ==========================================
// 7. VALIDATE LOGIN FORM
// ==========================================

function validateForm(email, password) {

    // Validate email address
    if (!email || !emailInput.validity.valid) {

        return "Please enter a valid email address.";

    }


    // Validate email length
    if (email.length > 255) {

        return "Email address is too long.";

    }


    // Validate password
    if (!password) {

        return "Please enter your password.";

    }


    // Validate password maximum length
    if (password.length > 128) {

        return "Password is too long.";

    }


    // All validations passed
    return null;

}


// ==========================================
// 8. HANDLE LOADING STATE
// ==========================================

function setLoading(loading) {

    isSubmitting = loading;

    loginButton.disabled = loading;

    loginButton.textContent = loading
        ? "Logging in..."
        : "Login";

}


// ==========================================
// 9. HANDLE BACKEND ERROR RESPONSE
// ==========================================

function getErrorMessage(response, data) {

    // Invalid credentials
    if (response.status === 401) {

        return "Invalid email, password or authentication session.";

    }


    // Inactive account or permission restriction
    if (response.status === 403) {

        return typeof data?.detail === "string"
            ? data.detail
            : "Access denied.";

    }


    // Request validation error
    if (response.status === 422) {

        return "Invalid login details. Please check your inputs.";

    }


    // Too many requests
    if (response.status === 429) {

        return "Too many attempts. Please try again later.";

    }


    // Backend server error
    if (response.status >= 500) {

        return "Server error. Please try again later.";

    }


    // Other backend errors
    if (typeof data?.detail === "string") {

        return data.detail;

    }


    return "Authentication failed. Please try again.";

}


// ==========================================
// 10. SEND LOGIN API REQUEST
// ==========================================

async function loginUser(loginData) {

    const response = await fetch(LOGIN_API, {

        method: "POST",

        headers: {

            "Content-Type": "application/json",

            "Accept": "application/json"

        },

        body: JSON.stringify(loginData),

        signal: AbortSignal.timeout(15000)

    });


    // Read backend response
    const data = await response.json().catch(() => null);


    // Handle unsuccessful login
    if (!response.ok) {

        throw new Error(

            getErrorMessage(response, data)

        );

    }


    // Validate access token response
    if (

        typeof data?.access_token !== "string" ||

        !data.access_token ||

        data.token_type !== "bearer"

    ) {

        throw new Error("Invalid authentication response.");

    }


    // Return login response
    return data;

}


// ==========================================
// 11. GET AUTHENTICATED USER PROFILE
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


    // Read authenticated user details
    const data = await response.json().catch(() => null);


    // Handle profile request errors
    if (!response.ok) {

        throw new Error(

            getErrorMessage(response, data)

        );

    }


    // Validate profile response
    if (!data || !data.id || !data.name || !data.role) {

        throw new Error("Invalid user profile response.");

    }


    // Verify account status
    if (data.is_active !== true) {

        throw new Error("Account is inactive.");

    }


    // Verify supported user role
    if (!ALLOWED_ROLES.includes(data.role)) {

        throw new Error("Invalid user role.");

    }


    return data;

}


// ==========================================
// 12. SAVE AUTHENTICATION SESSION
// ==========================================

function saveSession(accessToken) {

    sessionStorage.setItem(

        TOKEN_KEY,

        accessToken

    );

}


// ==========================================
// 13. CLEAR AUTHENTICATION SESSION
// ==========================================

function clearSession() {

    sessionStorage.removeItem(TOKEN_KEY);

}


// ==========================================
// 14. HANDLE SUCCESSFUL LOGIN
// ==========================================

function handleSuccessfulLogin(user) {

    showMessage(

        `Login successful. Welcome ${user.name}! Role: ${user.role}`,

        "success"

    );
    // Redirect to authenticated dashboard page
    window.location.replace("../dashboard/dashboard.html");

}


// ==========================================
// 15. HANDLE LOGIN FORM SUBMISSION
// ==========================================

async function handleLogin(event) {

    // Prevent default browser form submission
    event.preventDefault();


    // Prevent duplicate requests
    if (isSubmitting) {

        return;

    }


    // Clear previous message
    clearMessage();


    // Read user input values
    const email = emailInput.value.trim().toLowerCase();

    const password = passwordInput.value;


    // Validate user inputs
    const validationError = validateForm(email, password);


    // Stop if validation fails
    if (validationError) {

        showMessage(validationError, "error");

        return;

    }


    // Prepare backend request data
    const loginData = {

        email: email,

        password: password

    };


    // Enable loading state
    setLoading(true);


    try {

        // Remove previous authentication session
        clearSession();


        // Step 1: Authenticate user
        const loginResponse = await loginUser(loginData);


        // Step 2: Retrieve access token
        const accessToken = loginResponse.access_token;


        // Step 3: Retrieve authenticated user profile
        const currentUser = await getCurrentUser(accessToken);


        // Step 4: Save verified authentication session
        saveSession(accessToken);


        // Step 5: Clear login form
        loginForm.reset();


        // Step 6: Handle successful login
        handleSuccessfulLogin(currentUser);

    } catch (error) {

        // Remove invalid or incomplete session
        clearSession();


        // Handle network connection errors
        if (error instanceof TypeError) {

            showMessage(

                "Unable to connect to the backend server.",

                "error"

            );

        } else {

            showMessage(

                error.message,

                "error"

            );

        }

    } finally {

        // Restore login button
        setLoading(false);

    }

}


// ==========================================
// 16. CONNECT LOGIN FORM SUBMIT EVENT
// ==========================================

loginForm.addEventListener(

    "submit",

    handleLogin

);


// ==========================================
// 17. INITIALIZE LOGIN PAGE
// ==========================================

function initializeLoginPage() {

    clearMessage();

    loginButton.disabled = false;

}


// ==========================================
// 18. START LOGIN PAGE
// ==========================================

initializeLoginPage();