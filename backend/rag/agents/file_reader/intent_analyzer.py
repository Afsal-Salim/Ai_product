import json
import re

from backend.rag.client import GeminiClient
from backend.rag.agents.file_reader.prompts import FILE_READ_INTENT_PROMPT


class IntentAnalyzer:
    """Decide whether the user wants a file to be read."""

    ALLOWED_INTENTS = {
        "read_file",
        "no_read_needed",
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
        context = {
            "current_message": user_message,
            "conversation_summary": summary,
            "recent_history": (history or [])[-10:],
            "previous_results": previous_results or [],
            "flow_status": flow_status or {},
        }
        chat = self.client.create_chat(
            system_prompt=FILE_READ_INTENT_PROMPT,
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
            raise ValueError(f"Invalid file-read intent: {intent}")

        needs_clarification = bool(result.get("needs_clarification"))
        if intent == "clarification_needed" or needs_clarification:
            question = result.get("clarification_question")
            if not isinstance(question, str) or not question.strip():
                raise ValueError("Clarification question is required.")
            result["intent"] = "clarification_needed"
            result["needs_clarification"] = True
            result["clarification_question"] = question.strip()

        return result
