# db_layer.py
import sqlite3
from typing import List, Dict, Optional

DB_PATH = "database.db"

def ensure_schema(db_path: str = DB_PATH):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    
    # Enable foreign key support
    cur.execute("PRAGMA foreign_keys = ON")
    
    # Get the current table info
    cur.execute("PRAGMA table_info(logs_cache)")
    columns = [column[1] for column in cur.fetchall()]
    
    # Create logs_cache table with all required columns
    cur.execute("""
    CREATE TABLE IF NOT EXISTS logs_cache (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        hash TEXT UNIQUE,
        redacted_log TEXT,
        ai_result TEXT,
        severity TEXT,
        category TEXT,
        original_filename TEXT,
        original_path TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Add created_at column if it doesn't exist
    if 'created_at' not in columns:
        try:
            cur.execute("""
            ALTER TABLE logs_cache 
            ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            """)
            print("Added created_at column to logs_cache table")
        except sqlite3.OperationalError as e:
            print(f"Error adding created_at column: {e}")
    
    # Create an index on the hash column for better performance
    cur.execute("""
    CREATE INDEX IF NOT EXISTS idx_logs_cache_hash 
    ON logs_cache (hash)
    """)
    
    # Create an index on created_at for faster sorting
    if 'created_at' in columns:
        cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_logs_cache_created_at 
        ON logs_cache (created_at)
        """)
    
    conn.commit()
    conn.close()
def insert_cache(hash_value: str, redacted_log: str, ai_result: str,
                 severity: str = None, category: str = None,
                 original_filename: str = None, original_path: str = None,
                 db_path: str = DB_PATH):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("""
        INSERT OR IGNORE INTO logs_cache
        (hash, redacted_log, ai_result, severity, category, original_filename, original_path)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (hash_value, redacted_log, ai_result, severity, category, original_filename, original_path))
    conn.commit()
    conn.close()

def update_cache_ai_result(hash_value: str, ai_result: str, severity: str = None, category: str = None, db_path: str = DB_PATH):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("""
        UPDATE logs_cache SET ai_result = ?, severity = ?, category = ?
        WHERE hash = ?
    """, (ai_result, severity, category, hash_value))
    conn.commit()
    conn.close()

def fetch_all_entries(db_path: str = DB_PATH) -> List[Dict]:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    
    # Check if created_at column exists
    cur.execute("PRAGMA table_info(logs_cache)")
    columns = [column[1] for column in cur.fetchall()]
    has_created_at = 'created_at' in columns
    
    # Always select all columns to ensure we get all data
    query = """
        SELECT id, hash, redacted_log, ai_result, severity, category, 
               original_filename, original_path
    """
    
    # Add created_at to the query if it exists
    if has_created_at:
        query = query + ", created_at"
    else:
        query = query + ", NULL as created_at"
    
    # Complete the query
    query = query + " FROM logs_cache ORDER BY id DESC"
    
    try:
        cur.execute(query)
        rows = cur.fetchall()
        
        entries = []
        for row in rows:
            entry = {
                "id": row[0],
                "hash": row[1],
                "redacted_log": row[2],  # This was missing before
                "ai_result": row[3],     # This was missing before
                "severity": row[4],
                "category": row[5],
                "original_filename": row[6],
                "original_path": row[7],
                "created_at": row[8] if len(row) > 8 else None
            }
            entries.append(entry)
            
        return entries
        
    except Exception as e:
        print(f"Error fetching entries: {e}")
        return []
    finally:
        conn.close()

def fetch_entry_by_id(entry_id: int, db_path: str = DB_PATH) -> Optional[Dict]:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    try:
        # Always select all columns
        query = """
            SELECT id, hash, redacted_log, ai_result, severity, category, 
                   original_filename, original_path
        """
        
        # Check if created_at exists
        cur.execute("PRAGMA table_info(logs_cache)")
        columns = [column[1] for column in cur.fetchall()]
        
        if 'created_at' in columns:
            query += ", created_at FROM logs_cache WHERE id = ?"
        else:
            query += ", NULL as created_at FROM logs_cache WHERE id = ?"
        
        cur.execute(query, (entry_id,))
        row = cur.fetchone()
        
        if not row:
            return None
            
        return {
            "id": row[0],
            "hash": row[1],
            "redacted_log": row[2],
            "ai_result": row[3],
            "severity": row[4],
            "category": row[5],
            "original_filename": row[6],
            "original_path": row[7],
            "created_at": row[8] if len(row) > 8 else None
        }
        
    except Exception as e:
        print(f"Error fetching entry {entry_id}: {e}")
        return None
    finally:
        conn.close()
def migrate_database(db_path: str = DB_PATH):
    """Migrate the database schema if needed"""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    
    try:
        # Check if created_at column exists
        cur.execute("PRAGMA table_info(logs_cache)")
        columns = [column[1] for column in cur.fetchall()]
        
        if 'created_at' not in columns:
            print("Adding created_at column to logs_cache table...")
            cur.execute("""
            ALTER TABLE logs_cache 
            ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            """)
            print("Migration completed successfully.")
        
        conn.commit()
    except Exception as e:
        print(f"Error during migration: {e}")
        conn.rollback()
    finally:
        conn.close()

# Run the migration when this module is imported
migrate_database()