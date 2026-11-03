from __future__ import annotations

from .intent_analyser import IntentAnalyzer
from .query_executor import QueryExecutor
from .query_generator import QueryGenerator
from .query_validator import QueryValidator
from .metadata_retriever import MetadataRetriever


class DatabaseAgent:
    """Coordinates database retrieval operations."""

    def __init__(self):
        self.intent_analyzer = IntentAnalyzer()
        self.metadata_retriever = MetadataRetriever()
        self.query_generator = QueryGenerator()
        self.query_validator = QueryValidator()
        self.query_executor = QueryExecutor()

    def db_data_retriever(
        self,
        user_message: str,
        summary: str = "",
        history: list | None = None
    ) -> dict:

        # Step 1: Understand user intent
        try:
            extracted_intent = self.intent_analyzer.analyze(
                user_message=user_message,
                summary=summary,
                history=history or []
            )

            print(f"\n🔍 Extracted intent: {extracted_intent}\n")

        except Exception as error:
            return {
                "success": False,
                "retrieval_required": False,
                "intent": None,
                "data": [],
                "error": f"Intent analysis failed: {error}"
            }

        # Step 2: Check whether database retrieval is required
        if extracted_intent["intent"] == "no_data_needed":
            return {
                "success": True,
                "retrieval_required": False,
                "intent": extracted_intent,
                "data": []
            }

        if extracted_intent["intent"] == "clarification_needed":
            return {
                "success": True,
                "retrieval_required": False,
                "intent": extracted_intent,
                "data": [],
                "clarification_question": extracted_intent.get(
                    "clarification_question"
                )
            }

        # Step 3: Get database metadata
        metadata = self.metadata_retriever.get_metadata(
            category=extracted_intent["category"]
        )
        

        return {
            "success": True,
            "retrieval_required": True,
            "intent": extracted_intent,
            "data": []
        }