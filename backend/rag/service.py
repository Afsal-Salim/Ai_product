from .client import GeminiClient
from .database import (
    create_conversation,
    get_conversation_history,
    get_conversation_summary,
    initialize_database,
    save_message,
    update_conversation_summary,
)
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

        if not self._same_unanswered_user_message(previous_messages, user_input):
            save_message(conversation_id, "user", user_input)
        else:
            previous_messages = previous_messages[:-1]

        history = GeminiClient.build_history(previous_messages)

        assistant_response = ""
        streamed_tokens = False
        completed_events: list[dict] = []
        try:
            supervisor = Supervisor(
                client=self.client,
                confirm_read=self._confirm_read,
                confirm_write=self._confirm_write,
            )
            for event in supervisor.run_stream(
                user_message=user_input,
                summary=previous_summary or "",
                history=previous_messages,
            ):
                if event.get("type") == "token":
                    if not streamed_tokens:
                        print("\nNexus AI: ", end="", flush=True)
                    print(event.get("text") or "", end="", flush=True)
                    streamed_tokens = True
                if event.get("type") == "agent_result":
                    completed_events.append(event)
                if event.get("type") == "final":
                    assistant_response = event.get("response") or ""
        except Exception:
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
            print(flush=True)
        elif assistant_response:
            print(f"\nNexus AI: {assistant_response}", flush=True)
        save_message(conversation_id, "assistant", str(assistant_response))

        try:
            new_messages = [
                *previous_messages,
                {"role": "user", "content": user_input},
                {"role": "assistant", "content": str(assistant_response)},
            ]
            updated_summary = self.generate_summary(previous_summary, new_messages)
            if updated_summary:
                update_conversation_summary(conversation_id, updated_summary)
        except Exception:
            pass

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
    def _confirm_read(prompt: str) -> bool:
        return NexusChatService._confirm_action(prompt)

    @staticmethod
    def _confirm_write(prompt: str) -> bool:
        return NexusChatService._confirm_action(prompt)

    @staticmethod
    def _confirm_action(prompt: str) -> bool:
        print()
        answer = input(prompt).strip().lower()
        return answer in {"y", "yes"}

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

            try:
                _, conversation_id = self.process_message(
                    user_input,
                    conversation_id,
                )
            except Exception as error:
                print(f"\nNexus AI: {error}", flush=True)


__all__ = ["NexusChatService"]
