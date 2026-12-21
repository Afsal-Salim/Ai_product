
import sqlite3

from backend.rag.config import settings


class MetadataRetriever:
    """Retrieves registered database tables and their schemas from SQLite."""

    def __init__(self, db_path: str | None = None):
        self.db_path = db_path or settings.DB_PATH

    def get_category_catalog(self) -> list[dict]:
        """Return active registry categories and the tables registered under each."""
        catalog: dict[str, dict] = {}

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                """
                SELECT
                    category,
                    table_name,
                    display_name,
                    description
                FROM data_registry
                WHERE is_active = 1
                ORDER BY category, table_name
                """
            ).fetchall()

        for row in rows:
            category = row["category"]
            if category not in catalog:
                catalog[category] = {
                    "category": category,
                    "tables": [],
                }

            catalog[category]["tables"].append({
                "table_name": row["table_name"],
                "display_name": row["display_name"],
                "description": row["description"],
            })

        return list(catalog.values())

    def get_metadata(self, category: str) -> list[dict]:

        metadata = []

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row

            # Step 1: Retrieve registered tables.
            registry_rows = conn.execute(
                """
                SELECT
                    category,
                    table_name,
                    display_name,
                    description,
                    schema_notes
                FROM data_registry
                WHERE category = ?
                  AND is_active = 1
                ORDER BY table_name
                """,
                (category,),
            ).fetchall()

            # Step 2: Retrieve schema details.
            for table in registry_rows:

                table_name = table["table_name"]

                columns = self._get_columns(conn, table_name)
                relationships = self._get_relationships(conn, table_name)

                metadata.append({
                    "category": table["category"],
                    "table_name": table_name,
                    "display_name": table["display_name"],
                    "description": table["description"],
                    "schema_notes": table["schema_notes"],
                    "columns": columns,
                    "relationships": relationships,
                })

        return metadata

    @staticmethod
    def _get_columns(conn, table_name: str) -> list[dict]:

        # Table names cannot be passed as SQL parameters in PRAGMA.
        # Validate the identifier before interpolating it.
        if not table_name.replace("_", "").isalnum():
            raise ValueError(f"Invalid table name: {table_name}")

        rows = conn.execute(
            f'PRAGMA table_info("{table_name}")'
        ).fetchall()

        return [
            {
                "name": row["name"],
                "type": row["type"],
                "nullable": not bool(row["notnull"]),
                "default": row["dflt_value"],
                "primary_key": bool(row["pk"]),
                "position": row["cid"],
            }
            for row in rows
        ]

    @staticmethod
    def _get_relationships(conn, table_name: str) -> list[dict]:

        if not table_name.replace("_", "").isalnum():
            raise ValueError(f"Invalid table name: {table_name}")

        rows = conn.execute(
            f'PRAGMA foreign_key_list("{table_name}")'
        ).fetchall()

        return [
            {
                "column": row["from"],
                "references": {
                    "table": row["table"],
                    "column": row["to"],
                },
            }
            for row in rows
        ]
