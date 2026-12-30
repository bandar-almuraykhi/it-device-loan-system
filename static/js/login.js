// Get Login Form and Message
const loginForm = document.getElementById("loginForm");
const loginMessage = document.getElementById("loginMessage");


// Handle Login Form Submission
loginForm.addEventListener("submit", async function (event) {

    // Prevent Default Form Submission
    event.preventDefault();

    hideMessage(loginMessage);

    // Get Form Values
    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;

    try {
        // Send Login Request
        await apiRequest("/api/auth/login", "POST", {
            email: email,
            password: password
        });

        // Redirect to the Home Route
        window.location.href = "/";

    } catch (error) {

        // Display Error Message
        showMessage(loginMessage, error.message, "error");
    }
});