import sqlite3

con = sqlite3.connect("storage/bioastra.db")

checks = {
    "biometric_measurements": 30240,
    "cabin_measurements": 6048,
    "dtn_historical_packets": 5500,
    "crew_members": 5,
    "countermeasures": 5,
    "inventory": 4,
    "dtn_link_profiles": 3,
}

for table, expected in checks.items():
    n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    print("OK  " if n == expected else "FAIL", table, n, "(attendu", expected, ")")

orphans = con.execute("""
    SELECT COUNT(*) FROM biometric_measurements b
    LEFT JOIN cabin_measurements c ON c.timestamp_utc = b.timestamp_utc
    WHERE c.timestamp_utc IS NULL
""").fetchone()[0]
print("OK  " if orphans == 0 else "FAIL", "lignes biométrie sans contexte cabine:", orphans, "(attendu 0)")

print("inventaire:", con.execute("SELECT * FROM inventory ORDER BY resource_id").fetchall())
print("table alerts présente:", bool(con.execute(
    "SELECT name FROM sqlite_master WHERE type='table' AND name='alerts'").fetchone()))