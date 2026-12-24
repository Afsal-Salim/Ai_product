import json
import re

from backend.rag.client import GeminiClient
from backend.rag.agents.file_generator.prompts import DOCUMENT_INTENT_ANALYSIS_PROMPT


class IntentAnalyzer:
    """Decide whether the user request needs document generation."""

    ALLOWED_INTENTS = {
        "generate_document",
        "modify_document",
        "no_document_needed",
        "clarification_needed",
    }

    def __init__(self, client: GeminiClient | None = None):
        self.client = client or GeminiClient()

    def analyze(
        self,
        user_message: str,
        summary: str = "",
        history: list[dict] | None = None,
        previous_results: list[dict] | None = None,
        flow_status: dict | None = None,
    ) -> dict:
        history = history or []
        recent_history = history[-10:]

        context = {
            "current_message": user_message,
            "conversation_summary": summary,
            "recent_history": recent_history,
            "previous_results": previous_results or [],
            "flow_status": flow_status or {},
        }

        chat = self.client.create_chat(
            system_prompt=DOCUMENT_INTENT_ANALYSIS_PROMPT,
            history=[],
            temperature=0.2,
            max_output_tokens=1024,
        )

        response = self.client.send_message(
            chat,
            json.dumps(context, ensure_ascii=False),
        )

        return self._parse_response(response.text)

    @classmethod
    def _parse_response(cls, response_text: str) -> dict:
        cleaned = response_text.strip()
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)

        result = json.loads(cleaned)

        if not isinstance(result, dict):
            raise ValueError("Intent analysis must return a JSON object.")

        intent = result.get("intent")

        if intent not in cls.ALLOWED_INTENTS:
            raise ValueError(f"Invalid document intent: {intent}")

        if intent == "clarification_needed":
            if not result.get("clarification_question"):
                raise ValueError(
                    "Clarification question is required."
                )

        return result
