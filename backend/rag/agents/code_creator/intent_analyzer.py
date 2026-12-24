import json
import re

from backend.rag.client import GeminiClient
from backend.rag.agents.code_creator.prompts import (
    CODE_INTENT_ANALYSIS_PROMPT,
    DEFAULT_LANGUAGE,
)


class IntentAnalyzer:
    """Decide whether the user request needs code generation or modification."""

    ALLOWED_INTENTS = {
        "generate_code",
        "modify_code",
        "no_code_needed",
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
        existing_code: str | None = None,
    ) -> dict:
        history = history or []
        recent_history = history[-10:]

        context = {
            "current_message": user_message,
            "conversation_summary": summary,
            "recent_history": recent_history,
            "flow_status": flow_status or {},
            "previous_results": previous_results or [],
            "existing_code_available": bool(existing_code),
        }

        chat = self.client.create_chat(
            system_prompt=CODE_INTENT_ANALYSIS_PROMPT,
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
            raise ValueError(f"Invalid code intent: {intent}")

        needs_clarification = bool(result.get("needs_clarification"))
        if intent == "clarification_needed" or needs_clarification:
            question = result.get("clarification_question")
            if not isinstance(question, str) or not question.strip():
                raise ValueError("Clarification question is required.")
            result["intent"] = "clarification_needed"
            result["needs_clarification"] = True
            result["clarification_question"] = question.strip()

        language = result.get("language")
        if not isinstance(language, str) or not language.strip():
            result["language"] = DEFAULT_LANGUAGE
        else:
            result["language"] = language.strip().lower()

        return result
