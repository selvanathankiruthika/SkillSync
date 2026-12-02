
import sqlite3
from werkzeug.security import generate_password_hash
from database import DATABASE

username = input("Enter Admin Username: ")
new_password = input("Enter New Admin Password: ")

connection = sqlite3.connect(DATABASE)

password_hash = generate_password_hash(new_password)

connection.execute(
    "UPDATE admins SET password_hash = ? WHERE username = ?",
    (password_hash, username)
)

connection.commit()

if connection.total_changes > 0:
    print("Admin password updated successfully!")
else:
    print("Admin username not found!")

connection.close()
