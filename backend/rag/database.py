import sqlite3
from pathlib import Path

from .config import settings


def get_connection():
    conn = sqlite3.connect(settings.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _execute_sql_file(conn, sql_path):
    statements = []
    current = []

    for line in sql_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue

        current.append(line)
        if stripped.endswith(";"):
            statements.append("\n".join(current).strip())
            current = []

    for statement in statements:
        if statement:
            conn.execute(statement)


def initialize_database():
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT,
                summary TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        columns = conn.execute("PRAGMA table_info(conversations)").fetchall()
        column_names = {column[1] for column in columns}

        if "summary" not in column_names:
            if "summery" in column_names:
                conn.execute("ALTER TABLE conversations RENAME TO conversations_old")
                conn.execute(
                    """
                    CREATE TABLE conversations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        title TEXT,
                        summary TEXT,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
                conn.execute(
                    """
                    INSERT INTO conversations (id, title, summary, created_at, updated_at)
                    SELECT id, title, summery, created_at, updated_at
                    FROM conversations_old
                    """
                )
                conn.execute("DROP TABLE conversations_old")
            else:
                conn.execute("ALTER TABLE conversations ADD COLUMN summary TEXT")

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (conversation_id)
                    REFERENCES conversations(id)
                    ON DELETE CASCADE
            )
            """
        )

        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_messages_conversation
            ON messages(conversation_id, id)
            """
        )

        db_dir = Path(__file__).resolve().parent.parent / "db"
        schema_file = db_dir / "sqlite_schema.sql"
        seed_file = db_dir / "sqlite_seed_data.sql"

        if schema_file.exists():
            _execute_sql_file(conn, schema_file)
        if seed_file.exists():
            _execute_sql_file(conn, seed_file)

        conn.commit()


def create_conversation(title="New conversation", summary=None):
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO conversations (title, summary) VALUES (?, ?)",
            (title, summary),
        )
        return cursor.lastrowid


def get_conversation_summary(conversation_id):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT summary FROM conversations WHERE id = ?",
            (conversation_id,),
        ).fetchone()
        return row["summary"] if row else None


def get_conversation_summery(conversation_id):
    return get_conversation_summary(conversation_id)


def save_message(conversation_id, role, content):
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO messages (conversation_id, role, content)
            VALUES (?, ?, ?)
            """,
            (conversation_id, role, content),
        )

        conn.execute(
            """
            UPDATE conversations
            SET updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (conversation_id,),
        )


def update_conversation_summary(conversation_id, summary):
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE conversations
            SET summary = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (summary, conversation_id),
        )


def get_conversation_history(conversation_id, limit=20):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT role, content
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (conversation_id, limit),
        ).fetchall()

        return [dict(row) for row in reversed(rows)]


if __name__ == "__main__":
    initialize_database()
    print("Nexus AI database initialized!")
