import time

try:
    from google import genai
    from google.genai import types
except ImportError:  # pragma: no cover - dependency is optional until install time
    genai = None
    types = None

from .config import settings


class GeminiClient:
    def __init__(self, api_key: str | None = None, model: str | None = None):
        if genai is None or types is None:
            raise ImportError(
                "The Google GenAI dependency is not installed. "
                "Run: pip install -r backend/requirements.txt"
            )

        self.api_key = api_key or settings.API_KEY
        self.model = model or settings.MODEL

        if not self.api_key:
            raise ValueError("GEMINI_API_KEY is missing from .env")

        self.client = genai.Client(api_key=self.api_key)

    @staticmethod
    def build_history(messages):
        history = []

        for message in messages:
            role = "user" if message["role"] == "user" else "model"
            history.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=message["content"])],
                )
            )

        return history

    def create_chat(
        self,
        system_prompt: str,
        history=None,
        temperature: float = 0.7,
        max_output_tokens: int = 512,
    ):
        return self.client.chats.create(
            model=self.model,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=temperature,
                max_output_tokens=max_output_tokens,
            ),
            history=history or [],
        )

    def send_message(self, chat, message: str):
        return self._retry(lambda: chat.send_message(message))

    def stream_text(self, chat, message: str):
        for attempt in range(3):
            yielded = False
            try:
                for chunk in chat.send_message_stream(message):
                    text = getattr(chunk, "text", None)
                    if text:
                        yielded = True
                        yield text
                return
            except Exception as error:
                if yielded or attempt == 2 or not self._is_transient(error):
                    raise
                time.sleep(1.5 * (attempt + 1))

    def _retry(self, operation):
        for attempt in range(3):
            try:
                return operation()
            except Exception as error:
                if attempt == 2 or not self._is_transient(error):
                    raise
                time.sleep(1.5 * (attempt + 1))

    @staticmethod
    def _is_transient(error: Exception) -> bool:
        message = str(error).lower()
        return any(
            marker in message
            for marker in ("503", "unavailable", "429", "resource exhausted", "timeout")
        )
