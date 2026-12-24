from __future__ import annotations

import re
import os
from collections.abc import Callable
from pathlib import Path

from backend.rag.config import settings


ConfirmRead = Callable[[str], bool]
ConfirmWrite = Callable[[str], bool]

QUOTED_PATH = re.compile(r"""['"]([^'"]+)['"]""")
PATH_CANDIDATE = re.compile(
    r"(?:~|/|\./|\.\./)[^\s,;]+|[A-Za-z]:\\[^\s,;]+|[\w.-]+(?:/[\w./-]+)+"
)
FOLDER_NAME = re.compile(
    r"\b(?:the\s+)?([A-Za-z0-9._-]+)\s+(?:folder|directory|dir)\b"
    r"|\b(?:folder|directory|dir)\s+(?:named\s+|called\s+)?([A-Za-z0-9._-]+)\b",
    re.IGNORECASE,
)
IGNORED_FOLDER_NAMES = {
    "a", "an", "the", "this", "that", "these", "those", "it", "inside",
    "all", "any", "my", "your", "our", "home", "current", "same",
}


class FileAccessError(ValueError):
    """Raised when a file action is blocked by policy or permission."""


def os_access_writable(path: Path) -> bool:
    return os.access(path, os.W_OK)


class FileAccessGate:
    """Python-owned checks for reading files. The model cannot grant access."""

    def __init__(
        self,
        confirm_read: ConfirmRead | None = None,
        confirm_write: ConfirmWrite | None = None,
    ):
        self.confirm_read = confirm_read
        self.confirm_write = confirm_write
        self.default_dir = settings.GENERATED_DOCUMENTS_DIR.resolve()
        self._granted_folders: set[Path] = set()

    def extract_user_paths(
        self,
        user_message: str,
        history: list[dict] | None = None,
    ) -> list[str]:
        texts = [user_message or ""]
        for message in reversed(history or []):
            if isinstance(message, dict) and message.get("role") == "user":
                texts.append(message.get("content") or "")

        found: list[str] = []
        for text in texts:
            for match in QUOTED_PATH.findall(text):
                self._add_candidate(found, match)
            unquoted = QUOTED_PATH.sub(" ", text)
            for match in PATH_CANDIDATE.findall(unquoted):
                self._add_candidate(found, match)
            if found:
                break
        return found

    def extract_readable_files(
        self,
        user_message: str,
        history: list[dict] | None = None,
    ) -> list[str]:
        files: list[str] = []
        for raw_path in self.extract_user_paths(user_message, history):
            path = Path(raw_path).expanduser()
            if not path.is_absolute():
                path = Path.cwd() / path
            try:
                resolved = path.resolve()
            except OSError:
                continue
            if resolved.exists() and resolved.is_file():
                resolved_text = str(resolved)
                if resolved_text not in files:
                    files.append(resolved_text)
        return files

    def extract_readable_folders(
        self,
        user_message: str,
        history: list[dict] | None = None,
    ) -> list[str]:
        folders: list[str] = []
        for raw_path in self.extract_user_paths(user_message, history):
            path = Path(raw_path).expanduser()
            if not path.is_absolute():
                path = Path.cwd() / path
            try:
                resolved = path.resolve()
            except OSError:
                continue
            if resolved.exists() and resolved.is_dir():
                resolved_text = str(resolved)
                if resolved_text not in folders:
                    folders.append(resolved_text)
        return folders

    def extract_folder_names(self, user_message: str) -> list[str]:
        names: list[str] = []
        for match in FOLDER_NAME.finditer(user_message or ""):
            name = next((part for part in match.groups() if part), "")
            cleaned = name.strip().strip("'\"")
            if not cleaned or cleaned.lower() in IGNORED_FOLDER_NAMES:
                continue
            if cleaned not in names:
                names.append(cleaned)
        return names

    def resolve_named_folders(
        self,
        user_message: str,
        history: list[dict] | None = None,
    ) -> dict[str, list[str]]:
        names = self.extract_folder_names(user_message)
        parents = self.extract_readable_folders("", history)
        matches: list[str] = []
        missing: list[str] = []
        if not names:
            return {"names": [], "parents": parents, "matches": [], "missing": []}

        for name in names:
            found_for_name = False
            for parent in parents:
                child = Path(parent) / name
                try:
                    resolved = child.resolve()
                except OSError:
                    continue
                if resolved.exists() and resolved.is_dir():
                    found_for_name = True
                    resolved_text = str(resolved)
                    if resolved_text not in matches:
                        matches.append(resolved_text)
            if not found_for_name:
                missing.append(name)
        return {
            "names": names,
            "parents": parents,
            "matches": matches,
            "missing": missing,
        }

    def split_read_and_write_paths(
        self,
        user_message: str,
        history: list[dict] | None = None,
    ) -> dict[str, list[str] | str | None]:
        files = self.extract_readable_files(user_message, history)
        folders = self.extract_readable_folders(user_message, history)
        destination = None
        try:
            destination = self.extract_write_destination(user_message, history)
        except FileAccessError:
            destination = None

        destination_resolved = self._resolve_existing_path(destination) if destination else None
        source_folders: list[str] = []
        for folder in folders:
            if destination_resolved and folder == destination_resolved:
                continue
            if destination and self._asks_to_save_in_folder(user_message, folder):
                continue
            source_folders.append(folder)

        if (
            files
            and source_folders
            and self._asks_to_save_in_folder(user_message, source_folders[0])
        ):
            source_folders = []

        return {
            "files": files,
            "folders": source_folders,
            "destination": destination,
        }

    def extract_write_destination(
        self,
        user_message: str,
        history: list[dict] | None = None,
    ) -> str | None:
        readable = set(self.extract_readable_files(user_message, history))
        source_folders = set(self.extract_readable_folders(user_message, history))
        destinations: list[str] = []
        for raw_path in self.extract_user_paths(user_message, history):
            path = Path(raw_path).expanduser()
            if not path.is_absolute():
                path = Path.cwd() / path
            try:
                resolved = path.resolve()
            except OSError:
                resolved = path
            resolved_text = str(resolved)
            if resolved_text in readable:
                continue
            if resolved_text in source_folders and not self._asks_to_save_in_folder(
                user_message,
                raw_path,
            ):
                continue
            if resolved_text not in destinations:
                destinations.append(raw_path)
        if len(destinations) == 1:
            return destinations[0]
        if len(destinations) > 1:
            raise FileAccessError(
                "I found more than one save path. Please give one full save path."
            )
        return None

    def resolve_writable_file(self, destination: str, file_name: str) -> Path:
        if not settings.FILE_ALLOW_WRITE:
            raise FileAccessError("File writing is disabled.")

        cleaned = (destination or "").strip().strip("'\"")
        if not cleaned:
            raise FileAccessError("A save path is required.")

        path = Path(cleaned).expanduser()
        if not path.is_absolute():
            path = Path.cwd() / path

        if path.exists() and path.is_dir():
            target = (path / file_name).resolve()
        elif path.suffix:
            target = path.resolve()
        else:
            target = (path / file_name).resolve()

        parent = target.parent
        inside_default = self._is_inside(target, self.default_dir)
        if not inside_default and not settings.FILE_ALLOW_OTHER_FOLDERS:
            raise FileAccessError(
                "Writing files outside the generated documents folder is disabled."
            )

        if not parent.exists():
            raise FileAccessError(
                f"Save folder does not exist: {parent}. Please give an existing folder."
            )
        if not parent.is_dir():
            raise FileAccessError(f"Save path is not a folder: {parent}")
        if not os_access_writable(parent):
            raise FileAccessError(
                f"Save folder is not writable: {parent}. Please give another path."
            )

        if target.exists():
            if not settings.FILE_ALLOW_EDIT_FILE:
                raise FileAccessError(
                    f"Editing an existing file is disabled: {target}"
                )
            self._require_write_permission(
                target,
                action="overwrite",
            )
        elif not inside_default:
            self._require_write_permission(target, action="create")

        return target

    def resolve_readable_file(self, raw_path: str) -> Path:
        if not settings.FILE_ALLOW_READ:
            raise FileAccessError("File reading is disabled.")

        cleaned = (raw_path or "").strip().strip("'\"")
        if not cleaned:
            raise FileAccessError("A file path is required.")

        path = Path(cleaned).expanduser()
        if not path.is_absolute():
            path = Path.cwd() / path

        resolved = path.resolve()
        if not resolved.exists():
            raise FileAccessError(f"File was not found: {resolved}")
        if not resolved.is_file():
            raise FileAccessError(f"Path is not a file: {resolved}")

        inside_default = self._is_inside(resolved, self.default_dir)
        if not inside_default and not settings.FILE_ALLOW_OTHER_FOLDERS:
            raise FileAccessError(
                "Reading files outside the generated documents folder is disabled."
            )

        size = resolved.stat().st_size
        if size > settings.FILE_READ_MAX_BYTES:
            raise FileAccessError(
                f"File is larger than the read limit of {settings.FILE_READ_MAX_BYTES} bytes."
            )

        if not inside_default and not self._folder_already_granted(resolved):
            self._require_read_permission(resolved)

        return resolved

    def resolve_readable_folder(self, raw_path: str) -> Path:
        if not settings.FILE_ALLOW_READ:
            raise FileAccessError("File reading is disabled.")

        cleaned = (raw_path or "").strip().strip("'\"")
        if not cleaned:
            raise FileAccessError("A folder path is required.")

        path = Path(cleaned).expanduser()
        if not path.is_absolute():
            path = Path.cwd() / path

        resolved = path.resolve()
        if not resolved.exists():
            raise FileAccessError(f"Folder was not found: {resolved}")
        if not resolved.is_dir():
            raise FileAccessError(f"Path is not a folder: {resolved}")

        inside_default = self._is_inside(resolved, self.default_dir)
        if not inside_default and not settings.FILE_ALLOW_OTHER_FOLDERS:
            raise FileAccessError(
                "Reading folders outside the generated documents folder is disabled."
            )

        if not inside_default:
            self._require_read_permission(resolved, folder=True)
            self._granted_folders.add(resolved)

        return resolved

    def list_folder_entries(self, folder: Path) -> dict[str, list[str]]:
        files: list[str] = []
        directories: list[str] = []
        try:
            entries = sorted(folder.iterdir(), key=lambda item: item.name.lower())
        except PermissionError as error:
            raise FileAccessError(
                f"The operating system denied access to list {folder}."
            ) from error
        except OSError as error:
            raise FileAccessError(f"Folder could not be listed: {folder}") from error

        for entry in entries:
            if entry.name.startswith("."):
                continue
            if entry.is_dir():
                directories.append(entry.name)
            elif entry.is_file():
                files.append(entry.name)
        return {"files": files, "directories": directories}

    def list_folder_files(self, folder: Path) -> list[Path]:
        listing = self.list_folder_entries(folder)
        return [folder / name for name in listing["files"]]

    def format_folder_listing(self, folder: Path) -> str:
        listing = self.list_folder_entries(folder)
        lines = [f"Folder: {folder}"]
        lines.append("Directories:")
        if listing["directories"]:
            lines.extend(f"- {name}" for name in listing["directories"])
        else:
            lines.append("- none")
        lines.append("Files:")
        if listing["files"]:
            lines.extend(f"- {name}" for name in listing["files"])
        else:
            lines.append("- none")
        return "\n".join(lines)

    def _folder_already_granted(self, path: Path) -> bool:
        return any(
            path == folder or self._is_inside(path, folder)
            for folder in self._granted_folders
        )

    @staticmethod
    def _asks_to_save_in_folder(user_message: str, raw_path: str) -> bool:
        text = (user_message or "").lower()
        path_text = (raw_path or "").strip().strip("'\"").lower()
        if not path_text or path_text not in text:
            return False
        return bool(
            re.search(
                r"\b(save|write|create)\b.{0,80}\b(in|to|inside|into|at|path)\b",
                text,
            )
        )

    @staticmethod
    def _resolve_existing_path(raw_path: str | None) -> str | None:
        if not raw_path:
            return None
        path = Path(raw_path).expanduser()
        if not path.is_absolute():
            path = Path.cwd() / path
        try:
            return str(path.resolve())
        except OSError:
            return str(path)

    def _require_write_permission(self, path: Path, action: str) -> None:
        verb = "overwrite" if action == "overwrite" else "create"
        prompt = (
            f"Nexus AI wants to {verb} this file:\n"
            f"  {path}\n"
            "Allow this write? [y/N]: "
        )
        if self.confirm_write is None or not self.confirm_write(prompt):
            raise FileAccessError(f"Write permission was denied for {path}.")

    def _require_read_permission(self, path: Path, folder: bool = False) -> None:
        target = "folder" if folder else "file"
        prompt = (
            f"Nexus AI wants to read this {target}:\n"
            f"  {path}\n"
            "Allow this read? [y/N]: "
        )
        if self.confirm_read is None or not self.confirm_read(prompt):
            raise FileAccessError(f"Read permission was denied for {path}.")

    @staticmethod
    def _is_inside(path: Path, root: Path) -> bool:
        try:
            path.relative_to(root)
            return True
        except ValueError:
            return False

    @staticmethod
    def _add_candidate(found: list[str], value: str) -> None:
        cleaned = value.strip().strip("'\"").rstrip(".,)")
        if cleaned and cleaned not in found:
            found.append(cleaned)
