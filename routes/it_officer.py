# Import Required Modules
from flask import Blueprint, request, jsonify, session
from mysql.connector import Error
from db import get_db_connection
from utils import role_required
from stock import get_store_balance, get_department_balance
from datetime import datetime
from routes.signatures import verify_completion_signature

# Create IT Officer Blueprint
it_officer_bp = Blueprint(
    "it_officer",
    __name__,
    url_prefix="/api/it"
)

# Get All Requests
@it_officer_bp.route("/requests", methods=["GET"])
@role_required("IT_OFFICER")
def get_all_requests():

    # Get Optional Filters
    request_type = request.args.get("request_type")
    status = request.args.get("status")
    department_id = request.args.get("department_id")
    date_from = request.args.get("date_from")
    date_to = request.args.get("date_to")

    # Validate Request Type
    if request_type is not None:
        if request_type not in [
            "NEW_DEVICE", "FAULT_REPORT", "HANDBACK"
        ]:
            return jsonify({"error": "Invalid request type"}), 400

    # Validate Request Status
    if status is not None:
        if status not in [
            "PENDING", "APPROVED", "REJECTED",
            "COMPLETED", "CANCELLED"
        ]:
            return jsonify({"error": "Invalid status"}), 400

    # Validate Department ID
    if department_id is not None:
        try:
            department_id = int(department_id)

            if not 1 <= department_id <= 2147483647:
                return jsonify({
                    "error": "Invalid department ID"
                }), 400

        except ValueError:
            return jsonify({
                "error": "Invalid department ID"
            }), 400

    # Validate Date Filters
    try:
        if date_from is not None:
            date_from = datetime.strptime(
                date_from, "%Y-%m-%d"
            ).date()

        if date_to is not None:
            date_to = datetime.strptime(
                date_to, "%Y-%m-%d"
            ).date()

    except ValueError:
        return jsonify({
            "error": "Invalid date format. Use YYYY-MM-DD"
        }), 400

    # Validate Date Range
    if date_from is not None and date_to is not None:
        if date_from > date_to:
            return jsonify({
                "error": "Invalid date range"
            }), 400

    # Build Base SQL Query
    query = """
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
               departments.name AS department_name,
               users.full_name
        FROM requests
        INNER JOIN devices
            ON requests.device_id = devices.id
        INNER JOIN departments
            ON requests.department_id = departments.id
        INNER JOIN users
            ON requests.user_id = users.id
        WHERE 1 = 1
    """

    # Initialize Query Parameters
    params = []

    # Apply Request Type Filter
    if request_type is not None:
        query += " AND requests.request_type = %s"
        params.append(request_type)

    # Apply Status Filter
    if status is not None:
        query += " AND requests.status = %s"
        params.append(status)

    # Apply Department Filter
    if department_id is not None:
        query += " AND requests.department_id = %s"
        params.append(department_id)

    # Apply Start Date Filter Using Saudi Time
    if date_from is not None:
        query += """
            AND DATE(
                CONVERT_TZ(requests.created_at, '+00:00', '+03:00')
            ) >= %s
        """
        params.append(date_from)

    # Apply End Date Filter Using Saudi Time
    if date_to is not None:
        query += """
            AND DATE(
                CONVERT_TZ(requests.created_at, '+00:00', '+03:00')
            ) <= %s
        """
        params.append(date_to)

    # Order Requests by Newest First
    query += " ORDER BY requests.id DESC"

    # Initialize Database Variables
    conn = None
    cursor = None

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Execute SQL Query
        cursor.execute(query, tuple(params))

        # Get All Matching Requests
        requests = cursor.fetchall()

        return jsonify({
            "requests": requests
        }), 200

    except Error:
        return jsonify({"error": "Database error"}), 500

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()

# Approve Pending Request
@it_officer_bp.route("/requests/<int:request_id>/approve",
                     methods=["PUT"])
