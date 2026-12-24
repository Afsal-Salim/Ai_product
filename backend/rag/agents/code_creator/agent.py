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
        previous_results: list[dict] | None = None,
        flow_status: dict | None = None,
    ) -> dict:
        history = history or []
        previous_results = previous_results or []
        flow_status = flow_status or {}
        if not existing_code:
            existing_code = self._code_from_previous_results(previous_results)

        if existing_code and self._integration_is_unclear(
            user_message,
            history,
            previous_results,
        ):
            folder_path = self._folder_from_previous_results(previous_results)
            file_names = self._file_names_from_previous_results(previous_results)
            names = ", ".join(file_names) if file_names else "the files that were read"
            location = f" from {folder_path}" if folder_path else ""
            return {
                "success": True,
                "agent": "code_creator",
                "status": "clarification_needed",
                "clarification_question": (
                    f"I read {names}{location}. "
                    "How should I integrate the code, and what should the new file do?"
                ),
                "language": None,
                "code": None,
            }

        try:
            extracted_intent = self.intent_analyzer.analyze(
                user_message=user_message,
                summary=summary,
                history=history,
                previous_results=previous_results,
                flow_status=flow_status,
                existing_code=existing_code,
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

        if (
            (intent == "clarification_needed" or extracted_intent.get("needs_clarification"))
            and existing_code
            and self._asks_which_source_file(extracted_intent.get("clarification_question"))
        ):
            extracted_intent["intent"] = "modify_code"
            extracted_intent["needs_clarification"] = False
            extracted_intent["clarification_question"] = None
            intent = "modify_code"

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
                previous_results=previous_results,
                flow_status=flow_status,
            )
        except Exception as error:
            return self._error_response(f"Code generation failed: {error}")

        if generated.get("needs_clarification") and not (
            source_code
            and self._asks_which_source_file(generated.get("clarification_question"))
        ):
            return {
                "success": True,
                "agent": "code_creator",
                "status": "clarification_needed",
                "clarification_question": generated.get("clarification_question"),
                "language": None,
                "code": None,
            }

        if generated.get("needs_clarification"):
            generated = self.code_generator.generate_code(
                user_message=user_message,
                extracted_intent={
                    **extracted_intent,
                    "intent": "modify_code",
                    "needs_clarification": False,
                    "clarification_question": None,
                },
                existing_code=source_code,
                previous_results=previous_results,
                flow_status=flow_status,
            )
        if generated.get("needs_clarification"):
            return {
                "success": True,
                "agent": "code_creator",
                "status": "clarification_needed",
                "clarification_question": generated.get("clarification_question"),
                "language": None,
                "code": None,
            }

        language = generated.get("language") or language
        missing_types = self._missing_java_types(generated.get("code") or "")
        if language == "java" and missing_types:
            try:
                generated = self.code_generator.generate_code(
                    user_message=(
                        f"{user_message}\n\n"
                        "The previous Java result referenced types that were not defined: "
                        + ", ".join(missing_types)
                        + ". Return one complete Java source file that defines every type it uses."
                    ),
                    extracted_intent=extracted_intent,
                    existing_code=source_code,
                    previous_results=previous_results,
                    flow_status=flow_status,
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
    def _integration_is_unclear(
        user_message: str,
        history: list[dict],
        previous_results: list[dict],
    ) -> bool:
        file_names = CodeCreatorAgent._file_names_from_previous_results(previous_results)
        folder_read = any(
            step.get("status") == "folder_read" for step in previous_results
        )
        if not folder_read and len(file_names) < 2:
            return False

        texts = [user_message or ""]
        texts.extend(
            message.get("content") or ""
            for message in history
            if isinstance(message, dict) and message.get("role") == "user"
        )
        blob = " ".join(texts).lower()
        if not any(word in blob for word in ("integrat", "combine", "merge")):
            return False

        latest = (user_message or "").lower()
        purpose_markers = (
            "so that",
            "that ",
            "which ",
            "into a",
            "as a",
            "to build",
            "to make",
            "function",
            "class",
            "module",
            "script",
            "convert",
        )
        return not any(marker in latest for marker in purpose_markers)

    @staticmethod
    def _file_names_from_previous_results(previous_results: list[dict]) -> list[str]:
        for step in reversed(previous_results):
            names = step.get("file_names")
            if isinstance(names, list) and names:
                return [str(name) for name in names if str(name).strip()]
        return []

    @staticmethod
    def _folder_from_previous_results(previous_results: list[dict]) -> str | None:
        for step in reversed(previous_results):
            path = step.get("read_path") or step.get("file_path")
            if isinstance(path, str) and path.strip():
                return path
        return None

    @staticmethod
    def _code_from_previous_results(previous_results: list[dict]) -> str | None:
        for step in reversed(previous_results):
            for key in ("code", "content"):
                value = step.get(key)
                if isinstance(value, str) and value.strip():
                    return value
        return None

    @staticmethod
    def _missing_java_types(code: str) -> list[str]:
        if not code:
            return []
        defined = set(
            re.findall(r"\b(?:class|interface|enum|record)\s+([A-Za-z_][A-Za-z0-9_]*)", code)
        )
        imported = set(re.findall(r"^import\s+(?:static\s+)?[\w.]+\.([A-Za-z_][A-Za-z0-9_]*);", code, re.M))
        if "import java.lang." in code or True:
            imported.update({"String", "Object", "Exception", "Integer", "Boolean", "Long", "Double"})
        if re.search(r"^import java\.util\.\*;", code, re.M):
            imported.update({"List", "Map", "HashMap", "ArrayList", "Set", "Objects"})
        used = set(re.findall(r"\bnew\s+([A-Z][A-Za-z0-9_]*)", code))
        used.update(re.findall(r"\b([A-Z][A-Za-z0-9_]*)\s+[a-z][A-Za-z0-9_]*", code))
        return sorted(used - defined - imported)

    @staticmethod
    def _asks_which_source_file(question: str | None) -> bool:
        if not isinstance(question, str):
            return False
        text = question.lower()
        return any(
            phrase in text
            for phrase in (
                "which file",
                "which exact file",
                "which path",
                "want me to read",
                "file you want me to read",
            )
        )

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
