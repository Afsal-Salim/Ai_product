from backend.rag.client import GeminiClient
from backend.rag.agents.file_generator.intent_analyser import IntentAnalyzer
from backend.rag.agents.file_generator.doc_generation import DocGenerator


class DocGeneratorAgent:
    """Agent responsible for generating and modifying documents."""

    def __init__(self, client: GeminiClient | None = None):
        self.client = client or GeminiClient()
        self.intent_analyzer = IntentAnalyzer(client=self.client)
        self.generate_doc=DocGenerator()

    def generate_doc(
        self,
        user_message: str,
        summary: str = "",
        history: list[dict] | None = None,
        document_data: list[dict] | None = None,
        uploaded_file: str | None = None,
    ) -> dict:

        # Step 1: Analyze document intent
        try:
            extracted_intent = self.intent_analyzer.analyze(
                user_message=user_message,
                summary=summary,
                history=history or [],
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
        return self.generate_doc.generate_document(
            extracted_intent=extracted_intent,
            document_data=document_data or [],
            uploaded_file=uploaded_file,
        )

    def _verify_generation_requirements(
        self,
        extracted_intent: dict,
        document_data: list[dict] | None,
        uploaded_file: str | None,
    ) -> dict:

        # Implementation comes next
        pass


    @staticmethod
    def _error_response(error: str) -> dict:
        return {
            "success": False,
            "agent": "doc_generator",
            "error": error,
        }