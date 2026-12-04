
from bioastra.database.connection import get_connection


def get_all_inventory():

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT
                resource_id,
                available_quantity
            FROM inventory
            ORDER BY resource_id
        """).fetchall()

        return [dict(row) for row in rows]


def get_inventory_item(resource_id):

    with get_connection() as connection:

        row = connection.execute("""
            SELECT
                resource_id,
                available_quantity
            FROM inventory
            WHERE resource_id = ?
        """, (resource_id,)).fetchone()

        return dict(row) if row else None


def consume_inventory(resource_id, quantity):

    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero.")

    with get_connection() as connection:

        cursor = connection.execute("""
            UPDATE inventory
            SET available_quantity = available_quantity - ?
            WHERE resource_id = ?
            AND available_quantity >= ?
        """, (quantity, resource_id, quantity))

        if cursor.rowcount == 0:
            return None

        row = connection.execute("""
            SELECT
                resource_id,
                available_quantity
            FROM inventory
            WHERE resource_id = ?
        """, (resource_id,)).fetchone()

        return dict(row)
