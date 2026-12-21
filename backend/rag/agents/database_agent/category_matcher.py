import json
import re

from backend.rag.client import GeminiClient
from backend.rag.agents.database_agent.prompts import CATEGORY_MATCHING_PROMPT


class CategoryMatcher:
    """Match a user request to a stored data_registry category."""

    def __init__(self, client: GeminiClient | None = None):
        self.client = client or GeminiClient()

    def match(
        self,
        user_message: str,
        category_catalog: list[dict],
        summary: str = "",
        history: list[dict] | None = None,
        intent_description: str | None = None,
        category_hint: str | None = None,
    ) -> dict:
        if not category_catalog:
            raise ValueError("No active categories are registered.")

        history = history or []
        context = {
            "current_message": user_message,
            "conversation_summary": summary,
            "recent_history": history[-10:],
            "intent_description": intent_description,
            "category_hint": category_hint,
            "allowed_categories": category_catalog,
        }

        chat = self.client.create_chat(
            system_prompt=CATEGORY_MATCHING_PROMPT,
            history=[],
        )

        response = self.client.send_message(
            chat,
            json.dumps(context, ensure_ascii=False),
        )

        return self._parse_response(response.text, category_catalog)

    @classmethod
    def _parse_response(
        cls,
        response_text: str,
        category_catalog: list[dict],
    ) -> dict:
        cleaned = response_text.strip()
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)

        result = json.loads(cleaned)

        if not isinstance(result, dict):
            raise ValueError("Category matching must return a JSON object.")

        stored_categories = {
            item["category"].lower(): item["category"]
            for item in category_catalog
            if item.get("category")
        }

        if result.get("needs_clarification"):
            question = result.get("clarification_question")
            if not question:
                raise ValueError("Clarification question is required.")

            return {
                "matched_category": None,
                "needs_clarification": True,
                "clarification_question": question,
            }

        matched_category = result.get("matched_category")
        if not isinstance(matched_category, str) or not matched_category.strip():
            raise ValueError("A matched category is required.")

        stored_category = stored_categories.get(matched_category.strip().lower())
        if stored_category is None:
            raise ValueError(
                f"Matched category is not registered: {matched_category}"
            )

        return {
            "matched_category": stored_category,
            "needs_clarification": False,
            "clarification_question": None,
        }
