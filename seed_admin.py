"""
seed_admin.py
=========================================================
Creates (or resets) the two founder/CEO admin logins.
Run this ONCE after schema.sql, from the project root:

    python seed_admin.py

Why a separate script instead of putting these accounts in
schema.sql? Passwords must be hashed with the same function
app.py uses to check them (werkzeug's generate_password_hash),
and that hashing can only happen in Python — plain SQL has no
way to produce a matching hash. Safe to re-run: it updates the
password if the account already exists instead of erroring.
=========================================================
"""

import os

from dotenv import load_dotenv
import mysql.connector
from werkzeug.security import generate_password_hash

load_dotenv()

ADMINS = [
    {
        "username": "mithilesh",
        "password": "1975",
        "full_name": "Mithilesh Mishra",
        "job_title": "Founder & Managing Director",
    },
    {
        "username": "srimanta",
        "password": "1997",
        "full_name": "Srimanta Mahata",
        "job_title": "Chief Executive Officer (CEO)",
    },
]


def main():
    conn = mysql.connector.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        user=os.environ.get("DB_USER", "root"),
        password=os.environ.get("DB_PASSWORD", ""),
        database=os.environ.get("DB_NAME", "dhanalaxmi_logistics"),
    )
    cursor = conn.cursor()

    for admin in ADMINS:
        password_hash = generate_password_hash(admin["password"])
        cursor.execute(
            """
            INSERT INTO users (username, password_hash, role, full_name, job_title)
            VALUES (%s, %s, 'admin', %s, %s)
            ON DUPLICATE KEY UPDATE
                password_hash = VALUES(password_hash),
                full_name     = VALUES(full_name),
                job_title     = VALUES(job_title),
                role          = 'admin'
            """,
            (admin["username"], password_hash, admin["full_name"], admin["job_title"]),
        )
        print(f"✅ Admin account ready: {admin['username']}")
        # Force-add any missing columns to the existing table safely


    conn.commit()
    cursor.close()
    conn.close()


if __name__ == "__main__":
    main()
