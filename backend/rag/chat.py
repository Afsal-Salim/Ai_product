
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types
from .prompts import BASIC_RESPONSE_STRUCTURE
import time

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY1")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY is missing from .env")

# Initialize Gemini client
client = genai.Client(api_key=API_KEY)

# Nexus AI personality
SYSTEM_PROMPT = BASIC_RESPONSE_STRUCTURE

# Create a conversational session
chat = client.chats.create(
    model=MODEL,
    config=types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        temperature=0.7,
        max_output_tokens=2048,
    ),
)


def start_chat():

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

        if user_input.lower() in ["exit", "quit"]:
            print("\nNexus AI: Goodbye! Have a great day.")
            break
        
        print("\n💭 Nexus AI is thinking...", flush=True)
        start_time = time.perf_counter()

        try:

            response = chat.send_message(message=user_input)
            elapsed = time.perf_counter() - start_time

            print(f"\n🤖 Nexus AI ({elapsed:.2f} seconds):")

            print(f"\nNexus AI: {response.text}\n")


            

        except Exception as error:
            print(f"\nError communicating with Gemini: {error}\n")


if __name__ == "__main__":
    start_chat()
