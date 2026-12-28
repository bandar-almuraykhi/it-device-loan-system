// Get Page Information
const pageData = document.getElementById("pageData");
const requestId = Number(pageData.dataset.requestId);
const userRole = pageData.dataset.role;

let currentRequest = null;
let currentSignature = null;


// Get Page Elements
const pageMessage = document.getElementById("pageMessage");
const historyTableBody = document.getElementById("historyTableBody");

const signaturePadSection = document.getElementById("signaturePadSection");
const completionSection = document.getElementById("completionSection");


// Load Request Details
async function loadRequestDetails() {
    try {
        const result = await apiRequest("/api/requests/" + requestId);

        currentRequest = result.request;
        currentSignature = result.signature;

        displayRequestDetails();
        displayHistory(result.history);
        displaySignature();
        updateAvailableActions();

    } catch (error) {
        showMessage(pageMessage, error.message, "error");
    }
}


// Display Request Information
function displayRequestDetails() {
    document.getElementById("requestId").textContent =
        currentRequest.id;

    document.getElementById("departmentName").textContent =
        currentRequest.department_name;

    document.getElementById("requestedBy").textContent =
        currentRequest.full_name;

    document.getElementById("requestType").textContent =
        currentRequest.request_type;

    document.getElementById("deviceModel").textContent =
        currentRequest.model;

    document.getElementById("deviceCategory").textContent =
        currentRequest.category;

    document.getElementById("requestQuantity").textContent =
        currentRequest.quantity;

    document.getElementById("requestDescription").textContent =
        currentRequest.description || "-";

    document.getElementById("rejectionReason").textContent =
        currentRequest.rejection_reason || "-";

    document.getElementById("createdAt").textContent =
        formatDate(currentRequest.created_at);

    document.getElementById("updatedAt").textContent =
        formatDate(currentRequest.updated_at);

    const statusElement = document.getElementById("requestStatus");

    statusElement.innerHTML = "";

    statusElement.appendChild(
        createStatusBadge(currentRequest.status)
    );
}


// Create Table Cell
function addCell(row, value) {
    const cell = document.createElement("td");

    cell.textContent = value ?? "-";

    row.appendChild(cell);

    return cell;
}


// Display Request History
function displayHistory(history) {
    historyTableBody.innerHTML = "";

    for (const item of history) {
        const row = document.createElement("tr");

        addCell(row, item.old_status || "-");

        const statusCell = document.createElement("td");

        statusCell.appendChild(
            createStatusBadge(item.new_status)
        );

        row.appendChild(statusCell);

        addCell(row, item.changed_by);
        addCell(row, item.notes);
        addCell(row, formatDate(item.changed_at));

        historyTableBody.appendChild(row);
    }

    if (history.length === 0) {
        const row = document.createElement("tr");
        const cell = addCell(row, "No history available");

        cell.colSpan = 5;

        historyTableBody.appendChild(row);
    }
}


// Display Saved Signature
function displaySignature() {
    const signatureStatus = document.getElementById("signatureStatus");
    const savedSignature = document.getElementById("savedSignature");
    const signatureImage = document.getElementById("signatureImage");

    if (!currentSignature) {
        signatureStatus.textContent = "No signature available.";

        savedSignature.classList.add("hidden");

        return;
    }

    signatureStatus.textContent = "Signature saved successfully.";

    document.getElementById("signerName").textContent =
        currentSignature.signer_name;

    document.getElementById("signedAt").textContent =
        formatDate(currentSignature.signed_at);

    signatureImage.onerror = function () {
        signatureStatus.textContent = "Unable to load signature image.";
    };

    signatureImage.src = "/api/signatures/" + requestId;

    savedSignature.classList.remove("hidden");
}


// Control Available Actions
function updateAvailableActions() {
    signaturePadSection.classList.add("hidden");
    completionSection.classList.add("hidden");

    if (currentRequest.status !== "APPROVED") {
        return;
    }

    // Department User Signature
    const departmentCanSign =
        userRole === "DEPARTMENT_USER" &&
        (
            currentRequest.request_type === "NEW_DEVICE" ||
            currentRequest.request_type === "FAULT_REPORT"
        );

    // IT Officer Signature
    const itOfficerCanSign =
        userRole === "IT_OFFICER" &&
        currentRequest.request_type === "HANDBACK";

    // Show Signature Pad
    if (!currentSignature &&
        (departmentCanSign || itOfficerCanSign)) {

        signaturePadSection.classList.remove("hidden");
    }

    // Show Completion Section for IT Officer
    if (userRole === "IT_OFFICER") {
        completionSection.classList.remove("hidden");

        const faultActionSection =
            document.getElementById("faultActionSection");

        if (currentRequest.request_type === "FAULT_REPORT") {
            faultActionSection.classList.remove("hidden");
        } else {
            faultActionSection.classList.add("hidden");
        }

        document.getElementById("completeRequestBtn").disabled =
            !currentSignature;
    }
}

// Get Signature Pad Elements
const signatureCanvas = document.getElementById("signatureCanvas");
const signatureContext = signatureCanvas.getContext("2d");

