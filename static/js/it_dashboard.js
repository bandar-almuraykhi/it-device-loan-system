// Store Dashboard Data
let allRequests = [];
let stockDevices = [];

// Get Page Elements
const dashboardMessage = document.getElementById("dashboardMessage");
const requestsTableBody = document.getElementById("requestsTableBody");

const typeFilter = document.getElementById("typeFilter");
const statusFilter = document.getElementById("statusFilter");
const departmentFilter = document.getElementById("departmentFilter");
const dateFrom = document.getElementById("dateFrom");
const dateTo = document.getElementById("dateTo");


// Load Departments
async function loadDepartments() {
    try {
        const result = await apiRequest("/api/auth/departments");

        for (const department of result.departments) {
            const option = document.createElement("option");

            option.value = department.id;
            option.textContent = department.name;

            departmentFilter.appendChild(option);
        }

    } catch (error) {
        showMessage(dashboardMessage, error.message, "error");
    }
}


// Create Table Cell
function addCell(row, value) {
    const cell = document.createElement("td");

    cell.textContent = value ?? "-";

    row.appendChild(cell);

    return cell;
}


// Load All Requests
async function loadRequests() {
    try {
        const result = await apiRequest("/api/it/requests");

        allRequests = result.requests;

        updateStatistics();

        await applyFilters();

    } catch (error) {
        showMessage(dashboardMessage, error.message, "error");
    }
}


// Update Dashboard Statistics
function updateStatistics() {
    document.getElementById("totalRequests").textContent =
        allRequests.length;

    document.getElementById("pendingRequests").textContent =
        allRequests.filter(item => item.status === "PENDING").length;

    document.getElementById("approvedRequests").textContent =
        allRequests.filter(item => item.status === "APPROVED").length;

    document.getElementById("completedRequests").textContent =
        allRequests.filter(item => item.status === "COMPLETED").length;

    document.getElementById("lowStockDevices").textContent =
        stockDevices.filter(device => device.low_stock && device.is_active).length;
}


// Apply Request Filters
async function applyFilters() {
    const params = new URLSearchParams();

    if (typeFilter.value) {
        params.set("request_type", typeFilter.value);
    }

    if (statusFilter.value) {
        params.set("status", statusFilter.value);
    }

    if (departmentFilter.value) {
        params.set("department_id", departmentFilter.value);
    }

    if (dateFrom.value) {
        params.set("date_from", dateFrom.value);
    }

    if (dateTo.value) {
        params.set("date_to", dateTo.value);
    }

    if (dateFrom.value && dateTo.value &&
        dateFrom.value > dateTo.value) {

        showMessage(dashboardMessage, "Invalid date range", "error");
        return;
    }

    try {
        const result = await apiRequest(
            "/api/it/requests?" + params.toString()
        );

        displayRequests(result.requests);

    } catch (error) {
        showMessage(dashboardMessage, error.message, "error");
    }
}


// Clear Request Filters
function clearFilters() {
    typeFilter.value = "";
    statusFilter.value = "";
    departmentFilter.value = "";
    dateFrom.value = "";
    dateTo.value = "";

    hideMessage(dashboardMessage);

    applyFilters();
}


// Display Requests
function displayRequests(requests) {
    requestsTableBody.innerHTML = "";

    for (const item of requests) {
        const row = document.createElement("tr");

        addCell(row, item.id);
        addCell(row, item.department_name);
        addCell(row, item.request_type);
        addCell(row, item.model);
        addCell(row, item.quantity);

        const statusCell = document.createElement("td");
        statusCell.appendChild(createStatusBadge(item.status));
        row.appendChild(statusCell);

        addCell(row, formatDate(item.created_at));

        const actionsCell = document.createElement("td");
        actionsCell.className = "actions";

        // Details Link
        const detailsLink = document.createElement("a");

        detailsLink.href = "/requests/" + item.id;
        detailsLink.className = "btn btn-primary";
        detailsLink.textContent = "Details";

        actionsCell.appendChild(detailsLink);

        // Pending Request Actions
        if (item.status === "PENDING") {
            const approveBtn = document.createElement("button");

            approveBtn.className = "btn btn-success";
            approveBtn.textContent = "Approve";

            approveBtn.addEventListener("click", function () {
                approveRequest(item.id);
            });

            const rejectBtn = document.createElement("button");

            rejectBtn.className = "btn btn-danger";
            rejectBtn.textContent = "Reject";

            rejectBtn.addEventListener("click", function () {
                openRejectForm(item.id);
            });

            actionsCell.appendChild(approveBtn);
            actionsCell.appendChild(rejectBtn);
        }

        row.appendChild(actionsCell);
        requestsTableBody.appendChild(row);
    }

    if (requests.length === 0) {
        const row = document.createElement("tr");
        const cell = addCell(row, "No requests found");

        cell.colSpan = 8;
        requestsTableBody.appendChild(row);
    }
}


