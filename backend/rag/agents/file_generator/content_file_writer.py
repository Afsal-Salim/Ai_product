from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from backend.rag.config import settings


LANGUAGE_EXTENSIONS = {
    "python": "py",
    "py": "py",
    "javascript": "js",
    "js": "js",
    "typescript": "ts",
    "ts": "ts",
    "java": "java",
    "go": "go",
    "golang": "go",
    "rust": "rs",
    "c": "c",
    "cpp": "cpp",
    "c++": "cpp",
    "csharp": "cs",
    "c#": "cs",
    "ruby": "rb",
    "php": "php",
    "sql": "sql",
    "html": "html",
    "css": "css",
    "shell": "sh",
    "bash": "sh",
    "txt": "txt",
    "md": "md",
    "json": "json",
}


class ContentFileWriter:
    """Save already prepared text or source code to a file."""

    def __init__(self, output_dir: str | Path | None = None):
        self.output_dir = Path(output_dir or settings.GENERATED_DOCUMENTS_DIR)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def write(
        self,
        content: str,
        output_format: str | None = None,
        language: str | None = None,
    ) -> dict:
        if not isinstance(content, str) or not content.strip():
            raise ValueError("No content is available to save.")

        extension = self._resolve_extension(output_format, language)
        file_path = self.output_dir / self._build_file_name(content, extension)
        file_path.write_text(content.rstrip() + "\n", encoding="utf-8")

        if not file_path.exists() or file_path.stat().st_size <= 0:
            raise ValueError("Generated file was not created.")

        return {
            "success": True,
            "agent": "doc_generator",
            "status": "file_generated",
            "output_format": extension,
            "file_name": file_path.name,
            "file_path": str(file_path.resolve()),
        }

    @staticmethod
    def _resolve_extension(
        output_format: str | None,
        language: str | None,
    ) -> str:
        if isinstance(output_format, str) and output_format.strip():
            normalized = output_format.strip().lower().lstrip(".")
            return LANGUAGE_EXTENSIONS.get(normalized, normalized)

        if isinstance(language, str) and language.strip():
            return LANGUAGE_EXTENSIONS.get(language.strip().lower(), "txt")

        return "txt"

    @staticmethod
    def _build_file_name(content: str, extension: str) -> str:
        match = re.search(
            r"\b(?:def|class|function)\s+([A-Za-z_][A-Za-z0-9_]*)",
            content,
        )
        slug = match.group(1).lower() if match else "generated_file"
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{slug}_{stamp}.{extension}"
