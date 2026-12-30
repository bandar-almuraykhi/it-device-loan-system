// Get Registration Form Elements
const registerForm = document.getElementById("registerForm");
const registerMessage = document.getElementById("registerMessage");
const departmentSelect = document.getElementById("department");


// Load Departments
async function loadDepartments() {
    try {
        const result = await apiRequest("/api/auth/departments");

        for (const department of result.departments) {
            const option = document.createElement("option");

            option.value = department.id;
            option.textContent = department.name;

            departmentSelect.appendChild(option);
        }

    } catch (error) {
        showMessage(registerMessage, error.message, "error");
    }
}


// Handle Registration Form Submission
registerForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    hideMessage(registerMessage);

    // Get Form Values
    const fullName = document.getElementById("fullName").value.trim();
    const email = document.getElementById("email").value.trim();
    const departmentId = Number(departmentSelect.value);
    const password = document.getElementById("password").value;
    const confirmPassword = document.getElementById("confirmPassword").value;

    // Validate Password Confirmation
    if (password !== confirmPassword) {
        showMessage(registerMessage, "Passwords do not match", "error");
        return;
    }

    try {
        // Send Registration Request
        const result = await apiRequest("/api/auth/register", "POST", {
            full_name: fullName,
            email: email,
            department_id: departmentId,
            password: password
        });

        showMessage(registerMessage, result.message, "success");

        registerForm.reset();

        // Redirect to Login Page
        setTimeout(function () {
            window.location.href = "/login";
        }, 1500);

    } catch (error) {
        showMessage(registerMessage, error.message, "error");
    }
});


// Load Departments When Page Opens
loadDepartments();