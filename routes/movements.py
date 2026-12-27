# Import Required Modules
from flask import Blueprint, request, jsonify, session
from mysql.connector import Error
from db import get_db_connection
from utils import role_required, login_required
from stock import get_store_balance, get_department_balance

# Create Movements Blueprint
movements_bp = Blueprint(
    "movements",
    __name__,
    url_prefix="/api/movements"
)

# Record Stock Receipt
@movements_bp.route("/receipt", methods=["POST"])
@role_required("IT_OFFICER")
def create_receipt():

    # Get Request Data
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON data"}), 400

    # Get Receipt Information
    device_id = data.get("device_id")
    quantity = data.get("quantity")

    # Validate Device ID
    if type(device_id) is not int or device_id <= 0:
        return jsonify({"error": "Invalid device ID"}), 400

    # Validate Quantity
    if type(quantity) is not int or quantity <= 0:
        return jsonify({"error": "Quantity must be a positive integer"}), 400

    # Validate MySQL Integer Range
    if device_id > 2147483647 or quantity > 2147483647:
        return jsonify({"error": "Input exceeds maximum value"}), 400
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
            FOR UPDATE
            """,
            (device_id,)
        )

        device = cursor.fetchone()

        if not device:
            return jsonify({"error": "Device not found"}), 404

        # Check Device Status
        if not device["is_active"]:
            return jsonify({"error": "Device is inactive"}), 409

        # Record Receipt Movement
        cursor.execute(
            """
            INSERT INTO movements
            (device_id, created_by, movement_type, quantity)
            VALUES (%s, %s, %s, %s)
            """,
            (
                device_id,
                session["user_id"],
                "RECEIPT",
                quantity
            )
        )

        movement_id = cursor.lastrowid

        # Calculate Updated Store Balance
        balance = get_store_balance(cursor, device_id)

        # Save Changes
        conn.commit()

        return jsonify({
            "message": "Stock receipt recorded successfully",
            "movement_id": movement_id,
            "device_id": device_id,
            "quantity": quantity,
            "store_balance": balance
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

# Get Store Inventory
@movements_bp.route("/store", methods=["GET"])
@role_required("IT_OFFICER")
def get_store_inventory():

    conn = None
    cursor = None

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Get All Devices
        cursor.execute(
            """
            SELECT id, model, category,
                   minimum_spare_level, is_active
            FROM devices
            ORDER BY id
            """
        )

        devices = cursor.fetchall()

        # Calculate Balance for Each Device
        for device in devices:

            balance = get_store_balance(cursor, device["id"])

            device["store_balance"] = balance

            # Check Low Stock
            device["low_stock"] = (
                balance < device["minimum_spare_level"]
            )

        return jsonify({"devices": devices}), 200

    except Error:
        return jsonify({"error": "Database error"}), 500

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()      

# Get Department Devices
@movements_bp.route("/department", methods=["GET"])
@role_required("DEPARTMENT_USER")
def get_department_devices():

    # Get Current User Department
    department_id = session["department_id"]

    conn = None
    cursor = None

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Get Devices
        cursor.execute(
            """
            SELECT id, model, category, is_active
            FROM devices
            ORDER BY id
            """
        )

        devices = cursor.fetchall()

        department_devices = []

        # Calculate Department Balance for Each Device
        for device in devices:

            balance = get_department_balance(
                cursor,
                device["id"],
                department_id
            )

            # Include Devices Held by the Department
            if balance > 0:
                device["quantity"] = balance
                department_devices.append(device)

        return jsonify({
            "department_id": department_id,
            "devices": department_devices
        }), 200

    except Error:
        return jsonify({"error": "Database error"}), 500

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()                  