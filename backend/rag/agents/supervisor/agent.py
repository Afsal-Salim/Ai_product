from __future__ import annotations

import json
import re

from backend.rag.client import GeminiClient
from backend.rag.prompts import BASIC_RESPONSE_STRUCTURE
from backend.rag.agents.code_creator.agent import CodeCreatorAgent
from backend.rag.agents.database_agent.agent import DatabaseAgent
from backend.rag.agents.file_generator.agent import DocGeneratorAgent
from backend.rag.agents.file_reader.agent import FileReaderAgent
from backend.rag.file_access import ConfirmRead, ConfirmWrite, FileAccessGate
from backend.rag.agents.supervisor.prompts import (
    SUPERVISOR_DECISION_PROMPT,
    SUPERVISOR_FINAL_ANSWER_PROMPT,
)


ALLOWED_ACTIONS = {
    "database_agent",
    "code_creator",
    "file_generator",
    "file_reader",
}

MAX_STEPS = 4

ACTION_STATUS = {
    "database_agent": "Looking up the requested data",
    "code_creator": "Generating code",
    "file_generator": "Creating the file",
    "file_reader": "Reading the file or folder",
}


class Supervisor:
    """Decide the next agent, pass needed data, and return the final answer."""

    def __init__(
        self,
        client: GeminiClient | None = None,
        confirm_read: ConfirmRead | None = None,
        confirm_write: ConfirmWrite | None = None,
    ):
        self.client = client or GeminiClient()
        self.database_agent = DatabaseAgent()
        self.code_creator = CodeCreatorAgent(client=self.client)
        self.file_generator = DocGeneratorAgent(
            client=self.client,
            confirm_write=confirm_write,
        )
        self.file_reader = FileReaderAgent(
            client=self.client,
            confirm_read=confirm_read,
        )
        self.file_access = FileAccessGate()

    def run(
        self,
        user_message: str,
        summary: str = "",
        history: list[dict] | None = None,
    ) -> dict:
        final_event = {
            "success": True,
            "response": "",
            "steps": [],
        }
        for event in self.run_stream(user_message, summary, history):
            if event.get("type") == "final":
                final_event = {
                    "success": True,
                    "response": event.get("response") or "",
                    "steps": event.get("steps") or [],
                }
        return final_event

    def run_stream(
        self,
        user_message: str,
        summary: str = "",
        history: list[dict] | None = None,
    ):
        history = history or []
        user_message = self._effective_user_message(user_message, history)
        steps: list[dict] = []

        for _ in range(MAX_STEPS):
            yield {"type": "status", "message": "Deciding the next step"}
            decision = self._decide(user_message, summary, history, steps)
            decision = self._require_current_file_work(
                user_message,
                history,
                steps,
                decision,
            )
            decision = self._require_followup_after_read(
                user_message,
                steps,
                decision,
            )
            yield {
                "type": "decision",
                "needs_action": decision.get("needs_action"),
                "action": decision.get("action"),
                "reason": decision.get("reason"),
                "inputs": decision.get("inputs") or {},
                "response": decision.get("response"),
            }

            if not decision.get("needs_action"):
                yield from self._finish_stream(
                    user_message=user_message,
                    summary=summary,
                    history=history,
                    steps=steps,
                    final_answer=decision.get("response"),
                )
                return

            action = decision.get("action")
            if action not in ALLOWED_ACTIONS:
                break

            if self._action_already_succeeded(steps, action):
                yield from self._finish_stream(
                    user_message=user_message,
                    summary=summary,
                    history=history,
                    steps=steps,
                    final_answer=None,
                )
                return

            previous_results, flow_status = self._flow_context(action, steps)
            yield {
                "type": "status",
                "message": (
                    f"Step {flow_status['step_number']}: "
                    f"{ACTION_STATUS.get(action, 'Working on the next step')}"
                ),
            }
            yield {
                "type": "flow_status",
                "flow_status": flow_status,
                "previous_agents": flow_status["completed_agents"],
            }
            step = self._execute(
                action=action,
                user_message=user_message,
                summary=summary,
                history=history,
                steps=steps,
                inputs=decision.get("inputs") or {},
                previous_results=previous_results,
                flow_status=flow_status,
            )
            step["step_number"] = flow_status["step_number"]
            step["flow_status"] = flow_status
            steps.append(step)
            yield self._agent_result_event(step)

            if step.get("success") and step.get("file_path"):
                yield from self._finish_stream(
                    user_message=user_message,
                    summary=summary,
                    history=history,
                    steps=steps,
                    final_answer=self._completed_result(steps),
                )
                return

            if step.get("action") == "file_generator" and step.get("error"):
                yield from self._finish_stream(
                    user_message=user_message,
                    summary=summary,
                    history=history,
                    steps=steps,
                    final_answer=step["error"],
                )
                return

            if step.get("clarification_question"):
                yield from self._finish_stream(
                    user_message=user_message,
                    summary=summary,
                    history=history,
                    steps=steps,
                    final_answer=step["clarification_question"],
                )
                return

            if step.get("action") == "file_reader" and step.get("error"):
                yield from self._finish_stream(
                    user_message=user_message,
                    summary=summary,
                    history=history,
                    steps=steps,
                    final_answer=step["error"],
                )
                return

        yield from self._finish_stream(
            user_message=user_message,
            summary=summary,
            history=history,
            steps=steps,
            final_answer=None,
        )

    def _decide(
        self,
        user_message: str,
        summary: str,
        history: list[dict],
        steps: list[dict],
    ) -> dict:
        context = {
            "current_message": user_message,
            "conversation_summary": summary,
            "recent_history": history[-10:],
            "completed_steps": self._public_steps(steps),
            "available_agents": sorted(ALLOWED_ACTIONS),
        }

        chat = self.client.create_chat(
            system_prompt=SUPERVISOR_DECISION_PROMPT,
            history=[],
            temperature=0.2,
            max_output_tokens=1024,
        )
        try:
            response = self.client.send_message(
                chat,
                json.dumps(context, ensure_ascii=False, default=str),
            )
        except Exception as error:
            if steps and self._completed_result(steps):
                return {"needs_action": False, "action": None, "inputs": {}, "response": None}
            raise error
        return self._parse_decision(response.text)

    def _require_current_file_work(
        self,
        user_message: str,
        history: list[dict],
        steps: list[dict],
        decision: dict,
    ) -> dict:
        if steps or decision.get("needs_action"):
            return decision

        current_paths = self.file_access.split_read_and_write_paths(
            user_message,
            history=[],
        )
        readable_files = list(current_paths["files"] or [])
        readable_folders = list(current_paths["folders"] or [])
        if (
            not readable_files
            and not readable_folders
            and (
                self._asks_for_folder_work(user_message)
                or self._asks_to_use_code(user_message)
                or self._asks_to_create_file(user_message)
            )
        ):
            history_paths = self.file_access.split_read_and_write_paths(
                user_message,
                history,
            )
            readable_files = list(history_paths["files"] or [])
            readable_folders = list(history_paths["folders"] or [])

        if len(readable_files) == 1 or readable_folders or self._asks_for_folder_work(
            user_message
        ):
            return {
                "needs_action": True,
                "action": "file_reader",
                "reason": "The current message names a file or folder that must be read for this request.",
                "inputs": {},
                "response": None,
            }
        return decision

    def _require_followup_after_read(
        self,
        user_message: str,
        steps: list[dict],
        decision: dict,
    ) -> dict:
        if not steps:
            return decision

        last_step = steps[-1]
        wants_code = self._asks_to_use_code(user_message)
        wants_file = self._asks_to_create_file(user_message)
        code_done = self._action_already_succeeded(steps, "code_creator")
        file_done = self._action_already_succeeded(steps, "file_generator")

        if last_step.get("action") == "code_creator" and last_step.get("success"):
            if wants_file and not file_done and last_step.get("code"):
                return {
                    "needs_action": True,
                    "action": "file_generator",
                    "reason": "The code is ready and the user asked to create a file.",
                    "inputs": {"supplied_content_from": "code_creator"},
                    "response": None,
                }
            return decision

        if last_step.get("action") != "file_reader" or not last_step.get("success"):
            return decision
        if last_step.get("status") == "folder_listed":
            return {
                "needs_action": False,
                "action": None,
                "reason": "The folder listing is ready.",
                "inputs": {},
                "response": last_step.get("content"),
            }
        if last_step.get("status") not in {"file_read", "folder_read"}:
            return decision

        if wants_code and not code_done:
            return {
                "needs_action": True,
                "action": "code_creator",
                "reason": "The files were read and the request needs code from that content.",
                "inputs": {"existing_code_from": "file_reader"},
                "response": None,
            }
        if wants_file and code_done and not file_done:
            return {
                "needs_action": True,
                "action": "file_generator",
                "reason": "The code is ready and the user asked to create a file.",
                "inputs": {"supplied_content_from": "code_creator"},
                "response": None,
            }
        if wants_file and not wants_code and not file_done:
            return {
                "needs_action": True,
                "action": "file_generator",
                "reason": "The files were read and the user asked to create a file.",
                "inputs": {"supplied_content_from": "file_reader"},
                "response": None,
            }
        return decision

    def _execute(
        self,
        action: str,
        user_message: str,
        summary: str,
        history: list[dict],
        steps: list[dict],
        inputs: dict,
        previous_results: list[dict],
        flow_status: dict,
    ) -> dict:
        if action == "database_agent":
            return self._run_database(
                user_message, summary, history, previous_results, flow_status
            )
        if action == "code_creator":
            return self._run_code_creator(
                user_message,
                summary,
                history,
                steps,
                inputs,
                previous_results,
                flow_status,
            )
        if action == "file_generator":
            return self._run_file_generator(
                user_message,
                summary,
                history,
                steps,
                inputs,
                previous_results,
                flow_status,
            )
        if action == "file_reader":
            return self._run_file_reader(
                user_message, summary, history, previous_results, flow_status
            )
        return {
            "action": action,
            "success": False,
            "error": f"Unsupported action: {action}",
        }

    def _run_database(
        self,
        user_message: str,
        summary: str,
        history: list[dict],
        previous_results: list[dict],
        flow_status: dict,
    ) -> dict:
        result = self.database_agent.db_data_retriever(
            user_message=user_message,
            summary=summary,
            history=history,
            previous_results=previous_results,
            flow_status=flow_status,
        )
        data = result.get("data") or []
        return {
            "action": "database_agent",
            "success": bool(result.get("success")),
            "retrieval_required": result.get("retrieval_required"),
            "row_count": len(data),
            "rows": data[:5],
            "sql": result.get("sql"),
            "explanation": result.get("explanation"),
            "clarification_question": result.get("clarification_question"),
            "error": result.get("error"),
            "full_data": data,
        }

    def _run_code_creator(
        self,
        user_message: str,
        summary: str,
        history: list[dict],
        steps: list[dict],
        inputs: dict,
        previous_results: list[dict],
        flow_status: dict,
    ) -> dict:
        existing_source = inputs.get("existing_code_from") or "code_creator"
        existing_code = self._resolve_text_input(
            steps,
            existing_source,
            key="code",
        )
        if not existing_code and existing_source == "file_reader":
            existing_code = self._resolve_text_input(
                steps,
                "file_reader",
                key="content",
            )
        if not existing_code:
            existing_code = self._latest_previous_text(previous_results)
        result = self.code_creator.generate_code(
            user_message=user_message,
            summary=summary,
            history=history,
            existing_code=existing_code,
            previous_results=previous_results,
            flow_status=flow_status,
        )
        return {
            "action": "code_creator",
            "success": bool(result.get("success")),
            "status": result.get("status"),
            "language": result.get("language"),
            "code": result.get("code"),
            "explanation": result.get("explanation"),
            "clarification_question": result.get("clarification_question"),
            "error": result.get("error"),
        }

    def _run_file_generator(
        self,
        user_message: str,
        summary: str,
        history: list[dict],
        steps: list[dict],
        inputs: dict,
        previous_results: list[dict],
        flow_status: dict,
    ) -> dict:
        document_source = inputs.get("document_data_from")
        supplied_source = inputs.get("supplied_content_from")

        if not document_source and not supplied_source:
            if self._latest_value(steps, "code_creator", "code"):
                supplied_source = "code_creator"
            elif self._latest_value(steps, "file_reader", "content"):
                supplied_source = "file_reader"
            elif self._latest_value(steps, "database_agent", "full_data"):
                document_source = "database_agent"

        document_data = self._resolve_rows_input(steps, document_source)
        if not document_data:
            document_data = self._latest_previous_rows(previous_results)
        supplied_content = self._resolve_text_input(
            steps,
            supplied_source,
            key="code",
        )
        if not supplied_content and supplied_source == "file_reader":
            supplied_content = self._resolve_text_input(
                steps,
                "file_reader",
                key="content",
            )
        language = inputs.get("language") or self._latest_value(
            steps, "code_creator", "language"
        )
        output_format = inputs.get("output_format")

        result = self.file_generator.generate_doc(
            user_message=user_message,
            summary=summary,
            history=history,
            document_data=document_data,
            supplied_content=supplied_content,
            output_format=output_format,
            language=language,
            previous_results=previous_results,
            flow_status=flow_status,
        )
        return {
            "action": "file_generator",
            "success": bool(result.get("success")),
            "status": result.get("status"),
            "output_format": result.get("output_format"),
            "file_name": result.get("file_name"),
            "file_path": result.get("file_path"),
            "clarification_question": result.get("clarification_question"),
            "error": result.get("error"),
        }

    def _run_file_reader(
        self,
        user_message: str,
        summary: str,
        history: list[dict],
        previous_results: list[dict],
        flow_status: dict,
    ) -> dict:
        result = self.file_reader.read_file(
            user_message=user_message,
            summary=summary,
            history=history,
            previous_results=previous_results,
            flow_status=flow_status,
        )
        return {
            "action": "file_reader",
            "success": bool(result.get("success")),
            "status": result.get("status"),
            "file_name": result.get("file_name"),
            "file_names": result.get("file_names") or [],
            "read_path": result.get("file_path"),
            "content": result.get("content"),
            "clarification_question": result.get("clarification_question"),
            "error": result.get("error"),
        }

    def _finish_stream(
        self,
        user_message: str,
        summary: str,
        history: list[dict],
        steps: list[dict],
        final_answer: str | None,
    ):
        if isinstance(final_answer, str) and final_answer.strip():
            response = final_answer.strip()
            yield {"type": "token", "text": response}
            yield {"type": "final", "response": response, "steps": self._public_steps(steps)}
            return

        completed = self._completed_result(steps)
        if completed:
            yield {"type": "token", "text": completed}
            yield {"type": "final", "response": completed, "steps": self._public_steps(steps)}
            return

        parts: list[str] = []
        for chunk in self._compose_answer_stream(
            user_message, summary, history, steps
        ):
            parts.append(chunk)
            yield {"type": "token", "text": chunk}

        response = "".join(parts).strip()
        yield {
            "type": "final",
            "response": response,
            "steps": self._public_steps(steps),
        }

    def _compose_answer_stream(
        self,
        user_message: str,
        summary: str,
        history: list[dict],
        steps: list[dict],
    ):
        if not steps:
            chat = self.client.create_chat(
                system_prompt=BASIC_RESPONSE_STRUCTURE,
                history=GeminiClient.build_history(history),
                max_output_tokens=2048,
            )
            yield from self.client.stream_text(chat, user_message)
            return

        context = {
            "current_message": user_message,
            "conversation_summary": summary,
            "completed_steps": self._answer_steps(steps),
        }
        chat = self.client.create_chat(
            system_prompt=SUPERVISOR_FINAL_ANSWER_PROMPT,
            history=[],
            temperature=0.3,
            max_output_tokens=2048,
        )
        yield from self.client.stream_text(
            chat,
            json.dumps(context, ensure_ascii=False, default=str),
        )

    @staticmethod
    def _completed_result(steps: list[dict]) -> str | None:
        parts = []
        file_path = None
        code = None
        rows = None
        read_path = None
        content = None

        for step in steps:
            if step.get("file_path"):
                file_path = step["file_path"]
            if step.get("code"):
                code = step["code"]
            if step.get("retrieval_required") and step.get("full_data") is not None:
                rows = step.get("full_data") or []
            if step.get("read_path"):
                read_path = step["read_path"]
            if step.get("content"):
                content = step["content"]

        if file_path:
            parts.append(f"I created the file at {file_path}.")
        elif code:
            parts.append(code)
        elif rows:
            parts.append(f"Retrieved {len(rows)} rows:\n{rows}")
        elif read_path and content:
            parts.append(f"I read {read_path}.\n\n{content}")

        return "\n\n".join(parts) if parts else None

    def _agent_result_event(self, step: dict) -> dict:
        event = {
            "type": "agent_result",
            "agent": step.get("action"),
            "success": step.get("success"),
        }

        if step.get("clarification_question"):
            event["clarification_question"] = step["clarification_question"]
        if step.get("error"):
            event["error"] = step["error"]
        if step.get("code"):
            event["language"] = step.get("language")
            event["code"] = step["code"]
        if step.get("retrieval_required") and step.get("full_data") is not None:
            rows = step.get("full_data") or []
            event["row_count"] = len(rows)
            event["rows"] = rows[:20]
        if step.get("file_path"):
            event["file_path"] = step["file_path"]
            event["output_format"] = step.get("output_format")
        if step.get("read_path"):
            event["read_path"] = step["read_path"]
            event["content"] = step.get("content")
            event["file_names"] = step.get("file_names") or []
        if step.get("status"):
            event["status"] = step["status"]
        if step.get("step_number"):
            event["step_number"] = step["step_number"]
        if step.get("flow_status"):
            event["flow_status"] = step["flow_status"]

        return event

    @staticmethod
    def _parse_decision(response_text: str) -> dict:
        cleaned = response_text.strip()
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        result = json.loads(cleaned)

        if not isinstance(result, dict):
            raise ValueError("Supervisor decision must return a JSON object.")

        needs_action = result.get("needs_action")
        if isinstance(needs_action, str):
            needs_action = needs_action.strip().lower() == "true"
        result["needs_action"] = bool(needs_action)

        if result["needs_action"]:
            action = result.get("action")
            if action not in ALLOWED_ACTIONS:
                raise ValueError(f"Invalid supervisor action: {action}")
        else:
            result["action"] = None

        if not isinstance(result.get("inputs"), dict):
            result["inputs"] = {}

        return result

    def _resolve_text_input(
        self,
        steps: list[dict],
        source_action: str | None,
        key: str,
    ) -> str | None:
        if not source_action:
            return None
        value = self._latest_value(steps, source_action, key)
        return value if isinstance(value, str) and value.strip() else None

    def _resolve_rows_input(
        self,
        steps: list[dict],
        source_action: str | None,
    ) -> list[dict]:
        if not source_action:
            return []
        value = self._latest_value(steps, source_action, "full_data")
        return value if isinstance(value, list) else []

    @staticmethod
    def _action_already_succeeded(steps: list[dict], action: str) -> bool:
        return any(
            step.get("action") == action and step.get("success")
            for step in steps
        )

    @staticmethod
    def _latest_step(steps: list[dict], action: str) -> dict | None:
        for step in reversed(steps):
            if step.get("action") == action:
                return step
        return None

    def _latest_value(self, steps: list[dict], action: str, key: str):
        step = self._latest_step(steps, action)
        if not step:
            return None
        return step.get(key)

    @staticmethod
    def _public_step(step: dict) -> dict:
        public = {
            key: value
            for key, value in step.items()
            if key not in {"full_data", "code", "content"}
        }
        code = step.get("code")
        if isinstance(code, str) and code:
            public["code_available"] = True
            public["code_preview"] = code[:400]
        content = step.get("content")
        if isinstance(content, str) and content:
            public["content_available"] = True
            public["content_preview"] = content[:400]
        return public

    def _flow_context(
        self,
        action: str,
        steps: list[dict],
    ) -> tuple[list[dict], dict]:
        previous_results = self._answer_steps(steps)
        flow_status = {
            "step_number": len(steps) + 1,
            "max_steps": MAX_STEPS,
            "current_agent": action,
            "completed_agents": [step.get("action") for step in steps],
            "previous_step_count": len(steps),
        }
        return previous_results, flow_status

    @staticmethod
    def _latest_previous_text(previous_results: list[dict]) -> str | None:
        for step in reversed(previous_results):
            for key in ("code", "content"):
                value = step.get(key)
                if isinstance(value, str) and value.strip():
                    return value
        return None

    @staticmethod
    def _latest_previous_rows(previous_results: list[dict]) -> list[dict]:
        for step in reversed(previous_results):
            rows = step.get("rows")
            if isinstance(rows, list) and rows:
                return rows
        return []

    @staticmethod
    def _asks_for_folder_work(user_message: str) -> bool:
        text = (user_message or "").lower()
        return any(
            phrase in text
            for phrase in (
                "folder",
                "directory",
                "all files",
                "every file",
                "files in",
                "list all",
                "list the files",
            )
        )

    @staticmethod
    def _asks_to_use_code(user_message: str) -> bool:
        text = (user_message or "").lower()
        return any(
            phrase in text
            for phrase in (
                "integrat",
                "combine",
                "merge",
                "convert",
                "rewrite",
                "modify",
                "generate code",
                "write code",
                "java code",
                "python code",
                "return the code",
                "write a java",
                "write a python",
            )
        )

    @staticmethod
    def _asks_to_create_file(user_message: str) -> bool:
        text = (user_message or "").lower()
        return any(
            phrase in text
            for phrase in (
                "create a new file",
                "create a file",
                "save a file",
                "save the file",
                "write a file",
                "new file",
                "in path",
                "path at",
                "save at",
                "write a java",
                "write a python",
            )
        )

    @staticmethod
    def _effective_user_message(user_message: str, history: list[dict]) -> str:
        rejection = (user_message or "").strip().lower()
        if rejection not in {"no", "nope", "wrong", "neither"}:
            return user_message

        last_assistant = ""
        for message in reversed(history or []):
            if isinstance(message, dict) and message.get("role") == "assistant":
                last_assistant = (message.get("content") or "").lower()
                break
        if not any(
            phrase in last_assistant
            for phrase in (
                "which one should i use",
                "which file",
                "which folder",
                "which path",
            )
        ):
            return user_message

        for message in reversed(history or []):
            if not isinstance(message, dict) or message.get("role") != "user":
                continue
            previous = (message.get("content") or "").strip()
            if previous and previous.lower() not in {"no", "nope", "wrong", "neither"}:
                return previous
        return user_message

    def _public_steps(self, steps: list[dict]) -> list[dict]:
        return [self._public_step(step) for step in steps]

    @staticmethod
    def _answer_steps(steps: list[dict]) -> list[dict]:
        answer_steps = []
        for step in steps:
            public = {
                key: value
                for key, value in step.items()
                if key != "full_data"
            }
            if step.get("full_data") is not None:
                public["rows"] = step.get("full_data")
            answer_steps.append(public)
        return answer_steps
