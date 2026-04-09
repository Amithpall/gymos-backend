"""Script to check database columns."""
import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), "gym.db")

# Connect to the database
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Check current columns for members
cursor.execute("PRAGMA table_info(members)")
columns = cursor.fetchall()
print("Current columns in members table:")
for col in columns:
    print(f"  {col[1]} ({col[2]})")

conn.close()
