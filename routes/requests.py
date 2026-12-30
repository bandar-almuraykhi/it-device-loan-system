# Import Required Modules
from flask import Blueprint, request, jsonify, session
from mysql.connector import Error
from db import get_db_connection
from utils import role_required, login_required
from stock import get_store_balance, get_department_balance

# Create Requests Blueprint
requests_bp = Blueprint(
    "requests",
    __name__,
    url_prefix="/api/requests"
)

# Create Department Request
@requests_bp.route("", methods=["POST"])
@role_required("DEPARTMENT_USER")
def create_request():

    # Get Request Data
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON data"}), 400

    # Get Request Information
    request_type = data.get("request_type")
    device_id = data.get("device_id")
    quantity = data.get("quantity")
    description = data.get("description")

    # Get Current User Information
    user_id = session["user_id"]
    department_id = session["department_id"]

    # Validate Request Type
    if request_type not in ["NEW_DEVICE", "FAULT_REPORT", "HANDBACK"]:
        return jsonify({"error": "Invalid request type"}), 400

    # Validate Device ID
    if type(device_id) is not int or device_id <= 0:
        return jsonify({"error": "Invalid device ID"}), 400

    if device_id > 2147483647:
        return jsonify({"error": "Invalid device ID"}), 400

    # Validate Quantity
    if type(quantity) is not int or not 1 <= quantity <= 10:
        return jsonify({"error": "Quantity must be between 1 and 10"}), 400

    # Validate Request Description
    if request_type in ["NEW_DEVICE", "FAULT_REPORT"]:
        if not isinstance(description, str) or not description.strip():
            return jsonify({"error": "Description is required"}), 400

    if description is not None:
        if not isinstance(description, str):
            return jsonify({"error": "Invalid description"}), 400

        description = description.strip()

        if len(description) > 2000:
            return jsonify({"error": "Description is too long"}), 400

    # Initialize Database Variables
    conn = None
    cursor = None

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Check if Device Exists
        cursor.execute(
            """
            SELECT id, is_active
            FROM devices
            WHERE id = %s
            """,
            (device_id,)
        )

        device = cursor.fetchone()

        if not device:
            return jsonify({"error": "Device not found"}), 404

        # Check Device Status
        if not device["is_active"]:
            return jsonify({"error": "Device is inactive"}), 409

        # Validate Department Device Balance
        if request_type in ["FAULT_REPORT", "HANDBACK"]:

            department_balance = get_department_balance(
                cursor,
                device_id,
                department_id
            )

            if department_balance < quantity:
                return jsonify({
                    "error": "Insufficient department device balance"
                }), 409

         # Insert New Request
        cursor.execute(
            """
            INSERT INTO requests
            (user_id, department_id, device_id,
             request_type, quantity, description, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                user_id,
                department_id,
                device_id,
                request_type,
                quantity,
                description,
                "PENDING"
            )
        )

        request_id = cursor.lastrowid

        # Record Initial Request History
        cursor.execute(
            """
            INSERT INTO request_history
            (request_id, changed_by, old_status,
             new_status, notes)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                request_id,
                user_id,
                None,
                "PENDING",
                "Request created"
            )
        )

        # Save Changes
        conn.commit()

        return jsonify({
            "message": "Request created successfully",
            "request_id": request_id,
            "status": "PENDING"
        }), 201

    except Error:
        if conn:
            conn.rollback()

        return jsonify({"error": "Database error"}), 500

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()

# Get Department Requests
@requests_bp.route("", methods=["GET"])
@role_required("DEPARTMENT_USER")
def get_department_requests():

    # Get Current User Department
    department_id = session["department_id"]

    conn = None
    cursor = None

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Get Requests Belonging to the Department
        cursor.execute(
            """
            SELECT requests.id,
                   requests.request_type,
                   requests.quantity,
                   requests.description,
                   requests.status,
                   requests.rejection_reason,
                   requests.created_at,
                   requests.updated_at,
                   devices.model,
                   devices.category,
                   users.full_name
            FROM requests
            INNER JOIN devices
                ON requests.device_id = devices.id
            INNER JOIN users
                ON requests.user_id = users.id
            WHERE requests.department_id = %s
            ORDER BY requests.id DESC
            """,
            (department_id,)
        )

        requests = cursor.fetchall()

        return jsonify({"requests": requests}), 200

    except Error:
        return jsonify({"error": "Database error"}), 500

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()

# Get Request Details
@requests_bp.route("/<int:request_id>", methods=["GET"])
@login_required
def get_request_details(request_id):

    # Get Current User Role and Department
    role = session.get("role")
    department_id = session.get("department_id")

    conn = None
    cursor = None

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Get Request Details
        cursor.execute(
            """
            SELECT requests.*,
                   devices.model,
                   devices.category,
                   users.full_name,
                   departments.name AS department_name
            FROM requests
            INNER JOIN devices
                ON requests.device_id = devices.id
            INNER JOIN users
                ON requests.user_id = users.id
            INNER JOIN departments
                ON requests.department_id = departments.id
            WHERE requests.id = %s
            """,
            (request_id,)
        )

        request_details = cursor.fetchone()

        # Check if Request Exists
        if not request_details:
            return jsonify({"error": "Request not found"}), 404

        # Check User Permissions
        if role == "DEPARTMENT_USER":
            if request_details["department_id"] != department_id:
                return jsonify({"error": "Forbidden"}), 403

        elif role != "IT_OFFICER":
            return jsonify({"error": "Forbidden"}), 403

        # Get Request Status History
        cursor.execute(
            """
            SELECT request_history.old_status,
                   request_history.new_status,
                   request_history.notes,
                   request_history.changed_at,
                   users.full_name AS changed_by
            FROM request_history
            INNER JOIN users
                ON request_history.changed_by = users.id
            WHERE request_history.request_id = %s
            ORDER BY request_history.id ASC
            """,
            (request_id,)
        )

        history = cursor.fetchall()

        # Get Signature Information
        cursor.execute(
            """
            SELECT signatures.id,
                   signatures.signed_at,
                   signatures.file_size,
                   users.full_name AS signer_name
            FROM signatures
            INNER JOIN users
                ON signatures.signed_by = users.id
            WHERE signatures.request_id = %s
            """,
            (request_id,)
        )

        signature = cursor.fetchone()

        # Return Request Details
        return jsonify({
            "request": request_details,
            "history": history,
            "signature": signature
        }), 200

    except Error:
        return jsonify({"error": "Database error"}), 500

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()

