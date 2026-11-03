
import sqlite3

from backend.rag.config import settings


class QueryExecutor:
    """Executes validated, read-only SQL queries against SQLite."""

    def __init__(self, db_path: str | None = None):
        self.db_path = db_path or settings.DB_PATH

    def execute_query(self, sql_query: str) -> list[dict]:

        if not sql_query or not sql_query.strip():
            raise ValueError("SQL query cannot be empty.")

        conn = sqlite3.connect(self.db_path)

        try:
            conn.row_factory = sqlite3.Row

            # Enforce read-only mode at the database connection level.
            conn.execute("PRAGMA query_only = ON")

            # Additional protection against unauthorized operations.
            conn.set_authorizer(self._read_only_authorizer)

            cursor = conn.execute(sql_query)

            rows = cursor.fetchall()

            return [dict(row) for row in rows]

        except sqlite3.Error as error:
            raise RuntimeError(
                f"Database query execution failed: {error}"
            ) from error

        finally:
            conn.close()

    @staticmethod
    def _read_only_authorizer(action, arg1, arg2, database_name, trigger_name):

        # Allow SELECT operations.
        if action == sqlite3.SQLITE_SELECT:
            return sqlite3.SQLITE_OK

        # Allow reading database tables.
        if action == sqlite3.SQLITE_READ:
            return sqlite3.SQLITE_OK

        # Allow SQL functions, except potentially dangerous extension loading.
        if action == sqlite3.SQLITE_FUNCTION:
            function_name = (arg2 or arg1 or "").lower()

            if function_name == "load_extension":
                return sqlite3.SQLITE_DENY

            return sqlite3.SQLITE_OK

        # Allow recursive CTE queries.
        if hasattr(sqlite3, "SQLITE_RECURSIVE"):
            if action == sqlite3.SQLITE_RECURSIVE:
                return sqlite3.SQLITE_OK

        # Deny everything else.
        return sqlite3.SQLITE_DENY
