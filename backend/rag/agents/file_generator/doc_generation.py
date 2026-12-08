from backend.rag.client import GeminiClient
from backend.rag.agents.file_generator.document_content_generator import (
    DocumentContentGenerator,
)


class DocGenerator:

    def __init__(self, client: GeminiClient):
        self.client = client or GeminiClient()
        self.content_generator = DocumentContentGenerator(
            client=self.client
        )

    def generate_document(
        self,
        user_message: str,
        extracted_intent: dict,
        document_data: list[dict] | None = None,
        uploaded_file: str | None = None,
    ) -> dict:

        # Step 1: Generate structured document content
        content = self.content_generator.generate_content(
            user_message=user_message,
            extracted_intent=extracted_intent,
            document_data=document_data,
        )

        return {
            "success": True,
            "agent": "doc_generator",
            "status": "content_generated",
            "output_format": extracted_intent.get("output_format"),
            "content": content,
        }

        # Step 2: Validate the generated content

        # Step 3: Select renderer based on output format

        # Step 4: Generate the actual file

        # Step 5: Validate generated file and return result

        pass