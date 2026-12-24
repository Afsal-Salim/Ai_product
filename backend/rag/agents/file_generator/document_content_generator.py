import json
import re
from pathlib import Path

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
        uploaded_file: str | None = None,
        previous_results: list[dict] | None = None,
        flow_status: dict | None = None,
    ) -> dict:

        context = {
            "user_request": user_message,
            "document_requirements": extracted_intent,
            "source_data": document_data or [],
            "uploaded_file": self._read_uploaded_file(uploaded_file),
            "previous_results": previous_results or [],
            "flow_status": flow_status or {},
        }

        chat = self.client.create_chat(
            system_prompt=DOCUMENT_CONTENT_GENERATION_PROMPT,
            history=[],
            temperature=0.4,
            max_output_tokens=8192,
        )

        response = self.client.send_message(
            chat,
            json.dumps(context, ensure_ascii=False, default=str),
        )

        return self._parse_response(response.text)

    @staticmethod
    def _read_uploaded_file(uploaded_file: str | None) -> str | None:
        if not uploaded_file:
            return None

        path = Path(uploaded_file)
        if path.exists() and path.is_file():
            try:
                return path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                return f"Uploaded file path: {path}"

        return uploaded_file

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