// Approve Request
async function approveRequest(requestId) {
    if (!confirm("Are you sure you want to approve this request?")) {
        return;
    }

    try {
        const result = await apiRequest(
            "/api/it/requests/" + requestId + "/approve",
            "PUT"
        );

        showMessage(dashboardMessage, result.message, "success");

        await loadRequests();

    } catch (error) {
        showMessage(dashboardMessage, error.message, "error");
    }
}


// Get Reject Form Elements
const rejectSection = document.getElementById("rejectSection");
const rejectForm = document.getElementById("rejectForm");
const rejectMessage = document.getElementById("rejectMessage");


// Open Reject Form
function openRejectForm(requestId) {
    rejectForm.reset();

    hideMessage(rejectMessage);

    document.getElementById("rejectRequestId").value = requestId;

    rejectSection.classList.remove("hidden");

    rejectSection.scrollIntoView({
        behavior: "smooth"
    });
}


// Close Reject Form
function closeRejectForm() {
    rejectSection.classList.add("hidden");

    rejectForm.reset();

    hideMessage(rejectMessage);
}


// Reject Request
rejectForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    const requestId = Number(
        document.getElementById("rejectRequestId").value
    );

    const reason = document.getElementById("rejectionReason").value.trim();

    if (!reason) {
        showMessage(rejectMessage, "Rejection reason is required", "error");
        return;
    }

    try {
        const result = await apiRequest(
            "/api/it/requests/" + requestId + "/reject",
            "PUT",
            {
                rejection_reason: reason
            }
        );

        closeRejectForm();

        showMessage(dashboardMessage, result.message, "success");

        await loadRequests();

    } catch (error) {
        showMessage(rejectMessage, error.message, "error");
    }
});


// Request Management Events
document.getElementById("applyFiltersBtn")
    .addEventListener("click", applyFilters);

document.getElementById("clearFiltersBtn")
    .addEventListener("click", clearFilters);

document.getElementById("closeRejectBtn")
    .addEventListener("click", closeRejectForm);

// Get Device Form Elements
const deviceForm = document.getElementById("deviceForm");
const deviceMessage = document.getElementById("deviceMessage");

const editDeviceSection = document.getElementById("editDeviceSection");
const editDeviceForm = document.getElementById("editDeviceForm");
const editDeviceMessage = document.getElementById("editDeviceMessage");


// Add New Device
deviceForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    hideMessage(deviceMessage);

    const model = document.getElementById("deviceModel").value.trim();
    const category = document.getElementById("deviceCategory").value.trim();
    const minimumSpare = Number(document.getElementById("minimumSpare").value);
    const openingQuantity = Number(document.getElementById("openingQuantity").value);

    // Validate Device Information
    if (!model || !category) {
        showMessage(deviceMessage, "Model and category are required", "error");
        return;
    }

    if (!Number.isInteger(minimumSpare) || minimumSpare < 0) {
        showMessage(deviceMessage, "Invalid minimum spare level", "error");
        return;
    }

    if (!Number.isInteger(openingQuantity) || openingQuantity < 1) {
        showMessage(deviceMessage, "Opening quantity must be positive", "error");
        return;
    }

    try {
        const result = await apiRequest("/api/devices", "POST", {
            model: model,
            category: category,
            minimum_spare_level: minimumSpare,
            opening_quantity: openingQuantity
        });

        showMessage(deviceMessage, result.message, "success");

        deviceForm.reset();

        await loadStock();

    } catch (error) {
        showMessage(deviceMessage, error.message, "error");
    }
});


// Open Edit Device Form
function openEditDeviceForm(device) {
    hideMessage(editDeviceMessage);

    document.getElementById("editDeviceId").value = device.id;
    document.getElementById("editModel").value = device.model;
    document.getElementById("editCategory").value = device.category;
    document.getElementById("editMinimumSpare").value =
        device.minimum_spare_level;

    editDeviceSection.classList.remove("hidden");

    editDeviceSection.scrollIntoView({
        behavior: "smooth"
    });
}


// Close Edit Device Form
function closeEditDeviceForm() {
    editDeviceSection.classList.add("hidden");

    editDeviceForm.reset();

    hideMessage(editDeviceMessage);
}


// Update Device Information
editDeviceForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    hideMessage(editDeviceMessage);

    const deviceId = Number(document.getElementById("editDeviceId").value);
    const model = document.getElementById("editModel").value.trim();
    const category = document.getElementById("editCategory").value.trim();
    const minimumSpare = Number(document.getElementById("editMinimumSpare").value);

    if (!model || !category) {
        showMessage(editDeviceMessage, "Model and category are required", "error");
        return;
    }

    if (!Number.isInteger(minimumSpare) || minimumSpare < 0) {
        showMessage(editDeviceMessage, "Invalid minimum spare level", "error");
        return;
    }

    try {
        const result = await apiRequest(
            "/api/devices/" + deviceId,
            "PUT",
            {
                model: model,
                category: category,
                minimum_spare_level: minimumSpare
            }
        );

        closeEditDeviceForm();

        showMessage(dashboardMessage, result.message, "success");

        await loadStock();

    } catch (error) {
        showMessage(editDeviceMessage, error.message, "error");
    }
});


