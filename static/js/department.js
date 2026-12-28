// Store Dashboard Data
let departmentRequests = [];
let availableDevices = [];
let departmentDevices = [];

// Get Page Elements
const dashboardMessage = document.getElementById("dashboardMessage");
const requestMessage = document.getElementById("requestMessage");
const requestForm = document.getElementById("requestForm");
const requestType = document.getElementById("requestType");
const deviceSelect = document.getElementById("device");
const requestsTableBody = document.getElementById("requestsTableBody");
const devicesTableBody = document.getElementById("devicesTableBody");
const requestSearch = document.getElementById("requestSearch");
const statusFilter = document.getElementById("statusFilter");


// Load Dashboard Data
async function loadDashboard() {
    try {
        const requestsResult = await apiRequest("/api/requests");
        const devicesResult = await apiRequest("/api/devices");
        const departmentResult = await apiRequest("/api/movements/department");

        departmentRequests = requestsResult.requests;
        availableDevices = devicesResult.devices;
        departmentDevices = departmentResult.devices;

        updateStatistics();
        displayRequests();
        displayDepartmentDevices();
        loadDeviceOptions();

    } catch (error) {
        showMessage(dashboardMessage, error.message, "error");
    }
}


// Update Request Statistics
function updateStatistics() {
    document.getElementById("totalRequests").textContent =
        departmentRequests.length;

    document.getElementById("pendingRequests").textContent =
        departmentRequests.filter(item => item.status === "PENDING").length;

    document.getElementById("approvedRequests").textContent =
        departmentRequests.filter(item => item.status === "APPROVED").length;

    document.getElementById("completedRequests").textContent =
        departmentRequests.filter(item => item.status === "COMPLETED").length;
}


// Load Device Options Based on Request Type
function loadDeviceOptions() {
    deviceSelect.innerHTML = '<option value="">Select device</option>';

    let devices = [];

    if (requestType.value === "NEW_DEVICE") {
        devices = availableDevices;

    } else if (requestType.value === "FAULT_REPORT" ||
               requestType.value === "HANDBACK") {

        devices = departmentDevices.filter(device => device.is_active);
    }

    for (const device of devices) {
        const option = document.createElement("option");

        option.value = device.id;
        option.textContent = device.model;

        if (device.quantity !== undefined) {
            option.textContent += " (Held: " + device.quantity + ")";
        }

        deviceSelect.appendChild(option);
    }
}


// Create Table Cell
function addCell(row, value) {
    const cell = document.createElement("td");

    cell.textContent = value ?? "-";

    row.appendChild(cell);

    return cell;
}


// Display Department Requests
function displayRequests() {
    requestsTableBody.innerHTML = "";

    const search = requestSearch.value.trim().toLowerCase();
    const status = statusFilter.value;

    const filteredRequests = departmentRequests.filter(function (item) {
        const matchesSearch =
            String(item.id).includes(search) ||
            item.model.toLowerCase().includes(search);

        const matchesStatus = !status || item.status === status;

        return matchesSearch && matchesStatus;
    });

    for (const item of filteredRequests) {
        const row = document.createElement("tr");

        addCell(row, item.id);
        addCell(row, item.request_type);
        addCell(row, item.model);
        addCell(row, item.quantity);

        const statusCell = document.createElement("td");
        statusCell.appendChild(createStatusBadge(item.status));
        row.appendChild(statusCell);

        addCell(row, item.rejection_reason);
        addCell(row, formatDate(item.created_at));

        const actionsCell = document.createElement("td");
        actionsCell.className = "actions";

        const detailsLink = document.createElement("a");
        detailsLink.href = "/requests/" + item.id;
        detailsLink.className = "btn btn-primary";
        detailsLink.textContent = "Details";

        actionsCell.appendChild(detailsLink);

        if (item.status === "PENDING") {
            const editBtn = document.createElement("button");

            editBtn.className = "btn btn-warning";
            editBtn.textContent = "Edit";

            editBtn.addEventListener("click", function () {
                openEditForm(item);
            });

            const cancelBtn = document.createElement("button");

            cancelBtn.className = "btn btn-danger";
            cancelBtn.textContent = "Cancel";

            cancelBtn.addEventListener("click", function () {
                cancelRequest(item.id);
            });

            actionsCell.appendChild(editBtn);
            actionsCell.appendChild(cancelBtn);
        }

        row.appendChild(actionsCell);
        requestsTableBody.appendChild(row);
    }

    if (filteredRequests.length === 0) {
        const row = document.createElement("tr");
        const cell = addCell(row, "No requests found");

        cell.colSpan = 8;
        requestsTableBody.appendChild(row);
    }
}


