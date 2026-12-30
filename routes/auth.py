# Import Required Modules
from flask import Blueprint, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_db_connection
from mysql.connector import Error, IntegrityError

# Create Authentication Blueprint
auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

# Register a Department User
@auth_bp.route("/register", methods=["POST"])
def register():

    # Get Request Data
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON data"}), 400

    # Get User Information
    full_name = data.get("full_name")
    email = data.get("email")
    password = data.get("password")
    department_id = data.get("department_id")

    # Validate Full Name
    if not isinstance(full_name, str) or not full_name.strip():
        return jsonify({"error": "Full name is required"}), 400

    # Validate Email
    if not isinstance(email, str) or "@" not in email:
        return jsonify({"error": "Invalid email address"}), 400

    # Validate Password
    if not isinstance(password, str) or len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400

    # Validate Department
    if type(department_id) is not int or department_id <= 0:
        return jsonify({"error": "Invalid department ID"}), 400

    # Normalize User Information
    full_name = full_name.strip()
    email = email.strip().lower()

        # Validate Field Lengths
    if len(full_name) > 100 or len(email) > 150:
        return jsonify({"error": "Input exceeds maximum length"}), 400

    # Initialize Database Variables
    conn = None
    cursor = None

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Check Department
        cursor.execute(
            "SELECT id FROM departments WHERE id = %s",
            (department_id,)
        )

        if not cursor.fetchone():
            return jsonify({"error": "Department not found"}), 400

        # Check Existing Email
        cursor.execute(
            "SELECT id FROM users WHERE email = %s",
            (email,)
        )

        if cursor.fetchone():
            return jsonify({"error": "Email already exists"}), 409

        # Get Department User Role
        cursor.execute(
            "SELECT id FROM roles WHERE name = %s",
            ("DEPARTMENT_USER",)
        )

        role = cursor.fetchone()

        if not role:
            return jsonify({"error": "Role configuration error"}), 500

        # Hash Password
        password_hash = generate_password_hash(password)

        # Insert New User
        cursor.execute(
            """
            INSERT INTO users
            (full_name, email, password_hash, role_id, department_id)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                full_name,
                email,
                password_hash,
                role["id"],
                department_id
            )
        )

        conn.commit()

        return jsonify({
            "message": "User registered successfully",
            "user_id": cursor.lastrowid
        }), 201

    except IntegrityError as error:
        if conn:
            conn.rollback()

        if error.errno == 1062:
            return jsonify({"error": "Email already exists"}), 409

        return jsonify({"error": "Database constraint error"}), 400

    except Error:
        if conn:
            conn.rollback()

        return jsonify({"error": "Database error"}), 500

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()

# Login User
@auth_bp.route("/login", methods=["POST"])
def login():

    # Get Request Data
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON data"}), 400

    email = data.get("email")
    password = data.get("password")

    # Validate Input
    if not isinstance(email, str) or not email.strip():
        return jsonify({"error": "Email is required"}), 400

    if not isinstance(password, str) or not password:
        return jsonify({"error": "Password is required"}), 400

    email = email.strip().lower()

    if len(email) > 150:
        return jsonify({"error": "Invalid email address"}), 400

    conn = None
    cursor = None

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Find User and Role
        cursor.execute(
            """
            SELECT users.id, users.full_name, users.email,
                   users.password_hash, users.department_id,
                   roles.name AS role
            FROM users
            INNER JOIN roles ON users.role_id = roles.id
            WHERE users.email = %s
            """,
            (email,)
        )

        user = cursor.fetchone()

        # Verify Credentials
        if not user or not check_password_hash(
            user["password_hash"], password
        ):
            return jsonify({"error": "Invalid email or password"}), 401

        # Create User Session
        session.clear()
        session["user_id"] = user["id"]
        session["full_name"] = user["full_name"]
        session["role"] = user["role"]
        session["department_id"] = user["department_id"]

        return jsonify({
            "message": "Login successful",
            "user": {
                "id": user["id"],
                "full_name": user["full_name"],
                "email": user["email"],
                "role": user["role"],
                "department_id": user["department_id"]
            }
        }), 200

    except Error:
        return jsonify({"error": "Database error"}), 500

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()            


# Logout User
@auth_bp.route("/logout", methods=["POST"])
def logout():

    # Check User Session
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    # Clear User Session
    session.clear()

    return jsonify({"message": "Logout successful"}), 200

# Get Current User
@auth_bp.route("/me", methods=["GET"])
def get_current_user():

    # Check User Session
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    # Return Current User Information
    return jsonify({
        "user": {
            "id": session["user_id"],
            "full_name": session["full_name"],
            "role": session["role"],
            "department_id": session["department_id"]
        }
    }), 200


# Get All Departments
@auth_bp.route("/departments", methods=["GET"])
def get_departments():
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT id, name FROM departments ORDER BY id"
        )

        departments = cursor.fetchall()

        return jsonify({"departments": departments}), 200

    except Error:
        return jsonify({"error": "Database error"}), 500

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()