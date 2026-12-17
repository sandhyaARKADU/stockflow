// ==========================================
// 1. BACKEND API CONFIGURATION
// ==========================================

const API_BASE_URL = window.STOCKFLOW_CONFIG.API_BASE_URL;

const REGISTER_API = `${API_BASE_URL}/auth/register`;


// ==========================================
// 2. GET HTML ELEMENTS
// ==========================================

const registerForm = document.getElementById("registerForm");

const nameInput = document.getElementById("name");

const emailInput = document.getElementById("email");

const passwordInput = document.getElementById("password");

const confirmPasswordInput =
    document.getElementById("confirmPassword");

const message = document.getElementById("message");

const registerButton =
    document.getElementById("registerButton");


// ==========================================
// 3. FORM SUBMISSION STATE
// ==========================================

let isSubmitting = false;


// ==========================================
// 4. DISPLAY RESPONSE MESSAGE
// ==========================================

function showMessage(text, type) {

    message.textContent = text;

    message.className = `message ${type}`;

    message.hidden = false;

}


// ==========================================
// 5. CLEAR PREVIOUS MESSAGE
// ==========================================

function clearMessage() {

    message.textContent = "";

    message.className = "message";

    message.hidden = true;

}


// ==========================================
// 6. VALIDATE REGISTRATION FORM
// ==========================================

function validateForm(
    name,
    email,
    password,
    confirmPassword
) {

    // Validate full name
    if (name.length < 2 || name.length > 100) {

        return "Name must contain 2 to 100 characters.";

    }


    // Validate email address
    if (!email || !emailInput.validity.valid) {

        return "Please enter a valid email address.";

    }


    // Validate email length
    if (email.length > 255) {

        return "Email address is too long.";

    }


    // Validate password length
    if (password.length < 8 || password.length > 128) {

        return "Password must contain 8 to 128 characters.";

    }


    // Reject whitespace-only passwords
    if (!password.trim()) {

        return "Password cannot contain only spaces.";

    }


    // Validate confirm password
    if (password !== confirmPassword) {

        return "Passwords do not match.";

    }


    // All validations passed
    return null;

}


// ==========================================
// 7. HANDLE LOADING STATE
// ==========================================

function setLoading(loading) {

    isSubmitting = loading;

    registerButton.disabled = loading;

    registerButton.textContent = loading
        ? "Registering..."
        : "Register";

}


// ==========================================
// 8. HANDLE BACKEND ERROR RESPONSE
// ==========================================

function getErrorMessage(response, data) {

    // Duplicate email
    if (response.status === 409) {

        return "Email already registered.";

    }


    // Backend validation error
    if (response.status === 422) {

        return "Invalid registration details. Please check your inputs.";

    }


    // Service unavailable
    if (response.status === 503) {

        return "Registration is temporarily unavailable.";

    }


    // Server-side error
    if (response.status >= 500) {

        return "Server error. Please try again later.";

    }


    // Other backend error messages
    if (typeof data?.detail === "string") {

        return data.detail;

    }


    // Default error message
    return "Registration failed. Please try again.";

}


// ==========================================
// 9. SEND REGISTRATION API REQUEST
// ==========================================

async function registerUser(userData) {

    const response = await fetch(REGISTER_API, {

        method: "POST",

        headers: {

            "Content-Type": "application/json",

            "Accept": "application/json"

        },

        body: JSON.stringify(userData),

        signal: AbortSignal.timeout(15000)

    });


    // Safely read backend JSON response
    const data = await response.json().catch(() => null);


    // Handle unsuccessful HTTP response
    if (!response.ok) {

        throw new Error(
            getErrorMessage(response, data)
        );

    }


    // Verify expected registration response
    if (response.status !== 201 || !data?.id) {

        throw new Error("Unexpected registration response.");

    }


    // Return registered user details
    return data;

}


// ==========================================
// 10. HANDLE REGISTRATION FORM SUBMISSION
// ==========================================

async function handleRegistration(event) {

    // Prevent default browser form submission
    event.preventDefault();


    // Prevent duplicate submissions
    if (isSubmitting) {

        return;

    }


    // Clear previous response message
    clearMessage();


    // Read user input values
    const name = nameInput.value.trim();

    const email = emailInput.value.trim().toLowerCase();

    const password = passwordInput.value;

    const confirmPassword = confirmPasswordInput.value;


    // Validate registration form
    const validationError = validateForm(
        name,
        email,
        password,
        confirmPassword
    );


    // Stop if validation fails
    if (validationError) {

        showMessage(validationError, "error");

        return;

    }


    // Prepare backend request data
    const userData = {

        name: name,

        email: email,

        password: password

    };


    // Disable button while processing
    setLoading(true);


    try {

        // Send registration request to backend
        await registerUser(userData);


        // Clear registration form
        registerForm.reset();


        // Display successful registration message
        showMessage(

            "Registration successful. Please wait for administrator approval before logging in.",

            "success"

        );

    } catch (error) {

        // Handle network connection errors
        if (error instanceof TypeError) {

            showMessage(

                "Unable to connect to the server. Please check the backend connection.",

                "error"

            );

        } else {

            // Display backend error
            showMessage(

                error.message,

                "error"

            );

        }

    } finally {

        // Restore register button
        setLoading(false);

    }

}


// ==========================================
// 11. CONNECT FORM SUBMIT EVENT
// ==========================================

registerForm.addEventListener(

    "submit",

    handleRegistration

);


// ==========================================
// 12. INITIALIZE REGISTRATION PAGE
// ==========================================

function initializeRegistrationPage() {

    clearMessage();

    registerButton.disabled = false;

}


// ==========================================
// 13. START REGISTRATION PAGE
// ==========================================

initializeRegistrationPage();