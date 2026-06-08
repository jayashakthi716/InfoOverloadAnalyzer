import sqlite3

conn = sqlite3.connect("database.db")
cur = conn.cursor()

# Users Table
cur.execute("""
CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL,
    email TEXT UNIQUE,
    password TEXT NOT NULL
)
""")

# Activities Table
cur.execute("""
CREATE TABLE IF NOT EXISTS activities(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    title TEXT,
    category TEXT,
    duration INTEGER,
    activity_date TEXT,
    platform TEXT
)
""")

# Goals Table
cur.execute("""
CREATE TABLE IF NOT EXISTS goals(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    learning_goal INTEGER
)
""")

conn.commit()
conn.close()

print("Database Created Successfully")