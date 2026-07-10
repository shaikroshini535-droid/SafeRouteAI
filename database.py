import sqlite3

DATABASE = "database/saferoute.db"

connection = sqlite3.connect(DATABASE)
cursor = connection.cursor()


# ---------------- USERS TABLE ---------------- #

cursor.execute("""
CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    email TEXT UNIQUE,
    password TEXT
)
""")


# ---------------- EMERGENCY CONTACTS TABLE ---------------- #

cursor.execute("""
CREATE TABLE IF NOT EXISTS emergency_contacts(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_email TEXT,
    contact_name TEXT,
    contact_phone TEXT
)
""")


# ---------------- SAFETY JOURNEYS TABLE ---------------- #

cursor.execute("""
CREATE TABLE IF NOT EXISTS safety_journeys(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_email TEXT,
    user_name TEXT,
    destination TEXT,
    expected_safe_time TEXT,
    latitude TEXT,
    longitude TEXT,
    accuracy TEXT,
    status TEXT,
    risk_level TEXT
)
""")


# ---------------- EMERGENCY ALERTS TABLE ---------------- #

cursor.execute("""
CREATE TABLE IF NOT EXISTS emergency_alerts(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_email TEXT,
    user_name TEXT,
    alert_type TEXT,
    latitude TEXT,
    longitude TEXT,
    accuracy TEXT,
    risk_level TEXT,
    status TEXT
)
""")


# ---------------- ADD ACCURACY COLUMN TO OLD DATABASE ---------------- #

try:

    cursor.execute("""
    ALTER TABLE safety_journeys
    ADD COLUMN accuracy TEXT
    """)

except sqlite3.OperationalError:

    pass


try:

    cursor.execute("""
    ALTER TABLE emergency_alerts
    ADD COLUMN accuracy TEXT
    """)

except sqlite3.OperationalError:

    pass


connection.commit()
connection.close()

print("✅ SafeRoute AI Database Updated Successfully!")