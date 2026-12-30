# Import Required Modules
from getpass import getpass
from werkzeug.security import generate_password_hash
from db import get_db_connection
from mysql.connector import Error

# Get Account Information
full_name = "IT Officer"
email = "it@example.com"
password = getpass("Enter IT Officer password: ")

if len(password) < 8:
    print("Password must be at least 8 characters.")
    raise SystemExit(1)

conn = None
cursor = None

try:
    # Connect to the Database
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Check Existing Account
    cursor.execute(
        "SELECT id FROM users WHERE email = %s",
        (email,)
    )

    if cursor.fetchone():
        print("Account already exists.")

    else:
        # Get IT Officer Role
        cursor.execute(
            "SELECT id FROM roles WHERE name = %s",
            ("IT_OFFICER",)
        )

        role = cursor.fetchone()

        if not role:
            print("IT Officer role not found.")

        else:
            # Hash Password
            password_hash = generate_password_hash(password)

            # Create IT Officer Account
            cursor.execute(
                """
                INSERT INTO users
                (full_name, email, password_hash, role_id, department_id)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (full_name, email, password_hash, role["id"], None)
            )

            conn.commit()

            print("IT Officer account created successfully!")

except Error:
    if conn:
        conn.rollback()

    print("Database error.")

finally:
    if cursor:
        cursor.close()

    if conn:
        conn.close()