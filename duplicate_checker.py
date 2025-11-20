# duplicate_checker.py
import hashlib
import sqlite3
import difflib
from typing import Optional

DB_PATH = "database.db"

class DuplicateChecker:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        # NOTE: schema creation is handled by db_layer.ensure_schema()
        # Do not create tables here to avoid schema mismatch.

    # -----------------------------------------------------
    # PHASE 4 → SHA-256 HASH FOR EXACT DUPLICATE DETECTION
    # -----------------------------------------------------
    def compute_hash(self, text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def is_exact_duplicate(self, hash_value: str) -> Optional[str]:
        """
        Return stored ai_result (string) if exact duplicate found, otherwise None.
        """
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT ai_result FROM logs_cache WHERE hash = ?", (hash_value,))
        row = cur.fetchone()
        conn.close()
        if not row:
            return None
        # row is a tuple like (ai_result,)
        return row[0]

    # -----------------------------------------------------
    # PHASE 5 → SIMILARITY MATCHING FOR SMART AI CACHING
    # -----------------------------------------------------
    def find_similar(self, new_redacted_log: str, threshold: float = 0.85) -> Optional[str]:
        """
        Compare new_redacted_log with stored redacted logs.
        If any stored log has similarity >= threshold return its ai_result (string).
        Otherwise return None.
        """
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT redacted_log, ai_result FROM logs_cache WHERE redacted_log IS NOT NULL")
        rows = cur.fetchall()
        conn.close()

        for stored_log, stored_ai in rows:
            if stored_log is None:
                continue

            similarity = difflib.SequenceMatcher(None, new_redacted_log, stored_log).ratio()
            if similarity >= threshold:
                return stored_ai  # ai_result string

        return None

    # -----------------------------------------------------
    # STORE RESULT IN CACHE AFTER AI PROCESSES NEW LOG
    # -----------------------------------------------------
    def store_result(
        self,
        hash_value: str,
        redacted_log: str,
        ai_result: str,
        severity: str = None,
        category: str = None,
        original_filename: str = None,
        original_path: str = None,
    ) -> None:
        """
        Insert a new cache row if not exists, otherwise update ai_result/severity/category.
        This approach avoids dropping columns or mismatched schemas.
        """
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()

        # Try to insert a new row (if hash unique and does not exist)
        try:
            cur.execute(
                """
                INSERT OR IGNORE INTO logs_cache
                (hash, redacted_log, ai_result, severity, category, original_filename, original_path)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (hash_value, redacted_log, ai_result, severity, category, original_filename, original_path),
            )
            conn.commit()
        except Exception:
            # If table/schema mismatch, raise so the caller can handle migration
            conn.close()
            raise

        # Ensure ai_result / severity / category / original path updated if it already existed
        cur.execute(
            """
            UPDATE logs_cache
            SET redacted_log = COALESCE(redacted_log, ?),
                ai_result = ?,
                severity = COALESCE(?, severity),
                category = COALESCE(?, category),
                original_filename = COALESCE(original_filename, ?),
                original_path = COALESCE(original_path, ?)
            WHERE hash = ?
            """,
            (redacted_log, ai_result, severity, category, original_filename, original_path, hash_value),
        )
        conn.commit()
        conn.close()
