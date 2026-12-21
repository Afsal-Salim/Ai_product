import json
import re

from backend.rag.client import GeminiClient
from backend.rag.agents.database_agent.prompts import QUERY_GENERATION_PROMPT

class QueryGenerator:

    def __init__(self, client: GeminiClient | None = None):
        self.client = client or GeminiClient()

    def generate_query(
        self,
        extracted_intent: dict,
        metadata: list[dict],
    ) -> dict:

        if not metadata:
            raise ValueError("No database metadata available.")

        context = {
            "intent": extracted_intent,
            "available_database_metadata": metadata,
        }

        system_prompt = QUERY_GENERATION_PROMPT

        chat = self.client.create_chat(
            system_prompt=system_prompt,
            history=[],
        )

        response = self.client.send_message(
            chat,
            json.dumps(context, ensure_ascii=False),
        )

        return self._parse_response(response.text)

    @staticmethod
    def _parse_response(response_text: str) -> dict:

        cleaned = response_text.strip()

        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)

        result = json.loads(cleaned)

        if not isinstance(result, dict):
            raise ValueError("Invalid query generator response.")

        if result.get("error"):
            raise ValueError(result["error"])

        sql = result.get("sql")

        if not isinstance(sql, str) or not sql.strip():
            raise ValueError("The LLM did not generate a SQL query.")

        return {
            "sql": sql.strip(),
            "explanation": result.get("explanation")
        }