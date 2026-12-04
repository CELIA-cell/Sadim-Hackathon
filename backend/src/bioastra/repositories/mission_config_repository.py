
from bioastra.database.connection import get_connection


# =====================================================
# Countermeasures
# =====================================================

def get_all_countermeasures():

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT
                action_id,
                name,
                indication,
                required_resource,
                units_per_use
            FROM countermeasures
            ORDER BY action_id
        """).fetchall()

        return [dict(row) for row in rows]


def get_countermeasure_by_id(action_id):

    with get_connection() as connection:

        row = connection.execute("""
            SELECT
                action_id,
                name,
                indication,
                required_resource,
                units_per_use
            FROM countermeasures
            WHERE action_id = ?
        """, (action_id,)).fetchone()

        return dict(row) if row else None


# =====================================================
# DTN communication profiles
# =====================================================

def get_all_dtn_link_profiles():

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT
                profile_id,
                label,
                one_way_light_time_sec,
                bandwidth_kbps
            FROM dtn_link_profiles
            ORDER BY profile_id
        """).fetchall()

        return [dict(row) for row in rows]


def get_dtn_link_profile_by_id(profile_id):

    with get_connection() as connection:

        row = connection.execute("""
            SELECT
                profile_id,
                label,
                one_way_light_time_sec,
                bandwidth_kbps
            FROM dtn_link_profiles
            WHERE profile_id = ?
        """, (profile_id,)).fetchone()

        return dict(row) if row else None
