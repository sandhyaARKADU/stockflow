// ==========================================
// 1. BACKEND API CONFIGURATION
// ==========================================

const API_BASE_URL = window.STOCKFLOW_CONFIG.API_BASE_URL;

const PROFILE_API = `${API_BASE_URL}/auth/me`;

const CHANGE_PASSWORD_API = `${API_BASE_URL}/auth/change-password`;

const TOKEN_KEY = "access_token";

const LOGIN_PAGE = "login.html";

const ALLOWED_ROLES = [
    "ADMIN",
    "MANAGER",
    "SALES_STAFF",
    "WAREHOUSE_STAFF"
];


// ==========================================
// 2. GET HTML ELEMENTS
// ==========================================

const loadingSection = document.getElementById("loadingSection");

const changePasswordContent = document.getElementById("changePasswordContent");

const accountSummary = document.getElementById("accountSummary");

const changePasswordForm = document.getElementById("changePasswordForm");

const currentPasswordInput = document.getElementById("currentPassword");

const newPasswordInput = document.getElementById("newPassword");

const confirmPasswordInput = document.getElementById("confirmPassword");

const message = document.getElementById("message");

const submitButton = document.getElementById("submitButton");

const logoutButton = document.getElementById("logoutButton");


// ==========================================
// 3. APPLICATION STATE
// ==========================================

let isSubmitting = false;

let currentUser = null;


// ==========================================
// 4. SESSION HELPERS
// ==========================================

function getAccessToken() {

    return sessionStorage.getItem(TOKEN_KEY);

}

function clearSessionAndRedirect() {

    sessionStorage.removeItem(TOKEN_KEY);

    window.location.replace(LOGIN_PAGE);

}


// ==========================================
// 5. MESSAGE AND LOADING HELPERS
// ==========================================

function showMessage(text, type) {

    message.textContent = text;

    message.className = `message ${type}`;

}

function clearMessage() {

    message.textContent = "";

    message.className = "message";

}

function setSubmitting(submitting) {

    isSubmitting = submitting;

    submitButton.disabled = submitting;

    submitButton.textContent = submitting
        ? "Updating..."
        : "Update Password";

}


// ==========================================
// 6. PASSWORD VISIBILITY TOGGLES
// ==========================================

function resetPasswordVisibility() {

    document.querySelectorAll(".toggle-password").forEach(function (button) {

        const targetId = button.dataset.target;

        const input = document.getElementById(targetId);

        if (input) {
            input.type = "password";
        }

        button.textContent = "Show";

        button.setAttribute("aria-pressed", "false");

    });

}

document.querySelectorAll(".toggle-password").forEach(function (button) {

    button.addEventListener("click", function () {

        const targetId = button.dataset.target;

        const input = document.getElementById(targetId);

        if (!input) {
            return;
        }

        const showing = input.type === "text";

        input.type = showing ? "password" : "text";

        button.textContent = showing ? "Show" : "Hide";

        button.setAttribute("aria-pressed", showing ? "false" : "true");

    });

});


// ==========================================
// 7. VALIDATION MATCHING BACKEND SCHEMA
// ==========================================

function validateForm(currentPassword, newPassword, confirmPassword) {

    if (!currentPassword) {
        return "Enter your current password.";
    }

    if (currentPassword.length > 128) {
        return "Current password must be at most 128 characters.";
    }

    if (newPassword.length < 8 || newPassword.length > 128) {
        return "New password must be between 8 and 128 characters.";
    }

    if (!newPassword.trim()) {
        return "New password cannot contain only whitespace.";
    }

    if (newPassword === currentPassword) {
        return "New password must differ from current password.";
    }

    if (confirmPassword !== newPassword) {
        return "New password and confirmation do not match.";
    }

    return null;

}


// ==========================================
// 8. VERIFY AUTHENTICATED SESSION
// ==========================================

