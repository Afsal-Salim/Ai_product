from __future__ import annotations

import json
import re

from backend.rag.client import GeminiClient
from backend.rag.prompts import BASIC_RESPONSE_STRUCTURE
from backend.rag.agents.code_creator.agent import CodeCreatorAgent
from backend.rag.agents.database_agent.agent import DatabaseAgent
from backend.rag.agents.file_generator.agent import DocGeneratorAgent
from backend.rag.agents.supervisor.prompts import (
    SUPERVISOR_DECISION_PROMPT,
    SUPERVISOR_FINAL_ANSWER_PROMPT,
)


ALLOWED_ACTIONS = {
    "database_agent",
    "code_creator",
    "file_generator",
}

MAX_STEPS = 4

ACTION_STATUS = {
    "database_agent": "Looking up the requested data",
    "code_creator": "Generating code",
    "file_generator": "Creating the file",
}


class Supervisor:
    """Decide the next agent, pass needed data, and return the final answer."""

    def __init__(self, client: GeminiClient | None = None):
        self.client = client or GeminiClient()
        self.database_agent = DatabaseAgent()
        self.code_creator = CodeCreatorAgent(client=self.client)
        self.file_generator = DocGeneratorAgent(client=self.client)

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
        steps: list[dict] = []

        for _ in range(MAX_STEPS):
            yield {"type": "status", "message": "Deciding the next step"}
            decision = self._decide(user_message, summary, history, steps)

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

            yield {
                "type": "status",
                "message": ACTION_STATUS.get(action, "Working on the next step"),
            }
            step = self._execute(
                action=action,
                user_message=user_message,
                summary=summary,
                history=history,
                steps=steps,
                inputs=decision.get("inputs") or {},
            )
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

            if step.get("clarification_question"):
                yield {
                    "type": "final",
                    "response": step["clarification_question"],
                    "steps": self._public_steps(steps),
                }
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

    def _execute(
        self,
        action: str,
        user_message: str,
        summary: str,
        history: list[dict],
        steps: list[dict],
        inputs: dict,
    ) -> dict:
        if action == "database_agent":
            return self._run_database(user_message, summary, history)
        if action == "code_creator":
            return self._run_code_creator(
                user_message, summary, history, steps, inputs
            )
        if action == "file_generator":
            return self._run_file_generator(
                user_message, summary, history, steps, inputs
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
    ) -> dict:
        result = self.database_agent.db_data_retriever(
            user_message=user_message,
            summary=summary,
            history=history,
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
    ) -> dict:
        existing_code = self._resolve_text_input(
            steps,
            inputs.get("existing_code_from") or "code_creator",
            key="code",
        )
        result = self.code_creator.generate_code(
            user_message=user_message,
            summary=summary,
            history=history,
            existing_code=existing_code,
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
    ) -> dict:
        document_source = inputs.get("document_data_from")
        supplied_source = inputs.get("supplied_content_from")

        if not document_source and not supplied_source:
            if self._latest_value(steps, "code_creator", "code"):
                supplied_source = "code_creator"
            elif self._latest_value(steps, "database_agent", "full_data"):
                document_source = "database_agent"

        document_data = self._resolve_rows_input(steps, document_source)
        supplied_content = self._resolve_text_input(
            steps,
            supplied_source,
            key="code",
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
            yield {"type": "final", "response": response, "steps": self._public_steps(steps)}
            return

        completed = self._completed_result(steps)
        if completed:
            yield {"type": "final", "response": completed, "steps": self._public_steps(steps)}
            return

        yield {"type": "status", "message": "Preparing the answer"}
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

        for step in steps:
            if step.get("file_path"):
                file_path = step["file_path"]
            if step.get("code"):
                code = step["code"]
            if step.get("retrieval_required") and step.get("full_data") is not None:
                rows = step.get("full_data") or []

        if file_path:
            parts.append(f"I created the file at {file_path}.")
        if code:
            parts.append(code)
        if rows:
            parts.append(f"Retrieved {len(rows)} rows:\n{rows}")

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
        if step.get("status"):
            event["status"] = step["status"]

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
            if key not in {"full_data", "code"}
        }
        code = step.get("code")
        if isinstance(code, str) and code:
            public["code_available"] = True
            public["code_preview"] = code[:400]
        return public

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
