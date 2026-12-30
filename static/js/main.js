// Send API Requests
async function apiRequest(url, method = "GET", data = null) {
    const options = {
        method: method,
        headers: {
            "Content-Type": "application/json"
        }
    };

    if (data !== null) {
        options.body = JSON.stringify(data);
    }

    const response = await fetch(url, options);
    const result = await response.json();

    // Handle API Errors
    if (!response.ok || !result.success) {
        throw new Error(result.error || "Request failed");
    }

    // Return Response Data
    return result.data;
}


// Display Success or Error Messages
function showMessage(element, message, type = "success") {
    element.textContent = message;
    element.className = "message message-" + type;
}


// Hide Messages
function hideMessage(element) {
    element.textContent = "";
    element.className = "hidden";
}


// Format Request Status
function createStatusBadge(status) {
    const badge = document.createElement("span");

    badge.className = "status status-" + status.toLowerCase();
    badge.textContent = status;

    return badge;
}


// Format Date and Time
function formatDate(value) {
    if (!value) {
        return "-";
    }

    return new Date(value).toLocaleString("en-GB");
}


// Logout
const logoutBtn = document.getElementById("logoutBtn");

if (logoutBtn) {
    logoutBtn.addEventListener("click", async function () {
        try {
            await apiRequest("/api/auth/logout", "POST");

            window.location.href = "/login";

        } catch (error) {
            alert(error.message);
        }
    });
}