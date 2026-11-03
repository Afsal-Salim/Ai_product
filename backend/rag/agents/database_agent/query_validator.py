
import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError


class QueryValidator:
    """Validates LLM-generated SQL before SQLite execution."""

    MAX_LIMIT = 100

    def validate_sql(
        self,
        sql: str,
        metadata: list[dict],
    ) -> str:

        if not sql or not sql.strip():
            raise ValueError("SQL query cannot be empty.")

        # Step 1: Parse SQL and ensure there is exactly one statement.
        try:
            statements = sqlglot.parse(sql, read="sqlite")
        except ParseError as error:
            raise ValueError(f"Invalid SQL syntax: {error}") from error

        statements = [stmt for stmt in statements if stmt is not None]

        if len(statements) != 1:
            raise ValueError("Only one SQL statement is allowed.")

        query = statements[0]

        # Step 2: Allow only SELECT statements.
        if not isinstance(query, exp.Select):
            raise ValueError("Only SELECT queries are allowed.")

        # Step 3: Build the allowlist from registered metadata.
        allowed_tables = {
            table["table_name"].lower()
            for table in metadata
        }

        if not allowed_tables:
            raise ValueError("No authorized database tables available.")

        # Step 4: Identify CTE names so they aren't mistaken for real tables.
        cte_names = {
            cte.alias_or_name.lower()
            for cte in query.find_all(exp.CTE)
        }

        # Step 5: Validate every referenced database table.
        referenced_tables = {
            table.name.lower()
            for table in query.find_all(exp.Table)
            if table.name.lower() not in cte_names
        }

        if not referenced_tables:
            raise ValueError("Query must reference a registered table.")

        unauthorized_tables = referenced_tables - allowed_tables

        if unauthorized_tables:
            raise ValueError(
                "Query references unauthorized tables: "
                f"{', '.join(sorted(unauthorized_tables))}"
            )

        # Step 6: Prevent access to attached databases or schemas.
        for table in query.find_all(exp.Table):
            if table.db or table.catalog:
                raise ValueError(
                    "Cross-database and schema-qualified access is not allowed."
                )

        # Step 7: Enforce the maximum result limit.
        limit = query.args.get("limit")

        if limit is None:
            query = query.limit(self.MAX_LIMIT)
        else:
            limit_expression = limit.expression

            if not isinstance(limit_expression, exp.Literal):
                raise ValueError("LIMIT must be a numeric constant.")

            if limit_expression.is_string:
                raise ValueError("LIMIT must be a numeric constant.")

            try:
                limit_value = int(limit_expression.this)
            except (TypeError, ValueError):
                raise ValueError("Invalid LIMIT value.")

            if limit_value < 0:
                raise ValueError("LIMIT cannot be negative.")

            if limit_value > self.MAX_LIMIT:
                query = query.limit(self.MAX_LIMIT, copy=False)

        # Step 8: Return normalized, validated SQLite SQL.
        return query.sql(dialect="sqlite")
