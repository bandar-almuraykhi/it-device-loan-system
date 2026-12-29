// Get Reports Page Elements
const reportsMessage = document.getElementById("reportsMessage");
const requestsReportBody = document.getElementById("requestsReportBody");
const devicesReportBody = document.getElementById("devicesReportBody");
const faultsReportBody = document.getElementById("faultsReportBody");


// Add a Cell to a Table Row
function addCell(row, value) {
    const cell = document.createElement("td");

    cell.textContent = value ?? "-";

    row.appendChild(cell);

    return cell;
}


// Display an Empty Report Message
function displayEmptyReport(tableBody, columns) {
    const row = document.createElement("tr");
    const cell = document.createElement("td");

    cell.colSpan = columns;
    cell.textContent = "No records found.";
    cell.className = "text-center";

    row.appendChild(cell);
    tableBody.appendChild(row);
}

// Display Requests Summary Report
function displayRequestsReport(report) {

    requestsReportBody.innerHTML = "";

    // Check if the Report Is Empty
    if (report.length === 0) {
        displayEmptyReport(requestsReportBody, 3);
        return;
    }

    // Create a Table Row for Each Record
    report.forEach(function (item) {

        const row = document.createElement("tr");

        addCell(row, item.request_type);

        const statusCell = addCell(row, "");
        statusCell.appendChild(createStatusBadge(item.status));

        addCell(row, item.total_requests);

        requestsReportBody.appendChild(row);
    });
}

// Display Devices by Department Report
function displayDevicesReport(report) {

    devicesReportBody.innerHTML = "";

    // Check if the Report Is Empty
    if (report.length === 0) {
        displayEmptyReport(devicesReportBody, 4);
        return;
    }

    // Create a Table Row for Each Record
    report.forEach(function (item) {

        const row = document.createElement("tr");

        addCell(row, item.department_name);
        addCell(row, item.model);
        addCell(row, item.category);
        addCell(row, item.quantity);

        devicesReportBody.appendChild(row);
    });
}

// Display Fault Reports by Department
function displayFaultsReport(report) {

    faultsReportBody.innerHTML = "";

    // Check if the Report Is Empty
    if (report.length === 0) {
        displayEmptyReport(faultsReportBody, 2);
        return;
    }

    // Create a Table Row for Each Record
    report.forEach(function (item) {

        const row = document.createElement("tr");

        addCell(row, item.department_name);
        addCell(row, item.total_faults);

        faultsReportBody.appendChild(row);
    });
}

// Load All Reports from the API
async function loadReports() {

    try {

        hideMessage(reportsMessage);

        // Retrieve Reports Data
        const requestsData = await apiRequest("/api/reports/requests");
        const devicesData = await apiRequest("/api/reports/devices");
        const faultsData = await apiRequest("/api/reports/faults");

        // Display Reports
        displayRequestsReport(requestsData.report);
        displayDevicesReport(devicesData.report);
        displayFaultsReport(faultsData.report);

    } catch (error) {

        showMessage(reportsMessage, error.message, "error");
    }
}


// Load Reports When the Page Opens
loadReports();