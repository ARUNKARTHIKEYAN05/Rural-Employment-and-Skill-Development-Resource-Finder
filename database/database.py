"""MySQL database connector using parameterized queries and safe resource handling."""

import mysql.connector
from mysql.connector import Error, pooling
from config import Config


class DatabaseManager:
    """Manages MySQL connections and executes safe parameterized SQL operations."""

    def __init__(self, config=None):
        self.config = config or Config
        self._pool = None

    def _build_conn_params(self, include_db=True):
        """Construct mysql-connector keyword arguments from environment config."""
        params = {
            "user": self.config.DB_USER,
            "password": self.config.DB_PASSWORD,
            "charset": "utf8mb4",
            "collation": "utf8mb4_unicode_ci",
            "autocommit": False,
        }
        unix_socket = getattr(self.config, "DB_UNIX_SOCKET", "")
        if unix_socket:
            params["unix_socket"] = unix_socket
        else:
            params["host"] = self.config.DB_HOST
            params["port"] = self.config.DB_PORT

        if include_db:
            params["database"] = self.config.DB_NAME
        return params

    def _get_pool(self):
        """Lazily initialize a small connection pool for the Flask application."""
        if self._pool is None:
            params = self._build_conn_params(include_db=True)
            params["pool_name"] = "rural_finder_pool"
            params["pool_size"] = 5
            params["pool_reset_session"] = True
            self._pool = pooling.MySQLConnectionPool(**params)
        return self._pool

    def get_connection(self, include_db=True):
        """Acquire a MySQL connection (from pool when targeting DB_NAME)."""
        if not include_db:
            return mysql.connector.connect(**self._build_conn_params(include_db=False))
        try:
            return self._get_pool().get_connection()
        except Error:
            # Fallback to direct connection if pool exhausted or first boot
            return mysql.connector.connect(**self._build_conn_params(include_db=True))

    def execute_query(self, query, params=None, fetch_one=False, fetch_all=False, commit=False):
        """Execute a single parameterized SQL query safely.

        Args:
            query (str): SQL query with %s placeholders.
            params (tuple | list | None): Values bound safely to placeholders.
            fetch_one (bool): Return a single row dict (or None).
            fetch_all (bool): Return a list of row dicts.
            commit (bool): Commit transaction and return lastrowid / rowcount info.

        Returns:
            dict | list[dict] | int | None
        """
        conn = None
        cursor = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(query, params or ())

            if fetch_one:
                result = cursor.fetchone()
            elif fetch_all:
                result = cursor.fetchall()
            else:
                result = None

            if commit:
                conn.commit()
                if query.lstrip().upper().startswith("INSERT"):
                    return cursor.lastrowid
                return cursor.rowcount

            return result
        except Error:
            if conn and commit:
                conn.rollback()
            raise
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def test_connection(self):
        """Verify live connectivity to MySQL and return (ok, message)."""
        try:
            row = self.execute_query("SELECT 1 AS ok, DATABASE() AS db_name", fetch_one=True)
            if row and row.get("ok") == 1:
                return True, f"Connected to MySQL database '{row.get('db_name')}'."
            return False, "Unexpected response from MySQL."
        except Error as exc:
            return False, f"MySQL connection error: {exc}"

    def execute_sql_script(self, sql_script, include_db=False):
        """Execute a multi-statement SQL script (e.g., database/schema.sql)."""
        conn = None
        cursor = None
        try:
            conn = self.get_connection(include_db=include_db)
            cursor = conn.cursor()
            # Parse statements cleanly ignoring SQL comments
            statements = []
            current_lines = []
            for line in sql_script.splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith("--"):
                    continue
                current_lines.append(line)
                if stripped.endswith(";"):
                    statement = "\n".join(current_lines).rstrip().rstrip(";")
                    if statement.strip():
                        statements.append(statement)
                    current_lines = []

            if current_lines:
                leftover = "\n".join(current_lines).strip()
                if leftover:
                    statements.append(leftover)

            for statement in statements:
                cursor.execute(statement)

            conn.commit()
        except Error:
            if conn:
                conn.rollback()
            raise
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None and conn.is_connected():
                conn.close()


_default_db = DatabaseManager()


def get_db():
    """Return the shared DatabaseManager instance."""
    return _default_db


def test_connection():
    """Module-level convenience wrapper for checking DB health."""
    return _default_db.test_connection()
