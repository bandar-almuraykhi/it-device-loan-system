# Import Required Modules
import os
import base64
import binascii
import hashlib
import uuid
from io import BytesIO

from PIL import Image, UnidentifiedImageError
from flask import Blueprint, request, jsonify, session, send_file
from mysql.connector import Error
from db import get_db_connection
from utils import login_required

# Create Signature Blueprint
signatures_bp = Blueprint(
    "signatures",
    __name__,
    url_prefix="/api/signatures"
)

# Configure Signature Storage
SIGNATURE_FOLDER = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "uploads",
    "signatures"
)

# Set Maximum Signature File Size
MAX_SIGNATURE_SIZE = 300 * 1024

# Create Signature Storage Folder
os.makedirs(SIGNATURE_FOLDER, exist_ok=True)

# Validate Signature Image
def validate_signature_image(signature_data):

    # Validate Data Type and PNG Prefix
    prefix = "data:image/png;base64,"

    if not isinstance(signature_data, str):
        raise ValueError("Signature is required")

    if not signature_data.startswith(prefix):
        raise ValueError("Only PNG signatures are allowed")

    # Extract Base64 Data
    encoded_data = signature_data[len(prefix):]

    if len(encoded_data) > 4 * ((MAX_SIGNATURE_SIZE + 2) // 3):
        raise ValueError("Signature exceeds 300 KB")

    # Decode Signature Data
    try:
        image_data = base64.b64decode(
            encoded_data,
            validate=True
        )

    except (binascii.Error, ValueError):
        raise ValueError("Invalid signature data")

    # Validate File Size
    if not image_data:
        raise ValueError("Signature is empty")

    if len(image_data) > MAX_SIGNATURE_SIZE:
        raise ValueError("Signature exceeds 300 KB")

    # Validate Image Content
    try:
        with Image.open(BytesIO(image_data)) as image:

            if image.format != "PNG":
                raise ValueError("Only PNG signatures are allowed")

            # Validate Image Dimensions
            if image.width > 2000 or image.height > 2000:
                raise ValueError("Signature dimensions are too large")

            # Convert Image to RGBA
            image = image.convert("RGBA")

            # Create White Background
            background = Image.new(
                "RGBA",
                image.size,
                "white"
            )

            background.alpha_composite(image)

            # Check for Visible Signature
            grayscale = background.convert("L")

            minimum, maximum = grayscale.getextrema()

            if minimum == maximum:
                raise ValueError("Signature canvas is empty")

    except (UnidentifiedImageError, OSError,
            Image.DecompressionBombError):
        raise ValueError("Invalid PNG image")

    return image_data

# Save Request Signature
@signatures_bp.route("/<int:request_id>", methods=["POST"])
@login_required
def save_signature(request_id):

    # Get Current User Information
    user_id = session["user_id"]
    role = session["role"]
    department_id = session["department_id"]

    # Get Request Data
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON data"}), 400

    signature_data = data.get("signature")

    conn = None
    cursor = None
    file_path = None
    saved = False

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Lock and Get Request Information
        cursor.execute(
            """
            SELECT id, department_id, request_type, status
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

        # Check Department Access
        if role == "DEPARTMENT_USER":
            if existing_request["department_id"] != department_id:
                return jsonify({"error": "Forbidden"}), 403

        # Validate Signer Role
        request_type = existing_request["request_type"]

        if request_type in ["NEW_DEVICE", "FAULT_REPORT"]:
            if role != "DEPARTMENT_USER":
                return jsonify({
                    "error": "Department signature is required"
                }), 403

        elif request_type == "HANDBACK":
            if role != "IT_OFFICER":
                return jsonify({
                    "error": "IT officer signature is required"
                }), 403

        # Check Request Status
        if existing_request["status"] != "APPROVED":
            return jsonify({
                "error": "Only approved requests can be signed"
            }), 409

        # Check for Existing Signature
        cursor.execute(
            """
            SELECT id
            FROM signatures
            WHERE request_id = %s
            """,
            (request_id,)
        )

        if cursor.fetchone():
            return jsonify({
                "error": "Request already has a signature"
            }), 409

        # Validate Signature Image
        try:
            image_data = validate_signature_image(signature_data)

        except ValueError as error:
            return jsonify({"error": str(error)}), 400

        # Generate Unique File Name
        file_name = f"{uuid.uuid4().hex}.png"

        file_path = os.path.join(
            SIGNATURE_FOLDER,
            file_name
        )

        # Calculate File Size and Checksum
        file_size = len(image_data)

        checksum = hashlib.sha256(image_data).hexdigest()

        # Save Signature Image
        with open(file_path, "xb") as file:
            file.write(image_data)

        # Save Signature Metadata
        cursor.execute(
            """
            INSERT INTO signatures
            (request_id, signed_by, file_path,
             file_size, checksum)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                request_id,
                user_id,
                file_name,
                file_size,
                checksum
            )
        )

        signature_id = cursor.lastrowid

        # Save Database Changes
        conn.commit()
        saved = True

        return jsonify({
            "message": "Signature saved successfully",
            "signature_id": signature_id,
            "request_id": request_id,
            "file_size": file_size,
            "checksum": checksum
        }), 201

    except (Error, OSError):
        if conn:
            conn.rollback()

        return jsonify({
            "error": "Unable to save signature"
        }), 500

    finally:
        # Remove File if Saving Failed
        if not saved and file_path and os.path.isfile(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass

        if cursor:
            cursor.close()

        if conn:
            conn.close()

# Retrieve Request Signature
@signatures_bp.route("/<int:request_id>", methods=["GET"])
@login_required
def get_signature(request_id):

    # Get Current User Information
    role = session["role"]
    department_id = session["department_id"]

    conn = None
    cursor = None

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Get Request Information
        cursor.execute(
            """
            SELECT id, department_id
            FROM requests
            WHERE id = %s
            """,
            (request_id,)
        )

        existing_request = cursor.fetchone()

        # Check if Request Exists
        if not existing_request:
            return jsonify({"error": "Request not found"}), 404

        # Validate Access Permissions
        if role == "DEPARTMENT_USER":
            if existing_request["department_id"] != department_id:
                return jsonify({"error": "Forbidden"}), 403

        elif role != "IT_OFFICER":
            return jsonify({"error": "Forbidden"}), 403

        # Get Signature Information
        cursor.execute(
            """
            SELECT file_path, file_size, checksum
            FROM signatures
            WHERE request_id = %s
            """,
            (request_id,)
        )

        signature = cursor.fetchone()

        # Check if Signature Exists
        if not signature:
            return jsonify({"error": "Signature not found"}), 404

        # Build Signature File Path
        file_path = os.path.join(
            SIGNATURE_FOLDER,
            os.path.basename(signature["file_path"])
        )

        # Check if Signature File Exists
        if not os.path.isfile(file_path):
            return jsonify({
                "error": "Signature file not found"
            }), 404

        # Read Signature File
        with open(file_path, "rb") as file:
            image_data = file.read(MAX_SIGNATURE_SIZE + 1)

        # Verify File Size and Checksum
        checksum = hashlib.sha256(image_data).hexdigest()

        if (
            len(image_data) > MAX_SIGNATURE_SIZE
            or len(image_data) != signature["file_size"]
            or checksum != signature["checksum"]
        ):
            return jsonify({
                "error": "Signature integrity check failed"
            }), 409

        # Return Signature Image
        return send_file(
            BytesIO(image_data),
            mimetype="image/png",
            max_age=0
        )

    except (Error, OSError):
        return jsonify({
            "error": "Unable to retrieve signature"
        }), 500

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()      

# Validate Signature Before Request Completion
def verify_completion_signature(cursor, request_id,
                                request_type, department_id):

    # Get Signature and Signer Information
    cursor.execute(
        """
        SELECT signatures.file_path,
               signatures.file_size,
               signatures.checksum,
               users.department_id,
               roles.name AS role
        FROM signatures
        INNER JOIN users
            ON signatures.signed_by = users.id
        INNER JOIN roles
            ON users.role_id = roles.id
        WHERE signatures.request_id = %s
        """,
        (request_id,)
    )

    signature = cursor.fetchone()

    # Check if Signature Exists
    if not signature:
        return "Signature is required to complete the request"

    # Validate Department Signer
    if request_type in ["NEW_DEVICE", "FAULT_REPORT"]:

        if (
            signature["role"] != "DEPARTMENT_USER"
            or signature["department_id"] != department_id
        ):
            return "Invalid department signature"

    # Validate IT Officer Signer
    elif request_type == "HANDBACK":

        if signature["role"] != "IT_OFFICER":
            return "Invalid IT officer signature"

    # Build Signature File Path
    file_path = os.path.join(
        SIGNATURE_FOLDER,
        os.path.basename(signature["file_path"])
    )

    # Verify Signature File
    try:
        with open(file_path, "rb") as file:
            image_data = file.read(MAX_SIGNATURE_SIZE + 1)

    except OSError:
        return "Signature file not found"

    # Verify File Size and Checksum
    if (
        len(image_data) > MAX_SIGNATURE_SIZE
        or len(image_data) != signature["file_size"]
        or hashlib.sha256(image_data).hexdigest()
        != signature["checksum"]
    ):
        return "Signature integrity check failed"

    return None    

# Prevent Signature Modification and Deletion
@signatures_bp.route("/<int:request_id>", methods=["PUT", "PATCH", "DELETE"])
@login_required
def prevent_signature_changes(request_id):

    role = session["role"]
    department_id = session["department_id"]

    conn = None
    cursor = None

    try:
        # Connect to the Database
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Get Request Information
        cursor.execute(
            """
            SELECT id, department_id
            FROM requests
            WHERE id = %s
            """,
            (request_id,)
        )

        existing_request = cursor.fetchone()

        # Check if Request Exists
        if not existing_request:
            return jsonify({"error": "Request not found"}), 404

        # Validate Access Permissions
        if role == "DEPARTMENT_USER":
            if existing_request["department_id"] != department_id:
                return jsonify({"error": "Forbidden"}), 403

        elif role != "IT_OFFICER":
            return jsonify({"error": "Forbidden"}), 403

        # Check if Signature Exists
        cursor.execute(
            """
            SELECT id
            FROM signatures
            WHERE request_id = %s
            """,
            (request_id,)
        )

        if not cursor.fetchone():
            return jsonify({"error": "Signature not found"}), 404

        # Prevent Signature Modification and Deletion
        return jsonify({
            "error": "Stored signatures cannot be modified or deleted"
        }), 409

    except Error:
        return jsonify({
            "error": "Unable to process signature request"
        }), 500

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()             