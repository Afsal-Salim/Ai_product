from pathlib import Path

from backend.rag.client import GeminiClient
from backend.rag.agents.file_generator.document_content_generator import (
    DocumentContentGenerator,
)
from backend.rag.agents.file_generator.file_renderer import FileRenderer


class DocGenerator:

    def __init__(
        self,
        client: GeminiClient | None = None,
        output_dir: str | Path | None = None,
    ):
        self.client = client or GeminiClient()
        self.content_generator = DocumentContentGenerator(
            client=self.client
        )
        self.file_renderer = FileRenderer(output_dir=output_dir)

    def generate_document(
        self,
        user_message: str,
        extracted_intent: dict,
        document_data: list[dict] | None = None,
        uploaded_file: str | None = None,
        previous_results: list[dict] | None = None,
        flow_status: dict | None = None,
    ) -> dict:

        # Step 1: Generate structured document content
        content = self.content_generator.generate_content(
            user_message=user_message,
            extracted_intent=extracted_intent,
            document_data=document_data,
            uploaded_file=uploaded_file,
            previous_results=previous_results,
            flow_status=flow_status,
        )

        # Step 2: Render the requested file type into the output folder
        output_format = str(extracted_intent.get("output_format") or "").lower().lstrip(".")
        file_path = self.file_renderer.render(content, output_format)

        # Step 3: Return the generated file type and path
        return {
            "success": True,
            "agent": "doc_generator",
            "status": "file_generated",
            "output_format": output_format,
            "file_name": file_path.name,
            "file_path": str(file_path.resolve()),
        }