# Update Pending Request
@requests_bp.route("/<int:request_id>", methods=["PUT"])
@role_required("DEPARTMENT_USER")
def update_request(request_id):

    # Get Current User Department
    department_id = session["department_id"]

    # Get Request Data
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON data"}), 400

    # Get Updated Information
    quantity = data.get("quantity")
    description = data.get("description")

    # Validate Quantity
    if type(quantity) is not int or not 1 <= quantity <= 10:
        return jsonify({
            "error": "Quantity must be between 1 and 10"
        }), 400

    # Validate Description
    if description is not None:

        if not isinstance(description, str):
            return jsonify({"error": "Invalid description"}), 400

        description = description.strip()

        if len(description) > 2000:
            return jsonify({"error": "Description is too long"}), 400  

     # Initialize Database Variables
    conn = None
    cursor = None

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Get Request Information
        cursor.execute(
            """
            SELECT id, department_id, device_id,
                   request_type, status
            FROM requests
            WHERE id = %s
            FOR UPDATE
            """,
            (request_id,)
        )

        existing_request = cursor.fetchone()

        # Check if Request Exists
        if not existing_request:
            return jsonify({"error": "Request not found"}), 404

        # Check Department Ownership
        if existing_request["department_id"] != department_id:
            return jsonify({"error": "Forbidden"}), 403

        # Check Request Status
        if existing_request["status"] != "PENDING":
            return jsonify({
                "error": "Only pending requests can be updated"
            }), 409

        # Get Original Request Type and Device
        request_type = existing_request["request_type"]
        device_id = existing_request["device_id"]

        # Validate Required Description
        if request_type in ["NEW_DEVICE", "FAULT_REPORT"]:
            if not description:
                return jsonify({
                    "error": "Description is required"
                }), 400     

        # Check Device Status
        cursor.execute(
            """
            SELECT is_active
            FROM devices
            WHERE id = %s
            """,
            (device_id,)
        )

        device = cursor.fetchone()

        if not device:
            return jsonify({"error": "Device not found"}), 404

        if not device["is_active"]:
            return jsonify({"error": "Device is inactive"}), 409

        # Validate Department Device Balance
        if request_type in ["FAULT_REPORT", "HANDBACK"]:

            department_balance = get_department_balance(
                cursor,
                device_id,
                department_id
            )

            if department_balance < quantity:
                return jsonify({
                    "error": "Insufficient department device balance"
                }), 409

        # Update Request Information
        cursor.execute(
            """
            UPDATE requests
            SET quantity = %s, description = %s
            WHERE id = %s
            """,
            (quantity, description, request_id)
        )

        # Save Changes
        conn.commit()

        return jsonify({
            "message": "Request updated successfully",
            "request_id": request_id
        }), 200      
    
    except Error:
        if conn:
            conn.rollback()

        return jsonify({"error": "Database error"}), 500

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close() 

# Cancel Pending Request
@requests_bp.route("/<int:request_id>", methods=["DELETE"])
@role_required("DEPARTMENT_USER")
def cancel_request(request_id):

    # Get Current User Information
    user_id = session["user_id"]
    department_id = session["department_id"]

    # Initialize Database Variables
    conn = None
    cursor = None

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Get Request Information
        cursor.execute(
            """
            SELECT id, department_id, status
            FROM requests
            WHERE id = %s
            FOR UPDATE
            """,
            (request_id,)
        )

        existing_request = cursor.fetchone()

        # Check if Request Exists
        if not existing_request:
            return jsonify({"error": "Request not found"}), 404

        # Check Department Ownership
        if existing_request["department_id"] != department_id:
            return jsonify({"error": "Forbidden"}), 403

        # Check Request Status
        if existing_request["status"] != "PENDING":
            return jsonify({
                "error": "Only pending requests can be cancelled"
            }), 409  

                # Cancel the Request
        cursor.execute(
            """
            UPDATE requests
            SET status = %s
            WHERE id = %s
            """,
            ("CANCELLED", request_id)
        )

        # Record Request Status History
        cursor.execute(
            """
            INSERT INTO request_history
            (request_id, changed_by, old_status,
             new_status, notes)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                request_id,
                user_id,
                "PENDING",
                "CANCELLED",
                "Request cancelled by department user"
            )
        )

        # Save Changes
        conn.commit()

        return jsonify({
            "message": "Request cancelled successfully",
            "request_id": request_id,
            "status": "CANCELLED"
        }), 200   
    
    except Error:
        if conn:
            conn.rollback()

        return jsonify({"error": "Database error"}), 500

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()      