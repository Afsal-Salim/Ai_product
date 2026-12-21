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
from .prompts import BASIC_RESPONSE_STRUCTURE, CONVERSATION_SUMMARY_PROMPT
from .agents.database_agent.agent import DatabaseAgent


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
        )

        response = chat.send_message(message=summary_input)
        return response.text.strip()

    def process_message(self, user_input: str, conversation_id: int | None = None):
        if conversation_id is None:
            conversation_id = create_conversation(
                title=user_input[:50] or "New conversation"
            )

        previous_messages = get_conversation_history(conversation_id, limit=20)
        previous_summary = get_conversation_summary(conversation_id)
        history = GeminiClient.build_history(previous_messages)

        print("\n=== RAG TRACE START ===")
        print(f"conversation_id: {conversation_id}")
        print(f"user_input: {user_input}")
        print(f"previous_summary: {previous_summary}")
        print(f"previous_message_count: {len(previous_messages)}")

        save_message(conversation_id, "user", user_input)

        try:
            agent = DatabaseAgent()
            db_result = agent.db_data_retriever(
                user_message=user_input,
                summary=previous_summary or "",
                history=previous_messages,
            )
            print(f"database_agent_result: {db_result}")

            if db_result.get("clarification_question"):
                assistant_response = db_result["clarification_question"]
            elif db_result.get("retrieval_required") and db_result.get("data"):
                assistant_response = str(db_result["data"])
            else:
                chat = self.client.create_chat(
                    system_prompt=BASIC_RESPONSE_STRUCTURE,
                    history=history,
                )
                response = chat.send_message(message=user_input)
                assistant_response = response.text.strip()
        except Exception as error:
            print(f"Warning: DatabaseAgent failed: {error}")
            chat = self.client.create_chat(
                system_prompt=BASIC_RESPONSE_STRUCTURE,
                history=history,
            )
            response = chat.send_message(message=user_input)
            assistant_response = response.text.strip()

        print(f"assistant_response: {assistant_response}")
        save_message(conversation_id, "assistant", str(assistant_response))

        try:
            new_messages = [
                *previous_messages,
                {"role": "user", "content": user_input},
                {"role": "assistant", "content": str(assistant_response)},
            ]
            print(f"new_messages: {new_messages}")

            updated_summary = self.generate_summary(previous_summary, new_messages)
            print(f"generated_summary: {updated_summary}")

            if updated_summary:
                print(f"\n📝 Updated conversation summary:\n{updated_summary}\n")
                update_conversation_summary(conversation_id, updated_summary)
        except Exception as error:
            print(f"Warning: Could not update conversation summary: {error}")

        print("=== RAG TRACE END ===\n")
        return assistant_response, conversation_id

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
                print(f"\n🤖 Nexus AI ({elapsed:.2f} seconds):")
                print(f"\nNexus AI: {response_text}\n")
            except Exception as error:
                elapsed = time.perf_counter() - start_time
                print(f"\n❌ API Error after {elapsed:.2f}s")
                print(f"Error type: {type(error).__name__}")
                print(f"Error details: {error}")


__all__ = ["NexusChatService"]
