import sqlite3

DB_PATH = "database.db"

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# Add columns if missing
columns_to_add = [
    ("redacted_log", "TEXT"),
    ("severity", "TEXT"),
    ("category", "TEXT"),
    ("original_filename", "TEXT"),
    ("original_path", "TEXT"),
    ("created_at", "TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
]

for col, col_type in columns_to_add:
    try:
        cur.execute(f"ALTER TABLE logs_cache ADD COLUMN {col} {col_type}")
        print(f"Added column: {col}")
    except sqlite3.OperationalError:
        print(f"Column already exists: {col}")

conn.commit()
conn.close()

print("Migration completed.")
