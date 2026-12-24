from __future__ import annotations

import re

from backend.rag.client import GeminiClient
from backend.rag.config import settings
from backend.rag.file_access import ConfirmRead, FileAccessError, FileAccessGate
from backend.rag.agents.file_reader.content_reader import FileContentReader
from backend.rag.agents.file_reader.intent_analyzer import IntentAnalyzer


FOLDER_REQUEST = re.compile(
    r"\b(folder|directory|dir|all files|every file|files in|list all|list the files)\b",
    re.IGNORECASE,
)
LIST_ONLY = re.compile(
    r"\b(list|show|what files|which files)\b",
    re.IGNORECASE,
)
READ_OR_USE = re.compile(
    r"\b(read|open|contents?|integrat\w*|combine|merge|convert|create|write|use)\b",
    re.IGNORECASE,
)


class FileReaderAgent:
    """Read a user-specified file or folder after Python access checks."""

    def __init__(
        self,
        client: GeminiClient | None = None,
        confirm_read: ConfirmRead | None = None,
    ):
        self.client = client or GeminiClient()
        self.intent_analyzer = IntentAnalyzer(client=self.client)
        self.access_gate = FileAccessGate(confirm_read=confirm_read)
        self.content_reader = FileContentReader()

    def read_file(
        self,
        user_message: str,
        summary: str = "",
        history: list[dict] | None = None,
        previous_results: list[dict] | None = None,
        flow_status: dict | None = None,
    ) -> dict:
        history = history or []
        current_paths = self.access_gate.split_read_and_write_paths(
            user_message,
            history=[],
        )
        named_folders = self.access_gate.resolve_named_folders(user_message, history)
        files = list(current_paths["files"] or [])
        folders = list(current_paths["folders"] or [])
        if not files and not folders and named_folders["matches"]:
            folders = named_folders["matches"]
        elif not files and not folders and not named_folders["names"]:
            history_paths = self.access_gate.split_read_and_write_paths(
                user_message,
                history,
            )
            files = list(history_paths["files"] or [])
            folders = list(history_paths["folders"] or [])

        folder_request = self._is_folder_request(user_message, folders)
        named_paths = self.access_gate.extract_user_paths(user_message, history=[])

        if named_folders["names"] and not folders:
            if not named_folders["parents"]:
                return self._clarification(
                    "Please provide the full path of the folder you want me to use."
                )
            if named_folders["missing"]:
                parent_text = ", ".join(named_folders["parents"])
                missing_text = ", ".join(named_folders["missing"])
                return self._error_response(
                    f"I could not find the folder {missing_text} inside {parent_text}."
                )
            if len(named_folders["matches"]) > 1:
                return self._clarification(
                    "I found more than one matching folder. Which folder should I use?\n"
                    + "\n".join(named_folders["matches"])
                )

        if folder_request or folders:
            if named_paths and not folders and not files:
                return self._error_response(
                    "The given path was not found as a file or folder: "
                    + ", ".join(named_paths)
                )
            return self._handle_folder_request(user_message, files, folders)

        if files:
            return self._handle_file_request(files)

        try:
            extracted_intent = self.intent_analyzer.analyze(
                user_message=user_message,
                summary=summary,
                history=history,
                previous_results=previous_results or [],
                flow_status=flow_status or {},
            )
        except Exception as error:
            return self._error_response(f"File-read intent analysis failed: {error}")

        intent = extracted_intent.get("intent")
        if intent == "no_read_needed":
            return {
                "success": True,
                "agent": "file_reader",
                "status": "no_read_needed",
                "file_path": None,
                "content": None,
            }

        question = extracted_intent.get("clarification_question")
        if intent == "clarification_needed" and isinstance(question, str) and question.strip():
            return self._clarification(question.strip())

        return self._clarification(
            "Please provide the full path of the file or folder you want me to read."
        )

    def _handle_folder_request(
        self,
        user_message: str,
        files: list[str],
        folders: list[str],
    ) -> dict:
        if files and folders:
            return self._clarification(
                "I found both a file path and a folder path. Which one should I use?\n"
                + "\n".join([*folders, *files])
            )
        if len(folders) > 1:
            return self._clarification(
                "I found more than one folder. Which folder should I use?\n"
                + "\n".join(folders)
            )
        if not folders:
            return self._clarification(
                "Please provide the full path of the folder you want me to use."
            )

        try:
            folder = self.access_gate.resolve_readable_folder(folders[0])
            if self._is_list_only(user_message):
                listing = self.access_gate.format_folder_listing(folder)
                entries = self.access_gate.list_folder_entries(folder)
                return {
                    "success": True,
                    "agent": "file_reader",
                    "status": "folder_listed",
                    "file_path": str(folder),
                    "file_name": folder.name,
                    "file_names": entries["files"],
                    "content": listing,
                }
            return self._read_folder_files(folder)
        except (FileAccessError, ValueError, OSError) as error:
            return self._error_response(str(error))

    def _read_folder_files(self, folder) -> dict:
        file_paths = self.access_gate.list_folder_files(folder)
        listing = self.access_gate.format_folder_listing(folder)
        if not file_paths:
            return {
                "success": True,
                "agent": "file_reader",
                "status": "folder_listed",
                "file_path": str(folder),
                "file_name": folder.name,
                "file_names": [],
                "content": listing + "\n\nNo files were found in this folder.",
            }

        sections = [f"# Folder: {folder}"]
        read_names: list[str] = []
        skipped: list[str] = []
        total_bytes = 0

        for path in file_paths:
            if not self.content_reader.can_read(path):
                skipped.append(f"{path.name} (unsupported file type)")
                continue
            try:
                resolved = self.access_gate.resolve_readable_file(str(path))
                size = resolved.stat().st_size
                if total_bytes + size > settings.FILE_READ_MAX_BYTES * 5:
                    skipped.append(f"{resolved.name} (folder read limit reached)")
                    continue
                content = self.content_reader.read(resolved)
            except (FileAccessError, ValueError, OSError) as error:
                skipped.append(f"{path.name} ({error})")
                continue

            if not isinstance(content, str) or not content.strip():
                skipped.append(f"{path.name} (no readable text)")
                continue

            total_bytes += size
            read_names.append(resolved.name)
            sections.append(f"# File: {resolved.name}\n{content.rstrip()}")

        if not read_names:
            return self._error_response(
                "No readable files were found in "
                f"{folder}."
                + (f" Skipped: {', '.join(skipped)}" if skipped else "")
            )

        if skipped:
            sections.append("# Skipped files\n" + "\n".join(f"- {item}" for item in skipped))

        return {
            "success": True,
            "agent": "file_reader",
            "status": "folder_read",
            "file_path": str(folder),
            "file_name": folder.name,
            "file_names": read_names,
            "content": "\n\n".join(sections),
        }

    def _handle_file_request(self, paths: list[str]) -> dict:
        if len(paths) > 1:
            return self._clarification(
                "I found more than one path. Which file should I read?\n"
                + "\n".join(paths)
            )

        try:
            resolved = self.access_gate.resolve_readable_file(paths[0])
            content = self.content_reader.read(resolved)
        except (FileAccessError, ValueError, OSError) as error:
            return self._error_response(str(error))

        if not isinstance(content, str) or not content.strip():
            return self._error_response(f"No readable text was found in {resolved}.")

        return {
            "success": True,
            "agent": "file_reader",
            "status": "file_read",
            "file_path": str(resolved),
            "file_name": resolved.name,
            "file_names": [resolved.name],
            "content": content,
        }

    @staticmethod
    def _is_folder_request(user_message: str, folders: list[str]) -> bool:
        if folders:
            return True
        return bool(FOLDER_REQUEST.search(user_message or ""))

    @staticmethod
    def _is_list_only(user_message: str) -> bool:
        text = user_message or ""
        return bool(LIST_ONLY.search(text)) and not READ_OR_USE.search(text)

    @staticmethod
    def _clarification(question: str) -> dict:
        return {
            "success": True,
            "agent": "file_reader",
            "status": "clarification_needed",
            "clarification_question": question,
            "file_path": None,
            "content": None,
        }

    @staticmethod
    def _error_response(error: str) -> dict:
        return {
            "success": False,
            "agent": "file_reader",
            "error": error,
            "file_path": None,
            "content": None,
        }
