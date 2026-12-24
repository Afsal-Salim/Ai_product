import re
from pathlib import Path

from backend.rag.client import GeminiClient
from backend.rag.file_access import ConfirmWrite, FileAccessError, FileAccessGate
from backend.rag.agents.file_generator.intent_analyzer import IntentAnalyzer
from backend.rag.agents.file_generator.doc_generation import DocGenerator
from backend.rag.agents.file_generator.file_renderer import SUPPORTED_FORMATS
from backend.rag.agents.file_generator.content_file_writer import ContentFileWriter


class DocGeneratorAgent:
    """Agent responsible for generating and modifying documents."""

    def __init__(
        self,
        client: GeminiClient | None = None,
        confirm_write: ConfirmWrite | None = None,
    ):
        self.client = client or GeminiClient()
        self.intent_analyzer = IntentAnalyzer(client=self.client)
        self.doc_generator = DocGenerator(client=self.client)
        self.content_file_writer = ContentFileWriter(confirm_write=confirm_write)
        self.access_gate = FileAccessGate(confirm_write=confirm_write)

    def generate_doc(
        self,
        user_message: str,
        summary: str = "",
        history: list[dict] | None = None,
        document_data: list[dict] | None = None,
        uploaded_file: str | None = None,
        supplied_content: str | None = None,
        output_format: str | None = None,
        language: str | None = None,
        previous_results: list[dict] | None = None,
        flow_status: dict | None = None,
    ) -> dict:
        previous_results = previous_results or []
        flow_status = flow_status or {}

        if supplied_content:
            try:
                destination = self.access_gate.extract_write_destination(
                    user_message,
                    history or [],
                )
                return self.content_file_writer.write(
                    content=supplied_content,
                    output_format=output_format,
                    language=language,
                    title=self._title_from_request(user_message),
                    destination=destination,
                    source_name=self._source_name_from_previous(previous_results),
                )
            except (FileAccessError, ValueError, OSError) as error:
                return self._error_response(
                    f"File save failed: {error}"
                )

        # Step 1: Analyze document intent
        try:
            extracted_intent = self.intent_analyzer.analyze(
                user_message=user_message,
                summary=summary,
                history=history or [],
                previous_results=previous_results,
                flow_status=flow_status,
            )

        except Exception as error:
            return self._error_response(
                f"Document intent analysis failed: {error}"
            )

        # Step 2: Verify document generation requirements
        verification = self._verify_generation_requirements(
            extracted_intent=extracted_intent,
            document_data=document_data,
            uploaded_file=uploaded_file,
        )

        if not verification["can_proceed"]:
            return verification["response"]

        # Step 3: Generate document
        try:
            return self.doc_generator.generate_document(
                user_message=user_message,
                extracted_intent=extracted_intent,
                document_data=document_data or [],
                uploaded_file=uploaded_file,
                previous_results=previous_results,
                flow_status=flow_status,
            )
        except Exception as error:
            return self._error_response(
                f"Document generation failed: {error}"
            )

    def _verify_generation_requirements(
        self,
        extracted_intent: dict,
        document_data: list[dict] | None,
        uploaded_file: str | None,
    ) -> dict:

        intent = extracted_intent.get("intent")

        if intent == "no_document_needed":
            return {
                "can_proceed": False,
                "response": {
                    "success": True,
                    "agent": "doc_generator",
                    "status": "no_document_needed",
                    "output_format": None,
                    "file_path": None,
                },
            }

        if intent == "clarification_needed":
            return {
                "can_proceed": False,
                "response": {
                    "success": True,
                    "agent": "doc_generator",
                    "status": "clarification_needed",
                    "clarification_question": extracted_intent.get(
                        "clarification_question"
                    ),
                    "file_path": None,
                },
            }

        if intent == "modify_document":
            return {
                "can_proceed": False,
                "response": self._error_response(
                    "Document modification is not supported yet."
                ),
            }

        if intent != "generate_document":
            return {
                "can_proceed": False,
                "response": self._error_response(
                    f"Unsupported document intent: {intent}"
                ),
            }

        output_format = str(extracted_intent.get("output_format") or "").lower().lstrip(".")
        if output_format not in SUPPORTED_FORMATS:
            return {
                "can_proceed": False,
                "response": self._error_response(
                    f"Unsupported output format: {extracted_intent.get('output_format')}"
                ),
            }

        extracted_intent["output_format"] = output_format
        source_requirements = extracted_intent.get("source_requirements") or {}

        if source_requirements.get("database_required") and not document_data:
            return {
                "can_proceed": False,
                "response": self._error_response(
                    "Database data is required to generate this document."
                ),
            }

        if source_requirements.get("uploaded_files_required") and not uploaded_file:
            return {
                "can_proceed": False,
                "response": self._error_response(
                    "An uploaded file is required to generate this document."
                ),
            }

        if source_requirements.get("external_research_required"):
            return {
                "can_proceed": False,
                "response": self._error_response(
                    "External research is required, but it is not available yet."
                ),
            }

        return {
            "can_proceed": True,
            "response": None,
        }

    @staticmethod
    def _title_from_request(user_message: str) -> str | None:
        ignored = {
            "generate", "file", "python", "java", "code", "the", "should",
            "that", "this", "with", "and", "for", "from", "into", "make",
            "create", "write", "save", "please", "using", "check", "return",
            "inside", "path", "home",
        }
        without_paths = re.sub(
            r"(?:~|/|\./|\.\./)[^\s,;]+|[A-Za-z]:\\[^\s,;]+",
            " ",
            user_message,
        )
        words = re.findall(r"[A-Za-z][A-Za-z0-9_+-]{2,}", without_paths.lower())
        useful = [word for word in words if word not in ignored]
        return useful[0] if useful else None

    @staticmethod
    def _source_name_from_previous(previous_results: list[dict]) -> str | None:
        for step in reversed(previous_results):
            for key in ("file_name", "read_path"):
                value = step.get(key)
                if isinstance(value, str) and value.strip():
                    return Path(value).name
        return None

    @staticmethod
    def _error_response(error: str) -> dict:
        return {
            "success": False,
            "agent": "doc_generator",
            "error": error,
        }
