import json
import re

from backend.rag.client import GeminiClient
from backend.rag.agents.file_generator.prompts import (
    DOCUMENT_CONTENT_GENERATION_PROMPT,
)


class DocumentContentGenerator:
    """Generate structured document content using Gemini."""

    def __init__(self, client: GeminiClient | None = None):
        self.client = client or GeminiClient()

    def generate_content(
        self,
        user_message: str,
        extracted_intent: dict,
        document_data: list[dict] | None = None,
    ) -> dict:

        context = {
            "user_request": user_message,
            "document_requirements": extracted_intent,
            "source_data": document_data or [],
        }

        chat = self.client.create_chat(
            system_prompt=DOCUMENT_CONTENT_GENERATION_PROMPT,
            history=[],
        )

        response = chat.send_message(
            message=json.dumps(context, ensure_ascii=False, default=str)
        )

        return self._parse_response(response.text)

    @staticmethod
    def _parse_response(response_text: str) -> dict:

        cleaned = response_text.strip()

        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)

        result = json.loads(cleaned)

        if not isinstance(result, dict):
            raise ValueError(
                "Document content generator must return a JSON object."
            )

        return result