// Deactivate Device
async function deactivateDevice(deviceId) {

    if (!confirm("Are you sure you want to deactivate this device?")) {
        return;
    }

    try {
        const result = await apiRequest(
            "/api/devices/" + deviceId,
            "DELETE"
        );

        closeEditDeviceForm();

        showMessage(dashboardMessage, result.message, "success");

        await loadStock();

    } catch (error) {
        showMessage(dashboardMessage, error.message, "error");
    }
}


// Device Management Events
document.getElementById("closeEditDeviceBtn")
    .addEventListener("click", closeEditDeviceForm);   
    
// Get Stock Management Elements
const stockTableBody = document.getElementById("stockTableBody");
const stockSearch = document.getElementById("stockSearch");
const stockFilter = document.getElementById("stockFilter");
const receiptForm = document.getElementById("receiptForm");
const receiptDevice = document.getElementById("receiptDevice");
const receiptMessage = document.getElementById("receiptMessage");


// Load Store Inventory
async function loadStock() {
    try {
        const result = await apiRequest("/api/movements/store");

        stockDevices = result.devices;

        displayStock();
        loadReceiptDevices();
        updateStatistics();

    } catch (error) {
        showMessage(dashboardMessage, error.message, "error");
    }
}


// Display Store Inventory
function displayStock() {
    stockTableBody.innerHTML = "";

    const search = stockSearch.value.trim().toLowerCase();
    const filter = stockFilter.value;

    // Filter Devices by Search and Stock Status
    const filteredDevices = stockDevices.filter(function (device) {

        const matchesSearch =
            device.model.toLowerCase().includes(search) ||
            device.category.toLowerCase().includes(search);

        let matchesStock = true;

        if (filter === "LOW_STOCK") {
            matchesStock = device.low_stock && device.is_active;
        } else if (filter === "IN_STOCK") {
            matchesStock = !device.low_stock && device.is_active;
        }

        return matchesSearch && matchesStock;
    });

    for (const device of filteredDevices) {
        const row = document.createElement("tr");

        // Highlight Low Stock Devices
        if (device.low_stock && device.is_active) {
            row.classList.add("low-stock");
        }

        addCell(row, device.id);
        addCell(row, device.model);
        addCell(row, device.category);
        addCell(row, device.store_balance);
        addCell(row, device.minimum_spare_level);
        addCell(row, device.low_stock ? "Low Stock" : "Available");
        addCell(row, device.is_active ? "Active" : "Inactive");

        const actionsCell = document.createElement("td");
        actionsCell.className = "actions";

        // Edit Device Button
        const editBtn = document.createElement("button");

        editBtn.className = "btn btn-warning";
        editBtn.textContent = "Edit";

        editBtn.addEventListener("click", function () {
            openEditDeviceForm(device);
        });

        actionsCell.appendChild(editBtn);

        // Deactivate Active Devices
        if (device.is_active) {
            const deactivateBtn = document.createElement("button");

            deactivateBtn.className = "btn btn-danger";
            deactivateBtn.textContent = "Deactivate";

            deactivateBtn.addEventListener("click", function () {
                deactivateDevice(device.id);
            });

            actionsCell.appendChild(deactivateBtn);
        }

        row.appendChild(actionsCell);
        stockTableBody.appendChild(row);
    }

    if (filteredDevices.length === 0) {
        const row = document.createElement("tr");
        const cell = addCell(row, "No devices found");

        cell.colSpan = 8;
        stockTableBody.appendChild(row);
    }
}


// Load Active Devices for Stock Receipt
function loadReceiptDevices() {
    receiptDevice.innerHTML =
        '<option value="">Select device</option>';

    for (const device of stockDevices) {
        if (device.is_active) {
            const option = document.createElement("option");

            option.value = device.id;
            option.textContent = device.model;

            receiptDevice.appendChild(option);
        }
    }
}


// Receive New Stock
receiptForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    hideMessage(receiptMessage);

    const deviceId = Number(receiptDevice.value);
    const quantity = Number(
        document.getElementById("receiptQuantity").value
    );

    // Validate Receipt Information
    if (!Number.isInteger(deviceId) || deviceId < 1) {
        showMessage(receiptMessage, "Please select a device", "error");
        return;
    }

    if (!Number.isInteger(quantity) || quantity < 1) {
        showMessage(receiptMessage, "Quantity must be positive", "error");
        return;
    }

    try {
        const result = await apiRequest(
            "/api/movements/receipt",
            "POST",
            {
                device_id: deviceId,
                quantity: quantity
            }
        );

        showMessage(receiptMessage, result.message, "success");

        receiptForm.reset();

        await loadStock();

    } catch (error) {
        showMessage(receiptMessage, error.message, "error");
    }
});


// Stock Filter Events
stockSearch.addEventListener("input", displayStock);
stockFilter.addEventListener("change", displayStock);


// Initialize Dashboard
async function initializeDashboard() {
    await loadDepartments();
    await loadRequests();
    await loadStock();
}


// Load Dashboard When Page Opens
initializeDashboard();    