from getpass import getpass

from sqlalchemy import text

from app.database import engine
from app.security import hash_password

name = input("Admin name: ").strip()
email = input("Admin email: ").strip().lower()
password = getpass("Admin password (hidden while typing): ")

if len(password) < 8:
    raise SystemExit("Password must be at least 8 characters.")

with engine.begin() as conn:
    exists = conn.execute(
        text("SELECT 1 FROM users WHERE email = :email"), {"email": email}
    ).first()
    if exists:
        raise SystemExit("A user with this email already exists.")

    conn.execute(
        text(
            "INSERT INTO users (name, email, password_hash, role, must_change_password) "
            "VALUES (:name, :email, :hash, 'admin', FALSE)"
        ),
        {"name": name, "email": email, "hash": hash_password(password)},
    )

print("Admin created successfully.")