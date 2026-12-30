# Import Required Modules
from flask import Blueprint, request, jsonify, session
from mysql.connector import Error
from db import get_db_connection
from utils import role_required, login_required

# Create Devices Blueprint
devices_bp = Blueprint("devices", __name__, url_prefix="/api/devices")

# Create a New Device
@devices_bp.route("", methods=["POST"])
@role_required("IT_OFFICER")
def create_device():

    # Get Request Data
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON data"}), 400

    # Get Device Information
    model = data.get("model")
    category = data.get("category")
    minimum_spare_level = data.get("minimum_spare_level")
    opening_quantity = data.get("opening_quantity")

    # Validate Model
    if not isinstance(model, str) or not model.strip():
        return jsonify({"error": "Device model is required"}), 400

    # Validate Category
    if not isinstance(category, str) or not category.strip():
        return jsonify({"error": "Device category is required"}), 400

    # Normalize Text Fields
    model = model.strip()
    category = category.strip()

    # Validate Field Lengths
    if len(model) > 150 or len(category) > 100:
        return jsonify({"error": "Input exceeds maximum length"}), 400

    # Validate Minimum Spare Level
    if type(minimum_spare_level) is not int or minimum_spare_level < 0:
        return jsonify({"error": "Invalid minimum spare level"}), 400

    # Validate Opening Quantity
    if type(opening_quantity) is not int or opening_quantity <= 0:
        return jsonify({"error": "Opening quantity must be a positive integer"}), 400
        # Validate MySQL Integer Range
    if minimum_spare_level > 2147483647 or opening_quantity > 2147483647:
        return jsonify({"error": "Quantity exceeds maximum value"}), 400

    # Initialize Database Variables
    conn = None
    cursor = None

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor()

        # Start Transaction
        conn.start_transaction()

        # Insert New Device
        cursor.execute(
            """
            INSERT INTO devices
            (model, category, minimum_spare_level)
            VALUES (%s, %s, %s)
            """,
            (model, category, minimum_spare_level)
        )

        # Get New Device ID
        device_id = cursor.lastrowid

        # Record Opening Quantity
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
                opening_quantity
            )
        )

        # Save Both Operations
        conn.commit()

        return jsonify({
            "message": "Device created successfully",
            "device_id": device_id,
            "opening_quantity": opening_quantity
        }), 201

    except Error:
        # Roll Back Changes
        if conn:
            conn.rollback()

        return jsonify({"error": "Database error"}), 500

    finally:
        # Close Database Resources
        if cursor:
            cursor.close()

        if conn:
            conn.close()

# Get All Devices
@devices_bp.route("", methods=["GET"])
@login_required
def get_devices():

    conn = None
    cursor = None

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Get Devices Based on User Role
        if session["role"] == "IT_OFFICER":

            cursor.execute(
                """
                SELECT id, model, category,
                       minimum_spare_level, is_active
                FROM devices
                ORDER BY id
                """
            )

        else:

            cursor.execute(
                """
                SELECT id, model, category
                FROM devices
                WHERE is_active = TRUE
                ORDER BY id
                """
            )

        # Retrieve Devices
        devices = cursor.fetchall()

        return jsonify({"devices": devices}), 200

    except Error:
        return jsonify({"error": "Database error"}), 500

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()       

# Get Device Details
@devices_bp.route("/<int:device_id>", methods=["GET"])
@login_required
def get_device(device_id):

    conn = None
    cursor = None

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Get Device Based on User Role
        if session["role"] == "IT_OFFICER":

            cursor.execute(
                """
                SELECT id, model, category,
                       minimum_spare_level, is_active
                FROM devices
                WHERE id = %s
                """,
                (device_id,)
            )

        else:

            cursor.execute(
                """
                SELECT id, model, category
                FROM devices
                WHERE id = %s AND is_active = TRUE
                """,
                (device_id,)
            )

        # Retrieve Device
        device = cursor.fetchone()

        # Check Device Availability
        if not device:
            return jsonify({"error": "Device not found"}), 404

        return jsonify({"device": device}), 200

    except Error:
        return jsonify({"error": "Database error"}), 500

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()                 


# Update Device Information
@devices_bp.route("/<int:device_id>", methods=["PUT"])
@role_required("IT_OFFICER")
def update_device(device_id):

    # Get Request Data
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON data"}), 400

    # Get Updated Device Information
    model = data.get("model")
    category = data.get("category")
    minimum_spare_level = data.get("minimum_spare_level")

    # Validate Model
    if not isinstance(model, str) or not model.strip():
        return jsonify({"error": "Device model is required"}), 400

    # Validate Category
    if not isinstance(category, str) or not category.strip():
        return jsonify({"error": "Device category is required"}), 400

    # Normalize Text Fields
    model = model.strip()
    category = category.strip()

    # Validate Field Lengths
    if len(model) > 150 or len(category) > 100:
        return jsonify({"error": "Input exceeds maximum length"}), 400

    # Validate Minimum Spare Level
    if type(minimum_spare_level) is not int:
        return jsonify({"error": "Invalid minimum spare level"}), 400

    if minimum_spare_level < 0 or minimum_spare_level > 2147483647:
        return jsonify({"error": "Invalid minimum spare level"}), 400
        # Initialize Database Variables
    conn = None
    cursor = None

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Check if Device Exists
        cursor.execute(
            "SELECT id FROM devices WHERE id = %s FOR UPDATE",
            (device_id,)
        )

        device = cursor.fetchone()

        if not device:
            return jsonify({"error": "Device not found"}), 404

        # Update Device Information
        cursor.execute(
            """
            UPDATE devices
            SET model = %s,
                category = %s,
                minimum_spare_level = %s
            WHERE id = %s
            """,
            (
                model,
                category,
                minimum_spare_level,
                device_id
            )
        )

        # Save Changes
        conn.commit()

        return jsonify({
            "message": "Device updated successfully",
            "device_id": device_id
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

# Deactivate Device
@devices_bp.route("/<int:device_id>", methods=["DELETE"])
@role_required("IT_OFFICER")
def deactivate_device(device_id):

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
            return jsonify({"error": "Device is already inactive"}), 409

        # Deactivate Device
        cursor.execute(
            """
            UPDATE devices
            SET is_active = FALSE
            WHERE id = %s
            """,
            (device_id,)
        )

        # Save Changes
        conn.commit()

        return jsonify({
            "message": "Device deactivated successfully",
            "device_id": device_id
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