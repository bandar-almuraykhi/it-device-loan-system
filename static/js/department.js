// Store Dashboard Data
let departmentRequests = [];
let availableDevices = [];
let departmentDevices = [];

// Get Page Elements
const dashboardMessage = document.getElementById("dashboardMessage");
const requestsTableBody = document.getElementById("requestsTableBody");
const devicesTableBody = document.getElementById("devicesTableBody");
const requestSearch = document.getElementById("requestSearch");
const statusFilter = document.getElementById("statusFilter");

// Get New Device Form Elements
const newDeviceForm = document.getElementById("newDeviceForm");
const newDeviceMessage = document.getElementById("newDeviceMessage");
const newDeviceSelect = document.getElementById("newDevice");

// Get Fault Report Form Elements
const faultReportForm = document.getElementById("faultReportForm");
const faultReportMessage = document.getElementById("faultReportMessage");
const faultDeviceSelect = document.getElementById("faultDevice");

// Get Handback Form Elements
const handbackForm = document.getElementById("handbackForm");
const handbackMessage = document.getElementById("handbackMessage");
const handbackDeviceSelect = document.getElementById("handbackDevice");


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


// Populate Device Select
function populateDeviceSelect(selectElement, devices) {

    selectElement.innerHTML = '<option value="">Select device</option>';

    for (const device of devices) {

        const option = document.createElement("option");

        option.value = device.id;
        option.textContent = device.model;

        if (device.quantity !== undefined) {
            option.textContent += " (Held: " + device.quantity + ")";
        }

        selectElement.appendChild(option);
    }
}


// Load Device Options for All Request Forms
function loadDeviceOptions() {

    const heldDevices = departmentDevices.filter(device => device.is_active);

    populateDeviceSelect(newDeviceSelect, availableDevices);

    populateDeviceSelect(faultDeviceSelect, heldDevices);

    populateDeviceSelect(handbackDeviceSelect, heldDevices);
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

// Submit Request
async function submitRequest(form, message, type, deviceId, quantity, description) {

    hideMessage(message);

    // Validate Quantity
    if (!Number.isInteger(quantity) || quantity < 1 || quantity > 10) {
        showMessage(message, "Quantity must be between 1 and 10", "error");
        return;
    }

    // Validate Description
    if ((type === "NEW_DEVICE" || type === "FAULT_REPORT") && !description) {
        showMessage(message, "Description is required", "error");
        return;
    }

    try {
        const result = await apiRequest("/api/requests", "POST", {
            request_type: type,
            device_id: deviceId,
            quantity: quantity,
            description: description
        });

        showMessage(message, result.message, "success");

        form.reset();

        await loadDashboard();

    } catch (error) {
        showMessage(message, error.message, "error");
    }
}


// Submit New Device Request
newDeviceForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    await submitRequest(
        newDeviceForm,
        newDeviceMessage,
        "NEW_DEVICE",
        Number(newDeviceSelect.value),
        Number(document.getElementById("newDeviceQuantity").value),
        document.getElementById("newDeviceDescription").value.trim()
    );
});


// Submit Fault Report
faultReportForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    await submitRequest(
        faultReportForm,
        faultReportMessage,
        "FAULT_REPORT",
        Number(faultDeviceSelect.value),
        Number(document.getElementById("faultQuantity").value),
        document.getElementById("faultDescription").value.trim()
    );
});


// Submit Handback Request
handbackForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    await submitRequest(
        handbackForm,
        handbackMessage,
        "HANDBACK",
        Number(handbackDeviceSelect.value),
        Number(document.getElementById("handbackQuantity").value),
        document.getElementById("handbackDescription").value.trim()
    );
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
requestSearch.addEventListener("input", displayRequests);

statusFilter.addEventListener("change", displayRequests);

closeEditBtn.addEventListener("click", closeEditForm);


// Load Dashboard When Page Opens
loadDashboard();