// Display Department Devices
function displayDepartmentDevices() {
    devicesTableBody.innerHTML = "";

    for (const device of departmentDevices) {
        const row = document.createElement("tr");

        addCell(row, device.id);
        addCell(row, device.model);
        addCell(row, device.category);
        addCell(row, device.quantity);

        devicesTableBody.appendChild(row);
    }

    if (departmentDevices.length === 0) {
        const row = document.createElement("tr");
        const cell = addCell(row, "No devices held by this department");

        cell.colSpan = 4;
        devicesTableBody.appendChild(row);
    }
}

// Create New Request
requestForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    hideMessage(requestMessage);

    const type = requestType.value;
    const deviceId = Number(deviceSelect.value);
    const quantity = Number(document.getElementById("quantity").value);
    const description = document.getElementById("description").value.trim();

    // Validate Quantity
    if (!Number.isInteger(quantity) || quantity < 1 || quantity > 10) {
        showMessage(requestMessage, "Quantity must be between 1 and 10", "error");
        return;
    }

    // Validate Description
    if ((type === "NEW_DEVICE" || type === "FAULT_REPORT") && !description) {
        showMessage(requestMessage, "Description is required", "error");
        return;
    }

    try {
        const result = await apiRequest("/api/requests", "POST", {
            request_type: type,
            device_id: deviceId,
            quantity: quantity,
            description: description
        });

        showMessage(requestMessage, result.message, "success");

        requestForm.reset();

        await loadDashboard();

    } catch (error) {
        showMessage(requestMessage, error.message, "error");
    }
});


// Get Edit Form Elements
const editRequestSection = document.getElementById("editRequestSection");
const editRequestForm = document.getElementById("editRequestForm");
const editMessage = document.getElementById("editMessage");
const closeEditBtn = document.getElementById("closeEditBtn");


// Open Edit Request Form
function openEditForm(item) {
    hideMessage(editMessage);

    document.getElementById("editRequestId").value = item.id;
    document.getElementById("editQuantity").value = item.quantity;
    document.getElementById("editDescription").value = item.description || "";

    editRequestSection.classList.remove("hidden");

    editRequestSection.scrollIntoView({
        behavior: "smooth"
    });
}


// Close Edit Request Form
function closeEditForm() {
    editRequestSection.classList.add("hidden");

    editRequestForm.reset();

    hideMessage(editMessage);
}


// Update Pending Request
editRequestForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    hideMessage(editMessage);

    const requestId = Number(document.getElementById("editRequestId").value);
    const quantity = Number(document.getElementById("editQuantity").value);
    const description = document.getElementById("editDescription").value.trim();

    if (!Number.isInteger(quantity) || quantity < 1 || quantity > 10) {
        showMessage(editMessage, "Quantity must be between 1 and 10", "error");
        return;
    }

    try {
        const result = await apiRequest(
            "/api/requests/" + requestId,
            "PUT",
            {
                quantity: quantity,
                description: description
            }
        );

        closeEditForm();

        showMessage(dashboardMessage, result.message, "success");

        await loadDashboard();

    } catch (error) {
        showMessage(editMessage, error.message, "error");
    }
});


// Cancel Pending Request
async function cancelRequest(requestId) {

    const confirmed = confirm("Are you sure you want to cancel this request?");

    if (!confirmed) {
        return;
    }

    try {
        const result = await apiRequest(
            "/api/requests/" + requestId,
            "DELETE"
        );

        closeEditForm();

        showMessage(dashboardMessage, result.message, "success");

        await loadDashboard();

    } catch (error) {
        showMessage(dashboardMessage, error.message, "error");
    }
}


// Handle Dashboard Events
requestType.addEventListener("change", loadDeviceOptions);

requestSearch.addEventListener("input", displayRequests);

statusFilter.addEventListener("change", displayRequests);

closeEditBtn.addEventListener("click", closeEditForm);


// Load Dashboard When Page Opens
loadDashboard();