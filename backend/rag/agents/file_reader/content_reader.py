from __future__ import annotations

from pathlib import Path

from docx import Document
from openpyxl import load_workbook
from pptx import Presentation
from pypdf import PdfReader


TEXT_EXTENSIONS = {
    ".txt", ".md", ".html", ".htm", ".csv", ".json", ".py", ".js", ".ts",
    ".java", ".go", ".rs", ".c", ".cpp", ".cs", ".rb", ".php", ".sql",
    ".css", ".sh", ".xml", ".yml", ".yaml",
}
DOCUMENT_EXTENSIONS = {".docx", ".xlsx", ".pptx", ".pdf"}
SUPPORTED_EXTENSIONS = TEXT_EXTENSIONS | DOCUMENT_EXTENSIONS


class FileContentReader:
    """Read text from supported files after access has already been granted."""

    def can_read(self, path: Path) -> bool:
        return path.suffix.lower() in SUPPORTED_EXTENSIONS

    def read(self, path: Path) -> str:
        extension = path.suffix.lower()
        if extension in TEXT_EXTENSIONS:
            return path.read_text(encoding="utf-8")
        if extension == ".docx":
            return self._read_docx(path)
        if extension == ".xlsx":
            return self._read_xlsx(path)
        if extension == ".pptx":
            return self._read_pptx(path)
        if extension == ".pdf":
            return self._read_pdf(path)

        try:
            return path.read_text(encoding="utf-8")
        except UnicodeDecodeError as error:
            raise ValueError(f"Unsupported file type: {extension or 'unknown'}") from error

    @staticmethod
    def _read_docx(path: Path) -> str:
        document = Document(str(path))
        return "\n".join(
            paragraph.text for paragraph in document.paragraphs if paragraph.text
        )

    @staticmethod
    def _read_xlsx(path: Path) -> str:
        workbook = load_workbook(str(path), data_only=True, read_only=True)
        lines: list[str] = []
        for sheet in workbook.worksheets:
            lines.append(f"# {sheet.title}")
            for row in sheet.iter_rows(values_only=True):
                values = ["" if cell is None else str(cell) for cell in row]
                if any(values):
                    lines.append("\t".join(values))
        workbook.close()
        return "\n".join(lines)

    @staticmethod
    def _read_pptx(path: Path) -> str:
        presentation = Presentation(str(path))
        lines: list[str] = []
        for index, slide in enumerate(presentation.slides, start=1):
            lines.append(f"# Slide {index}")
            for shape in slide.shapes:
                text = getattr(shape, "text", "")
                if text:
                    lines.append(text)
        return "\n".join(lines)

    @staticmethod
    def _read_pdf(path: Path) -> str:
        reader = PdfReader(str(path))
        pages = []
        for index, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            pages.append(f"# Page {index}\n{text}".strip())
        return "\n\n".join(pages)
