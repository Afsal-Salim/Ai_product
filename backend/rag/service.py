import time

from .client import GeminiClient
from .database import (
    create_conversation,
    get_conversation_history,
    get_conversation_summary,
    initialize_database,
    save_message,
    update_conversation_summary,
)
from .config import settings
from .prompts import BASIC_RESPONSE_STRUCTURE, CONVERSATION_SUMMARY_PROMPT
from .agents.supervisor.agent import Supervisor


class NexusChatService:
    def __init__(self, client: GeminiClient | None = None):
        self.client = client or GeminiClient()

    def generate_summary(self, previous_summary: str | None, new_messages: list[dict[str, str]]) -> str:
        summary_input = "Previous conversation summary:\n"
        summary_input += previous_summary or "No previous summary."
        summary_input += "\n\nNew conversation messages:\n"

        for message in new_messages:
            summary_input += f"\n{message['role'].upper()}: {message['content']}"

        chat = self.client.create_chat(
            system_prompt=CONVERSATION_SUMMARY_PROMPT,
            history=[],
            max_output_tokens=2048,
        )

        response = self.client.send_message(chat, summary_input)
        return response.text.strip()

    def process_message(self, user_input: str, conversation_id: int | None = None):
        if conversation_id is None:
            conversation_id = create_conversation(
                title=user_input[:50] or "New conversation"
            )

        previous_messages = get_conversation_history(conversation_id, limit=20)
        previous_summary = get_conversation_summary(conversation_id)

        self._debug("\n=== RAG TRACE START ===")
        self._debug(f"conversation_id: {conversation_id}")
        self._debug(f"user_input: {user_input}")

        if not self._same_unanswered_user_message(previous_messages, user_input):
            save_message(conversation_id, "user", user_input)
        else:
            previous_messages = previous_messages[:-1]

        history = GeminiClient.build_history(previous_messages)

        assistant_response = ""
        streamed_tokens = False
        completed_events: list[dict] = []
        try:
            supervisor = Supervisor(client=self.client)
            for event in supervisor.run_stream(
                user_message=user_input,
                summary=previous_summary or "",
                history=previous_messages,
            ):
                self._print_stream_event(event)
                if event.get("type") == "token":
                    streamed_tokens = True
                if event.get("type") == "agent_result":
                    completed_events.append(event)
                if event.get("type") == "final":
                    assistant_response = event.get("response") or ""
        except Exception as error:
            print(f"Warning: Supervisor failed: {error}")
            assistant_response = self._response_from_events(completed_events)
            if not assistant_response:
                chat = self.client.create_chat(
                    system_prompt=BASIC_RESPONSE_STRUCTURE,
                    history=history,
                    max_output_tokens=2048,
                )
                response = self.client.send_message(chat, user_input)
                assistant_response = response.text.strip()

        if streamed_tokens:
            print()
        elif assistant_response:
            print(f"\nNexus AI: {assistant_response}", flush=True)
        self._debug(f"assistant_response: {assistant_response}")
        save_message(conversation_id, "assistant", str(assistant_response))

        try:
            new_messages = [
                *previous_messages,
                {"role": "user", "content": user_input},
                {"role": "assistant", "content": str(assistant_response)},
            ]
            self._debug(f"new_messages: {new_messages}")

            updated_summary = self.generate_summary(previous_summary, new_messages)
            self._debug(f"generated_summary: {updated_summary}")

            if updated_summary:
                if settings.DEBUG:
                    print(f"\n📝 Updated conversation summary:\n{updated_summary}\n")
                update_conversation_summary(conversation_id, updated_summary)
        except Exception as error:
            print(f"Warning: Could not update conversation summary: {error}")

        self._debug("=== RAG TRACE END ===\n")
        return assistant_response, conversation_id

    @staticmethod
    def _same_unanswered_user_message(messages: list[dict], user_input: str) -> bool:
        return bool(
            messages
            and messages[-1].get("role") == "user"
            and messages[-1].get("content") == user_input
        )

    @staticmethod
    def _response_from_events(events: list[dict]) -> str:
        parts = []
        for event in events:
            if event.get("file_path"):
                parts.append(f"I created the file at {event['file_path']}.")
            if event.get("code"):
                parts.append(event["code"])
            if event.get("rows"):
                parts.append(
                    f"Retrieved {event.get('row_count', len(event['rows']))} rows:\n{event['rows']}"
                )
        return "\n\n".join(parts)

    @staticmethod
    def _debug(message: str) -> None:
        if settings.DEBUG:
            print(message)

    @staticmethod
    def _print_stream_event(event: dict) -> None:
        event_type = event.get("type")

        if event_type == "status":
            print(f"\n… {event.get('message')}", flush=True)
            return

        if event_type == "agent_result":
            agent = event.get("agent")
            if event.get("error"):
                print(f"\n{agent} failed: {event['error']}", flush=True)
                return
            if event.get("clarification_question"):
                print(f"\n{event['clarification_question']}", flush=True)
                return
            if event.get("code"):
                language = event.get("language") or "text"
                print(f"\nCode ready ({language}):", flush=True)
                print(event["code"], flush=True)
                return
            if event.get("rows") is not None:
                print(
                    f"\nData ready ({event.get('row_count', 0)} rows):",
                    flush=True,
                )
                print(event["rows"], flush=True)
                return
            if event.get("file_path"):
                print(f"\nFile ready: {event['file_path']}", flush=True)
                return
            if event.get("status"):
                print(f"\n{agent}: {event['status']}", flush=True)
            return

        if event_type == "token":
            print(event.get("text") or "", end="", flush=True)

    def start_chat(self):
        initialize_database()
        conversation_id = 5

        print("\n================================")
        print("       Welcome to Nexus AI")
        print("================================\n")
        print(
            "Hello! Welcome to Nexus AI 👋 "
            "I'm here to help you with questions, ideas, "
            "learning and problem-solving. "
            "What would you like to work on today?\n"
        )

        while True:
            user_input = input("You: ").strip()

            if not user_input:
                continue

            if user_input.lower() in {"exit", "quit"}:
                print("\nNexus AI: Goodbye! Have a great day.")
                break

            print("\n💭 Nexus AI is thinking...", flush=True)
            start_time = time.perf_counter()

            try:
                response_text, conversation_id = self.process_message(
                    user_input,
                    conversation_id,
                )
                elapsed = time.perf_counter() - start_time
                print(f"\n🤖 Nexus AI ({elapsed:.2f} seconds):\n")
            except Exception as error:
                elapsed = time.perf_counter() - start_time
                print(f"\n❌ API Error after {elapsed:.2f}s")
                print(f"Error type: {type(error).__name__}")
                print(f"Error details: {error}")


__all__ = ["NexusChatService"]
