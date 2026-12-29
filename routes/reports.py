# Import Required Components
from flask import Blueprint, jsonify
from mysql.connector import Error
from db import get_db_connection
from utils import role_required


# Create Reports Blueprint
reports_bp = Blueprint(
    "reports",
    __name__,
    url_prefix="/api/reports"
)

# Get Requests Summary Report
@reports_bp.route("/requests", methods=["GET"])
@role_required("IT_OFFICER")
def get_requests_report():

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Count Requests by Type and Status
        cursor.execute("""
            SELECT
                request_type,
                status,
                COUNT(*) AS total_requests
            FROM requests
            GROUP BY request_type, status
            ORDER BY request_type, status
        """)

        report = cursor.fetchall()

        return jsonify({"report": report}), 200

    except Error:
        return jsonify({"error": "Database error"}), 500

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()

# Get Devices by Department Report
@reports_bp.route("/devices", methods=["GET"])
@role_required("IT_OFFICER")
def get_devices_report():

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Calculate Device Balances by Department
        cursor.execute("""
            SELECT
                departments.id AS department_id,
                departments.name AS department_name,
                devices.id AS device_id,
                devices.model,
                devices.category,
                SUM(
                    CASE
                        WHEN movements.movement_type = 'ISSUE'
                            THEN movements.quantity
                        WHEN movements.movement_type IN ('HANDBACK', 'WRITE_OFF')
                            THEN -movements.quantity
                        ELSE 0
                    END
                ) AS quantity
            FROM movements
            JOIN departments
                ON movements.department_id = departments.id
            JOIN devices
                ON movements.device_id = devices.id
            GROUP BY
                departments.id,
                departments.name,
                devices.id,
                devices.model,
                devices.category
            HAVING quantity > 0
            ORDER BY departments.name, devices.model
        """)

        report = cursor.fetchall()

        return jsonify({"report": report}), 200

    except Error:
        return jsonify({"error": "Database error"}), 500

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()      

# Get Fault Reports by Department
@reports_bp.route("/faults", methods=["GET"])
@role_required("IT_OFFICER")
def get_faults_report():

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Count Fault Reports for Each Department
        cursor.execute("""
            SELECT
                departments.id AS department_id,
                departments.name AS department_name,
                COUNT(requests.id) AS total_faults
            FROM departments
            LEFT JOIN requests
                ON departments.id = requests.department_id
                AND requests.request_type = 'FAULT_REPORT'
            GROUP BY
                departments.id,
                departments.name
            ORDER BY total_faults DESC, departments.name
        """)

        report = cursor.fetchall()

        return jsonify({"report": report}), 200

    except Error:
        return jsonify({"error": "Database error"}), 500

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()                  