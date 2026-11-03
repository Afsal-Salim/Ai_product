import json
import re

from backend.rag.client import GeminiClient
from backend.rag.prompts import INTENT_ANALYSIS_PROMPT


class IntentAnalyzer:

    def __init__(self, client: GeminiClient | None = None):
        self.client = client or GeminiClient()

    def analyze(
        self,
        user_message: str,
        summary: str = "",
        history: list[dict] | None = None,
    ) -> dict:

        history = history or []

        # Keep only the most recent 10 messages.
        recent_history = history[-10:]

        context = {
            "current_message": user_message,
            "conversation_summary": summary,
            "recent_history": recent_history,
        }

        system_prompt = INTENT_ANALYSIS_PROMPT

        chat = self.client.create_chat(
            system_prompt=system_prompt,
            history=[],
        )

        response = chat.send_message(
            message=json.dumps(context, ensure_ascii=False)
        )

        return self._parse_response(response.text)

    @staticmethod
    def _parse_response(response_text: str) -> dict:

        cleaned = response_text.strip()

        # Remove optional Markdown JSON fences.
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)

        result = json.loads(cleaned)

        allowed_intents = {
            "retrieve_data",
            "no_data_needed",
            "clarification_needed",
        }

        if result.get("intent") not in allowed_intents:
            raise ValueError("Invalid intent returned by the LLM.")

        return result