@role_required("IT_OFFICER")
def approve_request(request_id):

    # Get Current IT Officer
    user_id = session["user_id"]

    conn = None
    cursor = None

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Start Transaction
        conn.start_transaction(isolation_level="READ COMMITTED")

        # Lock and Get Request Information
        cursor.execute(
            """
            SELECT id, department_id, device_id,
                   request_type, quantity, status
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

        # Check Request Status
        if existing_request["status"] != "PENDING":
            return jsonify({
                "error": "Only pending requests can be approved"
            }), 409

        # Get Request Information
        device_id = existing_request["device_id"]
        department_id = existing_request["department_id"]
        request_type = existing_request["request_type"]
        quantity = existing_request["quantity"]

        # Lock Device Record
        cursor.execute(
            """
            SELECT id
            FROM devices
            WHERE id = %s
            FOR UPDATE
            """,
            (device_id,)
        )

        device = cursor.fetchone()

        if not device:
            return jsonify({"error": "Device not found"}), 404

        # Validate Store Balance for New Device Requests
        if request_type == "NEW_DEVICE":

            store_balance = get_store_balance(cursor, device_id)

            # Calculate Quantities Reserved by Approved Requests
            cursor.execute(
                """
                SELECT COALESCE(SUM(quantity), 0) AS reserved
                FROM requests
                WHERE device_id = %s
                AND request_type = 'NEW_DEVICE'
                AND status = 'APPROVED'
                """,
                (device_id,)
            )

            reserved = int(cursor.fetchone()["reserved"])
            available_balance = store_balance - reserved

            if available_balance < quantity:
                return jsonify({
                    "error": "Insufficient available store balance"
                }), 409

        # Validate Department Balance
        if request_type in ["FAULT_REPORT", "HANDBACK"]:

            department_balance = get_department_balance(
                cursor,
                device_id,
                department_id
            )

            # Calculate Quantities Reserved by Approved Requests
            cursor.execute(
                """
                SELECT COALESCE(SUM(quantity), 0) AS reserved
                FROM requests
                WHERE device_id = %s
                AND department_id = %s
                AND request_type IN ('FAULT_REPORT', 'HANDBACK')
                AND status = 'APPROVED'
                """,
                (device_id, department_id)
            )

            reserved = int(cursor.fetchone()["reserved"])
            available_balance = department_balance - reserved

            if available_balance < quantity:
                return jsonify({
                    "error": "Insufficient available department balance"
                }), 409

        # Approve the Request
        cursor.execute(
            """
            UPDATE requests
            SET status = %s
            WHERE id = %s
            """,
            ("APPROVED", request_id)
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
                "APPROVED",
                "Request approved by IT officer"
            )
        )

        # Save Changes
        conn.commit()

        return jsonify({
            "message": "Request approved successfully",
            "request_id": request_id,
            "status": "APPROVED"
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


# Reject Pending Request
@it_officer_bp.route("/requests/<int:request_id>/reject",
                     methods=["PUT"])
@role_required("IT_OFFICER")
def reject_request(request_id):

    # Get Current IT Officer
    user_id = session["user_id"]

    # Get Request Data
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON data"}), 400

    # Validate Rejection Reason
    rejection_reason = data.get("rejection_reason")

    if not isinstance(rejection_reason, str) or not rejection_reason.strip():
        return jsonify({"error": "Rejection reason is required"}), 400

    rejection_reason = rejection_reason.strip()

    if len(rejection_reason) > 2000:
        return jsonify({"error": "Rejection reason is too long"}), 400

    conn = None
    cursor = None

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Lock and Get Request Information
        cursor.execute(
            """
            SELECT id, status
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

        # Check Request Status
        if existing_request["status"] != "PENDING":
            return jsonify({
                "error": "Only pending requests can be rejected"
            }), 409

        # Reject the Request
        cursor.execute(
            """
            UPDATE requests
            SET status = %s, rejection_reason = %s
            WHERE id = %s
            """,
            ("REJECTED", rejection_reason, request_id)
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
                "REJECTED",
                rejection_reason
            )
        )

        # Save Changes
        conn.commit()

        return jsonify({
            "message": "Request rejected successfully",
            "request_id": request_id,
            "status": "REJECTED",
            "rejection_reason": rejection_reason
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

# Complete New Device Request
@it_officer_bp.route("/requests/<int:request_id>/complete-new",
                     methods=["PUT"])
@role_required("IT_OFFICER")
def complete_new_device_request(request_id):

    # Get Current IT Officer
    user_id = session["user_id"]

    conn = None
    cursor = None

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Start Transaction
        conn.start_transaction(isolation_level="READ COMMITTED")

        # Lock and Get Request Information
        cursor.execute(
            """
            SELECT id, department_id, device_id,
                   request_type, quantity, status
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

        # Check Request Status
        if existing_request["status"] != "APPROVED":
            return jsonify({
                "error": "Only approved requests can be completed"
            }), 409

        # Check Request Type
        if existing_request["request_type"] != "NEW_DEVICE":
            return jsonify({
                "error": "Invalid request type for this action"
            }), 400

        # Validate Completion Signature
        signature_error = verify_completion_signature(
            cursor,
            request_id,
            existing_request["request_type"],
            existing_request["department_id"]
        )

        if signature_error:
            return jsonify({
                "error": signature_error
            }), 400
        
        # Get Request Information
        device_id = existing_request["device_id"]
        department_id = existing_request["department_id"]
        quantity = existing_request["quantity"]

        # Lock Device Record
        cursor.execute(
            """
            SELECT id
            FROM devices
            WHERE id = %s
            FOR UPDATE
            """,
            (device_id,)
        )

        if not cursor.fetchone():
            return jsonify({"error": "Device not found"}), 404

        # Recheck Store Balance
        store_balance = get_store_balance(cursor, device_id)

        if store_balance < quantity:
            return jsonify({
                "error": "Insufficient store balance"
            }), 409

        # Record Device Issue Movement
        cursor.execute(
            """
            INSERT INTO movements
            (device_id, department_id, request_id,
             created_by, movement_type, quantity)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                device_id,
                department_id,
                request_id,
                user_id,
                "ISSUE",
                quantity
            )
        )

        # Complete the Request
        cursor.execute(
            """
            UPDATE requests
            SET status = %s
            WHERE id = %s
            """,
            ("COMPLETED", request_id)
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
                "APPROVED",
                "COMPLETED",
                "Devices issued to department"
            )
        )

        # Calculate Updated Balances
        store_balance = get_store_balance(cursor, device_id)

        department_balance = get_department_balance(
            cursor,
            device_id,
            department_id
        )

        # Save All Changes
        conn.commit()

        return jsonify({
            "message": "Request completed successfully",
            "request_id": request_id,
            "status": "COMPLETED",
            "store_balance": store_balance,
            "department_balance": department_balance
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

# Complete Fault Report Request
@it_officer_bp.route("/requests/<int:request_id>/complete-fault",
                     methods=["PUT"])
@role_required("IT_OFFICER")
def complete_fault_report(request_id):

    # Get Current IT Officer
    user_id = session["user_id"]

    # Get Request Data
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON data"}), 400

    # Validate Completion Action
    action = data.get("action")

    if action not in ["REPAIRED", "WRITE_OFF"]:
        return jsonify({"error": "Invalid completion action"}), 400

    conn = None
    cursor = None

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Start Transaction
        conn.start_transaction(isolation_level="READ COMMITTED")

        # Lock and Get Request Information
        cursor.execute(
            """
            SELECT id, department_id, device_id,
                   request_type, quantity, status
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

        # Check Request Status
        if existing_request["status"] != "APPROVED":
            return jsonify({
                "error": "Only approved requests can be completed"
            }), 409

        # Check Request Type
        if existing_request["request_type"] != "FAULT_REPORT":
            return jsonify({
                "error": "Invalid request type for this action"
            }), 400

        # Validate Completion Signature
        signature_error = verify_completion_signature(
            cursor,
            request_id,
            existing_request["request_type"],
            existing_request["department_id"]
        )

        if signature_error:
            return jsonify({
                "error": signature_error
            }), 400
        
        # Get Request Information
        device_id = existing_request["device_id"]
        department_id = existing_request["department_id"]
        quantity = existing_request["quantity"]

        # Lock Device Record
        cursor.execute(
            """
            SELECT id
            FROM devices
            WHERE id = %s
            FOR UPDATE
            """,
            (device_id,)
        )

        if not cursor.fetchone():
            return jsonify({"error": "Device not found"}), 404

        # Recheck Department Balance
        department_balance = get_department_balance(
            cursor,
            device_id,
            department_id
        )

        if department_balance < quantity:
            return jsonify({
                "error": "Insufficient department device balance"
            }), 409

        # Handle Fault Completion Action
        if action == "WRITE_OFF":

            # Record Write-Off Movement
            cursor.execute(
                """
                INSERT INTO movements
                (device_id, department_id, request_id,
                 created_by, movement_type, quantity)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    device_id,
                    department_id,
                    request_id,
                    user_id,
                    "WRITE_OFF",
                    quantity
                )
            )

            notes = "Faulty devices written off"

        else:
            notes = "Devices repaired and returned to department"

        # Complete the Request
        cursor.execute(
            """
            UPDATE requests
            SET status = %s
            WHERE id = %s
            """,
            ("COMPLETED", request_id)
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
                "APPROVED",
                "COMPLETED",
                notes
            )
        )

        # Calculate Updated Balances
        store_balance = get_store_balance(cursor, device_id)

        department_balance = get_department_balance(
            cursor,
            device_id,
            department_id
        )

        # Save All Changes
        conn.commit()

        return jsonify({
            "message": "Fault report completed successfully",
            "request_id": request_id,
            "status": "COMPLETED",
            "action": action,
            "store_balance": store_balance,
            "department_balance": department_balance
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

# Complete Handback Request
@it_officer_bp.route("/requests/<int:request_id>/complete-handback",
                     methods=["PUT"])
@role_required("IT_OFFICER")
def complete_handback_request(request_id):

    # Get Current IT Officer
    user_id = session["user_id"]

    conn = None
    cursor = None

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Start Transaction
        conn.start_transaction(isolation_level="READ COMMITTED")

        # Lock and Get Request Information
        cursor.execute(
            """
            SELECT id, department_id, device_id,
                   request_type, quantity, status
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

        # Check Request Status
        if existing_request["status"] != "APPROVED":
            return jsonify({
                "error": "Only approved requests can be completed"
            }), 409

        # Check Request Type
        if existing_request["request_type"] != "HANDBACK":
            return jsonify({
                "error": "Invalid request type for this action"
            }), 400

        # Validate Completion Signature
        signature_error = verify_completion_signature(
            cursor,
            request_id,
            existing_request["request_type"],
            existing_request["department_id"]
        )

        if signature_error:
            return jsonify({
                "error": signature_error
            }), 400
        
        # Get Request Information
        device_id = existing_request["device_id"]
        department_id = existing_request["department_id"]
        quantity = existing_request["quantity"]

        # Lock Device Record
        cursor.execute(
            """
            SELECT id
            FROM devices
            WHERE id = %s
            FOR UPDATE
            """,
            (device_id,)
        )

        if not cursor.fetchone():
            return jsonify({"error": "Device not found"}), 404

        # Recheck Department Balance
        department_balance = get_department_balance(
            cursor,
            device_id,
            department_id
        )

        if department_balance < quantity:
            return jsonify({
                "error": "Insufficient department device balance"
            }), 409

        # Record Handback Movement
        cursor.execute(
            """
            INSERT INTO movements
            (device_id, department_id, request_id,
             created_by, movement_type, quantity)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                device_id,
                department_id,
                request_id,
                user_id,
                "HANDBACK",
                quantity
            )
        )

        # Complete the Request
        cursor.execute(
            """
            UPDATE requests
            SET status = %s
            WHERE id = %s
            """,
            ("COMPLETED", request_id)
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
                "APPROVED",
                "COMPLETED",
                "Devices returned to IT store"
            )
        )

        # Calculate Updated Balances
        store_balance = get_store_balance(cursor, device_id)

        department_balance = get_department_balance(
            cursor,
            device_id,
            department_id
        )

        # Save All Changes
        conn.commit()

        return jsonify({
            "message": "Handback request completed successfully",
            "request_id": request_id,
            "status": "COMPLETED",
            "store_balance": store_balance,
            "department_balance": department_balance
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