from __future__ import annotations

from .category_matcher import CategoryMatcher
from .intent_analyzer import IntentAnalyzer
from .metadata_retriever import MetadataRetriever
from .query_executor import QueryExecutor
from .query_generator import QueryGenerator
from .query_validator import QueryValidator


class DatabaseAgent:
    """Coordinates database retrieval operations."""

    def __init__(self):
        self.intent_analyzer = IntentAnalyzer()
        self.metadata_retriever = MetadataRetriever()
        self.category_matcher = CategoryMatcher()
        self.query_generator = QueryGenerator()
        self.query_validator = QueryValidator()
        self.query_executor = QueryExecutor()

    def db_data_retriever(
        self,
        user_message: str,
        summary: str = "",
        history: list | None = None,
        previous_results: list[dict] | None = None,
        flow_status: dict | None = None,
    ) -> dict:
        """Analyze the request, match a registry category, and return matching rows."""
        history = history or []
        previous_results = previous_results or []
        flow_status = flow_status or {}

        try:
            extracted_intent = self.intent_analyzer.analyze(
                user_message=user_message,
                summary=summary,
                history=history,
                previous_results=previous_results,
                flow_status=flow_status,
            )
        except Exception as error:
            return {
                "success": False,
                "retrieval_required": False,
                "intent": None,
                "data": [],
                "error": f"Intent analysis failed: {error}",
            }

        if extracted_intent["intent"] == "no_data_needed":
            return {
                "success": True,
                "retrieval_required": False,
                "intent": extracted_intent,
                "data": [],
            }

        if extracted_intent["intent"] == "clarification_needed":
            return {
                "success": True,
                "retrieval_required": False,
                "intent": extracted_intent,
                "data": [],
                "clarification_question": extracted_intent.get(
                    "clarification_question"
                ),
            }

        try:
            category_catalog = self.metadata_retriever.get_category_catalog()
            category_match = self.category_matcher.match(
                user_message=user_message,
                category_catalog=category_catalog,
                summary=summary,
                history=history,
                intent_description=extracted_intent.get("description"),
                category_hint=extracted_intent.get("category"),
            )
        except Exception as error:
            return {
                "success": False,
                "retrieval_required": False,
                "intent": extracted_intent,
                "data": [],
                "error": f"Category matching failed: {error}",
            }

        if category_match["needs_clarification"]:
            extracted_intent["needs_clarification"] = True
            extracted_intent["clarification_question"] = category_match[
                "clarification_question"
            ]
            return {
                "success": True,
                "retrieval_required": False,
                "intent": extracted_intent,
                "data": [],
                "clarification_question": category_match["clarification_question"],
            }

        extracted_intent["category"] = category_match["matched_category"]

        try:
            metadata = self.metadata_retriever.get_metadata(
                category=extracted_intent["category"]
            )

            generated_query = self.query_generator.generate_query(
                extracted_intent=extracted_intent,
                metadata=metadata,
            )

            validated_sql = self.query_validator.validate_sql(
                sql=generated_query["sql"],
                metadata=metadata,
            )

            query_result = self.query_executor.execute_query(validated_sql)
        except Exception as error:
            return {
                "success": False,
                "retrieval_required": False,
                "intent": extracted_intent,
                "data": [],
                "error": f"Database retrieval failed: {error}",
            }

        return {
            "success": True,
            "retrieval_required": True,
            "intent": extracted_intent,
            "sql": validated_sql,
            "explanation": generated_query.get("explanation"),
            "data": query_result,
        }
