import json
import re

from backend.rag.client import GeminiClient
from backend.rag.agents.code_creator.prompts import (
    CODE_GENERATION_PROMPT,
    DEFAULT_LANGUAGE,
)


class CodeGenerator:
    """Generate or modify source code using Gemini."""

    def __init__(self, client: GeminiClient | None = None):
        self.client = client or GeminiClient()

    def generate_code(
        self,
        user_message: str,
        extracted_intent: dict,
        existing_code: str | None = None,
        previous_results: list[dict] | None = None,
        flow_status: dict | None = None,
    ) -> dict:
        context = {
            "user_request": user_message,
            "code_requirements": extracted_intent,
            "existing_code": existing_code,
            "previous_results": previous_results or [],
            "flow_status": flow_status or {},
        }

        chat = self.client.create_chat(
            system_prompt=CODE_GENERATION_PROMPT,
            history=[],
            temperature=0.2,
            max_output_tokens=8192,
        )

        response = self.client.send_message(
            chat,
            json.dumps(context, ensure_ascii=False),
        )

        return self._parse_response(
            response.text,
            fallback_language=extracted_intent.get("language") or DEFAULT_LANGUAGE,
        )

    @staticmethod
    def _parse_response(response_text: str, fallback_language: str) -> dict:
        cleaned = response_text.strip()
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)

        result = json.loads(cleaned)

        if not isinstance(result, dict):
            raise ValueError("Code generator must return a JSON object.")

        needs_clarification = bool(result.get("needs_clarification"))
        question = result.get("clarification_question")
        if needs_clarification:
            if not isinstance(question, str) or not question.strip():
                raise ValueError("Clarification question is required.")
            return {
                "language": fallback_language,
                "code": None,
                "explanation": result.get("explanation"),
                "needs_clarification": True,
                "clarification_question": question.strip(),
            }

        code = result.get("code")
        if not isinstance(code, str) or not code.strip():
            raise ValueError("Generated code is empty.")

        code = re.sub(r"^```[a-zA-Z0-9_+-]*\s*", "", code.strip())
        code = re.sub(r"\s*```$", "", code).strip()

        language = result.get("language")
        if not isinstance(language, str) or not language.strip():
            language = fallback_language

        return {
            "language": language.strip().lower(),
            "code": code,
            "explanation": result.get("explanation"),
            "needs_clarification": False,
            "clarification_question": None,
        }