async function verifySession() {

    const token = getAccessToken();

    if (!token) {

        clearSessionAndRedirect();

        return false;

    }

    let response;

    try {

        response = await fetch(PROFILE_API, {

            method: "GET",

            headers: {
                "Authorization": `Bearer ${token}`,
                "Accept": "application/json"
            },

            cache: "no-store",

            signal: AbortSignal.timeout(15000)

        });

    } catch (error) {

        if (error.name === "TimeoutError" || error.name === "AbortError") {
            throw new Error("Session check timed out. Please try again.");
        }

        throw new Error("Unable to connect to the backend server.");

    }

    if (response.status === 401 || response.status === 403) {

        clearSessionAndRedirect();

        return false;

    }

    const user = await response.json().catch(() => null);

    if (!response.ok || !user || !user.id) {

        throw new Error("Unable to verify your session.");

    }

    if (user.is_active !== true || !ALLOWED_ROLES.includes(user.role)) {

        clearSessionAndRedirect();

        return false;

    }

    currentUser = user;

    accountSummary.textContent =
        `Signed in as ${user.name} (${user.email})`;

    return true;

}


// ==========================================
// 9. SUBMIT PASSWORD CHANGE REQUEST
// ==========================================

async function handleChangePassword(event) {

    event.preventDefault();

    if (isSubmitting) {
        return;
    }

    clearMessage();

    const currentPassword = currentPasswordInput.value;

    const newPassword = newPasswordInput.value;

    const confirmPassword = confirmPasswordInput.value;

    const validationError = validateForm(
        currentPassword,
        newPassword,
        confirmPassword
    );

    if (validationError) {

        showMessage(validationError, "error");

        return;

    }

    const token = getAccessToken();

    if (!token) {

        clearSessionAndRedirect();

        return;

    }

    setSubmitting(true);

    try {

        const response = await fetch(CHANGE_PASSWORD_API, {

            method: "PATCH",

            headers: {
                "Authorization": `Bearer ${token}`,
                "Content-Type": "application/json",
                "Accept": "application/json"
            },

            body: JSON.stringify({
                current_password: currentPassword,
                new_password: newPassword
            }),

            cache: "no-store",

            signal: AbortSignal.timeout(15000)

        });

        if (response.status === 401 || response.status === 403) {

            clearSessionAndRedirect();

            return;

        }

        if (response.status === 204) {

            // Backend immediately invalidates the active token version on password change.
            sessionStorage.removeItem(TOKEN_KEY);

            changePasswordForm.reset();

            resetPasswordVisibility();

            submitButton.disabled = true;

            logoutButton.textContent = "Sign In Again";

            showMessage(
                "Password updated successfully. Your active session has ended; please sign in again with your new password.",
                "success"
            );

            return;

        }

        const data = await response.json().catch(() => null);

        if (response.status === 400 || response.status === 422) {

            const detail =
                data && typeof data.detail === "string"
                    ? data.detail
                    : "Please verify your current and new password requirements.";

            showMessage(detail, "error");

            return;

        }

        const detail =
            data && typeof data.detail === "string"
                ? data.detail
                : `Unable to update password (${response.status}).`;

        showMessage(detail, "error");

    } catch (error) {

        if (error.name === "TimeoutError" || error.name === "AbortError") {

            showMessage(
                "Request timed out. Please try again.",
                "error"
            );

        } else {

            showMessage(
                "Unable to connect to the backend server.",
                "error"
            );

        }

    } finally {

        setSubmitting(false);

        if (!getAccessToken()) {
            submitButton.disabled = true;
        }

    }

}


// ==========================================
// 10. INITIALIZE PAGE
// ==========================================

changePasswordForm.addEventListener("submit", handleChangePassword);

logoutButton.addEventListener("click", clearSessionAndRedirect);

async function initializeChangePasswordPage() {

    try {

        const authorized = await verifySession();

        if (!authorized) {
            return;
        }

        loadingSection.hidden = true;

        changePasswordContent.hidden = false;

        submitButton.disabled = false;

    } catch (error) {

        loadingSection.replaceChildren();
        loadingSection.className = "message error";
        const errSpan = document.createElement("span");
        errSpan.textContent = `${error.message} `;
        const loginLink = document.createElement("a");
        loginLink.href = LOGIN_PAGE;
        loginLink.textContent = "Back to Login";
        loadingSection.append(errSpan, loginLink);

    }

}

window.addEventListener("pageshow", function (event) {

    if (event.persisted) {
        window.location.reload();
    }

});

initializeChangePasswordPage();