const clearSignatureBtn = document.getElementById("clearSignatureBtn");
const saveSignatureBtn = document.getElementById("saveSignatureBtn");
const signatureMessage = document.getElementById("signatureMessage");

let isDrawing = false;
let hasSignature = false;


// Configure Signature Drawing
signatureContext.lineWidth = 2;
signatureContext.lineCap = "round";
signatureContext.lineJoin = "round";
signatureContext.strokeStyle = "black";


// Get Pointer Position
function getPointerPosition(event) {
    const rect = signatureCanvas.getBoundingClientRect();

    return {
        x: (event.clientX - rect.left) *
            (signatureCanvas.width / rect.width),

        y: (event.clientY - rect.top) *
            (signatureCanvas.height / rect.height)
    };
}


// Start Drawing
function startDrawing(event) {
    event.preventDefault();

    if (isDrawing || event.button !== 0) {
        return;
    }

    isDrawing = true;

    signatureCanvas.setPointerCapture(event.pointerId);

    const position = getPointerPosition(event);

    signatureContext.beginPath();

    signatureContext.moveTo(position.x, position.y);
}


// Draw Signature
function drawSignature(event) {
    if (!isDrawing) {
        return;
    }

    event.preventDefault();

    const position = getPointerPosition(event);

    signatureContext.lineTo(position.x, position.y);
    signatureContext.stroke();

    hasSignature = true;

    clearSignatureBtn.disabled = false;
    saveSignatureBtn.disabled = false;
}


// Stop Drawing
function stopDrawing() {
    isDrawing = false;

    signatureContext.closePath();
}


// Clear Signature
function clearSignature() {
    signatureContext.clearRect(
        0,
        0,
        signatureCanvas.width,
        signatureCanvas.height
    );

    isDrawing = false;
    hasSignature = false;

    clearSignatureBtn.disabled = true;
    saveSignatureBtn.disabled = true;

    hideMessage(signatureMessage);
}


// Save Signature
async function saveSignature() {
    if (!hasSignature) {
        showMessage(
            signatureMessage,
            "Please draw your signature first",
            "error"
        );

        return;
    }

    if (!confirm("Save this signature? It cannot be changed later.")) {
        return;
    }

    saveSignatureBtn.disabled = true;
    clearSignatureBtn.disabled = true;

    try {
        // Convert Canvas Drawing to PNG
        const signatureData = signatureCanvas.toDataURL("image/png");

        // Send Signature to Backend
        const result = await apiRequest(
            "/api/signatures/" + requestId,
            "POST",
            {
                signature: signatureData
            }
        );

        clearSignature();

        showMessage(pageMessage, result.message, "success");

        await loadRequestDetails();

    } catch (error) {
        showMessage(signatureMessage, error.message, "error");

        saveSignatureBtn.disabled = !hasSignature;
        clearSignatureBtn.disabled = !hasSignature;
    }
}


// Signature Pad Events
signatureCanvas.addEventListener("pointerdown", startDrawing);
signatureCanvas.addEventListener("pointermove", drawSignature);
signatureCanvas.addEventListener("pointerup", stopDrawing);
signatureCanvas.addEventListener("pointercancel", stopDrawing);
signatureCanvas.addEventListener("lostpointercapture", stopDrawing);

clearSignatureBtn.addEventListener("click", clearSignature);
saveSignatureBtn.addEventListener("click", saveSignature);

// Get Completion Elements
const completeRequestBtn = document.getElementById("completeRequestBtn");
const completionMessage = document.getElementById("completionMessage");
const faultAction = document.getElementById("faultAction");


// Complete Request
async function completeRequest() {
    hideMessage(completionMessage);

    // Validate Request Status
    if (!currentRequest || currentRequest.status !== "APPROVED") {
        showMessage(completionMessage, "Request must be approved", "error");
        return;
    }

    // Check Signature
    if (!currentSignature) {
        showMessage(completionMessage, "Signature is required", "error");
        return;
    }

    let endpoint = "/api/it/requests/" + requestId;
    let data = null;

    // Select Endpoint Based on Request Type
    switch (currentRequest.request_type) {

        case "NEW_DEVICE":
            endpoint += "/complete-new";
            break;

        case "FAULT_REPORT":
            endpoint += "/complete-fault";

            if (!faultAction.value) {
                showMessage(
                    completionMessage,
                    "Please select a completion action",
                    "error"
                );

                return;
            }

            data = {
                action: faultAction.value
            };

            break;

        case "HANDBACK":
            endpoint += "/complete-handback";
            break;

        default:
            showMessage(completionMessage, "Invalid request type", "error");
            return;
    }

    // Confirm Request Completion
    if (!confirm("Are you sure you want to complete this request?")) {
        return;
    }

    completeRequestBtn.disabled = true;

    try {
        const result = await apiRequest(endpoint, "PUT", data);

        showMessage(pageMessage, result.message, "success");

        await loadRequestDetails();

    } catch (error) {
        showMessage(completionMessage, error.message, "error");

        completeRequestBtn.disabled = false;
    }
}


// Completion Event
completeRequestBtn.addEventListener("click", completeRequest);


// Load Request Details When Page Opens
loadRequestDetails();