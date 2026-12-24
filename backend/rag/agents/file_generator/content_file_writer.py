from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from backend.rag.config import settings
from backend.rag.file_access import ConfirmWrite, FileAccessGate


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

    def __init__(
        self,
        output_dir: str | Path | None = None,
        confirm_write: ConfirmWrite | None = None,
    ):
        self.output_dir = Path(output_dir or settings.GENERATED_DOCUMENTS_DIR)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.access_gate = FileAccessGate(confirm_write=confirm_write)

    def write(
        self,
        content: str,
        output_format: str | None = None,
        language: str | None = None,
        title: str | None = None,
        destination: str | None = None,
        source_name: str | None = None,
    ) -> dict:
        if not isinstance(content, str) or not content.strip():
            raise ValueError("No content is available to save.")

        extension = self._resolve_extension(output_format, language)
        file_name = self._build_file_name(content, extension, title, source_name)
        if destination:
            file_path = self.access_gate.resolve_writable_file(destination, file_name)
        else:
            file_path = self.output_dir / file_name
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
    def _build_file_name(
        content: str,
        extension: str,
        title: str | None,
        source_name: str | None = None,
    ) -> str:
        public_class = re.search(
            r"\bpublic\s+class\s+([A-Za-z_][A-Za-z0-9_]*)",
            content,
        )
        if extension == "java" and public_class:
            return f"{public_class.group(1)}.java"

        function_names = re.findall(
            r"\b(?:def|class|function)\s+([A-Za-z_][A-Za-z0-9_]*)",
            content,
        )
        source_stem = Path(source_name).stem if source_name else ""
        title_slug = re.sub(r"[^a-z0-9]+", "_", (title or "").lower()).strip("_")
        matching_name = next(
            (
                name
                for name in function_names
                if name.lower() in {title_slug, source_stem.lower()}
            ),
            None,
        )
        slug = (
            matching_name
            or source_stem
            or title_slug
            or (function_names[0] if function_names else "generated_file")
        )
        slug = slug[:60] or "generated_file"
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        if source_stem and slug == source_stem:
            return f"{slug}.{extension}"
        return f"{slug.lower()}_{stamp}.{extension}"
