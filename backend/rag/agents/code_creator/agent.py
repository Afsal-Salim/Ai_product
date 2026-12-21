import re

from backend.rag.client import GeminiClient
from backend.rag.agents.code_creator.code_generator import CodeGenerator
from backend.rag.agents.code_creator.intent_analyzer import IntentAnalyzer
from backend.rag.agents.code_creator.prompts import DEFAULT_LANGUAGE


class CodeCreatorAgent:
    """Generate or modify code without writing files."""

    def __init__(self, client: GeminiClient | None = None):
        self.client = client or GeminiClient()
        self.intent_analyzer = IntentAnalyzer(client=self.client)
        self.code_generator = CodeGenerator(client=self.client)

    def generate_code(
        self,
        user_message: str,
        summary: str = "",
        history: list[dict] | None = None,
        existing_code: str | None = None,
    ) -> dict:
        history = history or []

        try:
            extracted_intent = self.intent_analyzer.analyze(
                user_message=user_message,
                summary=summary,
                history=history,
            )
        except Exception as error:
            return self._error_response(f"Code intent analysis failed: {error}")

        intent = extracted_intent.get("intent")

        if intent == "no_code_needed":
            return {
                "success": True,
                "agent": "code_creator",
                "status": "no_code_needed",
                "language": None,
                "code": None,
            }

        if intent == "clarification_needed" or extracted_intent.get("needs_clarification"):
            return {
                "success": True,
                "agent": "code_creator",
                "status": "clarification_needed",
                "clarification_question": extracted_intent.get(
                    "clarification_question"
                ),
                "language": None,
                "code": None,
            }

        if intent not in {"generate_code", "modify_code"}:
            return self._error_response(f"Unsupported code intent: {intent}")

        language = extracted_intent.get("language") or DEFAULT_LANGUAGE
        extracted_intent["language"] = language

        source_code = existing_code
        if intent == "modify_code" and not source_code:
            source_code = self._find_existing_code(user_message, history)

        if intent == "modify_code" and not source_code:
            return {
                "success": True,
                "agent": "code_creator",
                "status": "clarification_needed",
                "clarification_question": (
                    "Please paste the existing code you want me to modify."
                ),
                "language": language,
                "code": None,
            }

        try:
            generated = self.code_generator.generate_code(
                user_message=user_message,
                extracted_intent=extracted_intent,
                existing_code=source_code,
            )
        except Exception as error:
            return self._error_response(f"Code generation failed: {error}")

        if generated.get("needs_clarification"):
            return {
                "success": True,
                "agent": "code_creator",
                "status": "clarification_needed",
                "clarification_question": generated.get("clarification_question"),
                "language": None,
                "code": None,
            }

        return {
            "success": True,
            "agent": "code_creator",
            "status": "code_modified" if intent == "modify_code" else "code_generated",
            "language": generated.get("language") or language,
            "code": generated["code"],
            "explanation": generated.get("explanation"),
        }

    @staticmethod
    def _find_existing_code(user_message: str, history: list[dict]) -> str | None:
        candidates = [user_message]
        candidates.extend(
            message.get("content", "")
            for message in reversed(history)
            if isinstance(message, dict)
        )

        fenced_code = re.compile(r"```(?:[a-zA-Z0-9_+-]*)\n(.*?)```", re.DOTALL)
        for text in candidates:
            match = fenced_code.search(text or "")
            if match and match.group(1).strip():
                return match.group(1).strip()

        return None

    @staticmethod
    def _error_response(error: str) -> dict:
        return {
            "success": False,
            "agent": "code_creator",
            "error": error,
        }
