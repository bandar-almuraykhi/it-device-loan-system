# Import Database Connection
from db import get_db_connection

# Calculate Store Balance
def get_store_balance(cursor, device_id):

    cursor.execute(
        """
        SELECT COALESCE(SUM(
            CASE
                WHEN movement_type = 'RECEIPT' THEN quantity
                WHEN movement_type = 'HANDBACK' THEN quantity
                WHEN movement_type = 'ISSUE' THEN -quantity
                ELSE 0
            END
        ), 0) AS balance
        FROM movements
        WHERE device_id = %s
        """,
        (device_id,)
    )

    result = cursor.fetchone()

    return int(result["balance"])

# Calculate Department Balance
def get_department_balance(cursor, device_id, department_id):

    cursor.execute(
        """
        SELECT COALESCE(SUM(
            CASE
                WHEN movement_type = 'ISSUE' THEN quantity
                WHEN movement_type = 'HANDBACK' THEN -quantity
                WHEN movement_type = 'WRITE_OFF' THEN -quantity
                ELSE 0
            END
        ), 0) AS balance
        FROM movements
        WHERE device_id = %s AND department_id = %s
        """,
        (device_id, department_id)
    )

    result = cursor.fetchone()

    return int(result["balance"])