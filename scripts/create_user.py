import getpass
import sqlite3
import sys
from app.auth import create_user, ROLES

username = input("Username: ").strip()
role = input(f"Role {ROLES}: ").strip()
password = getpass.getpass("Password (min 12 characters): ")

if role not in ROLES:
    sys.exit("Invalid role")
if len(password) < 12:
    sys.exit("Password too short")

try:
    create_user(username, password, role)
    print("User created.")
except sqlite3.IntegrityError:
    sys.exit("That username already exists")