from typing import Any, Dict, List, Optional
import sys
from pathlib import Path
import json

from langchain_openai import ChatOpenAI

# Add src directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))

from g_sia.utils.visualization_detector import VisualizationDetector
from g_sia.utils.healthcare_data_formatter import HealthcareDataFormatter


class ResponseFormatter:
    """Generate concise analyst-style summaries for workflow results."""

    def __init__(self, model: str = "gpt-4") -> None:
        self.model = model
        self.llm = ChatOpenAI(model=model, temperature=0.0)
        self.viz_detector = VisualizationDetector()
        self.data_formatter = HealthcareDataFormatter(model=model)

    def format_response(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Return a concise narrative summarising the workflow outcome with visualization support."""
        # First, detect if visualization is needed
        viz_recommendation = self._detect_visualization(context)
        
        # Generate the summary prompt (enhanced with visualization context)
        prompt = self._build_prompt(context, viz_recommendation)

        try:
            response = self.llm.invoke(prompt)
            summary = response.content.strip()

            if not summary:
                raise ValueError("Empty summary")

            result = {
                "success": True,
                "summary": summary,
                "model_used": self.model,
            }
            
            # Add visualization data if recommended
            if viz_recommendation.get("should_visualize"):
                result.update(viz_recommendation)
            
            return result
            
        except Exception as exc:
            fallback_result = {
                "success": False,
                "summary": self._fallback_summary(context, str(exc)),
                "model_used": self.model,
                "error": str(exc),
            }
            
            # Still try to add visualization on fallback if detected
            if viz_recommendation.get("should_visualize"):
                fallback_result.update(viz_recommendation)
            
            return fallback_result

    def _detect_visualization(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Detect if visualization is appropriate and format data if needed."""
        query = context.get("query", "")
        data = context.get("data", [])
        row_count = context.get("row_count", 0)
        sql_query = context.get("sql_query", "")
        
        # Skip visualization for blocked queries
        if context.get("verdict") == "BLOCK":
            return {"should_visualize": False}
        
        # Use visualization detector
        viz_intent = self.viz_detector.detect_visualization_intent(
            query=query,
            sql_results=data,
            row_count=row_count
        )
        
        if not viz_intent.get("should_visualize"):
            return viz_intent
        
        # Format data for visualization
        try:
            chart_type = viz_intent.get("chart_type", "bar")
            formatted_result = self.data_formatter.format_data_for_visualization(
                chart_type=chart_type,
                sql_results=data,
                query=query,
                sql_query=sql_query
            )
            
            # Combine visualization metadata with formatted data
            return {
                "should_visualize": True,
                "visualization_type": chart_type,
                "visualization_reason": viz_intent.get("reason", "Data suitable for visualization"),
                "visualization_data": formatted_result.get("formatted_data_for_visualization"),
                "explicit_request": viz_intent.get("explicit_request", False),
                "data_analysis": viz_intent.get("data_analysis")
            }
            
        except Exception as e:
            return {
                "should_visualize": True,
                "visualization_type": viz_intent.get("chart_type", "bar"),
                "visualization_reason": viz_intent.get("reason", "Visualization requested"),
                "visualization_error": f"Failed to format visualization data: {str(e)}",
                "visualization_data": None
            }

    def _build_prompt(self, context: Dict[str, Any], viz_recommendation: Optional[Dict[str, Any]] = None) -> str:
        verdict = context.get("verdict", "UNKNOWN")
        result_data: List[Dict[str, Any]] = context.get("data", []) or []
        result_data_json = json.dumps(result_data, ensure_ascii=False)

        # Determine if visualization is being provided
        has_visualization = viz_recommendation and viz_recommendation.get("should_visualize", False)
        viz_context = ""
        
        if has_visualization:
            viz_type = viz_recommendation.get("visualization_type", "chart")
            viz_reason = viz_recommendation.get("visualization_reason", "")
            viz_context = f"""
- VISUALIZATION INCLUDED: A {viz_type} chart has been generated for this data.
- Visualization reason: {viz_reason}
- Your summary should complement the visualization by highlighting key insights that the chart shows.
- Mention that a {viz_type} visualization is available to explore the data visually."""

        prompt = f"""You are a healthcare data analyst. Produce the final response as VALID JSON ONLY (no markdown, no commentary). Follow these rules:

- Always output a JSON object with double-quoted keys and string values where appropriate.
- The JSON MUST contain the field "policy_agent_verdict" matching the verdict required for each scenario below.
- Use the provided result_data array EXACTLY (without truncation) as the value for the "result" field when it is required.
- Be concise, precise, and data-driven in your summary. Mention relevant quantitative insights when possible.
- Never mention compliance or policies in summaries for ALLOW scenarios.{viz_context}

If the policy agent verdict is ALLOW:
{{
  "policy_agent_verdict": "ALLOW",
  "summary": "<Concise analyst summary of the SQL results>",
  "result": result_data
}}

If the query was rewritten (policy verdict REWRITE):
{{
  "policy_agent_verdict": "REWRITE",
  "rewritten_query": "<Compliant query>",
  "reason": "<80-100 character explanation referencing the relevant policy or regulation>",
  "summary": "<Concise analyst summary of the SQL results>",
  "result": result_data
}}

If the query is blocked (policy verdict BLOCK):
{{
  "policy_agent_verdict": "BLOCKED",
  "reason": "<100-120 character explanation referencing the specific policy or regulation>"
}}

Context for this request (use these values exactly where needed):
{{
  "original_query": {context.get("query")!r},
  "policy_verdict": {verdict!r},
  "policy_reasoning": {context.get("reasoning")!r},
  "violated_policies": {context.get("violated_policies")!r},
  "applicable_regulations": {context.get("applicable_regulations")!r},
  "compliance_requirements": {context.get("compliance_requirements")!r},
  "rewritten_query": {context.get("rewritten_query")!r},
  "rewrite_strategy": {context.get("rewrite_strategy")!r},
  "sql_query": {context.get("sql_query")!r},
  "row_count": {context.get("row_count")!r},
  "result_data": {result_data_json}
}}

Remember:
- The JSON response must be the ONLY content returned.
- For BLOCK verdicts, set "policy_agent_verdict" to "BLOCKED".
- Use the provided result_data exactly; do not summarise or truncate it in the "result" field.
- Ensure reasons meet the character-length constraints specified.
"""

        return prompt

    def _fallback_summary(self, context: Dict[str, Any], error: Optional[str] = None) -> str:
        verdict = context.get("verdict", "UNKNOWN")
        original_query = context.get("query", "the request")
        rewritten_query = context.get("rewritten_query")
        violated = context.get("violated_policies") or context.get("applicable_regulations") or []
        result_data = context.get("data") or []
        row_count = context.get("row_count")
        reasoning = context.get("reasoning") or ""

        def fit_reason(base: str, policies: List[str], min_len: int, max_len: int) -> str:
            text = (base or "").replace("\n", " ").strip()
            policy_hint = ", ".join(policies) if policies else ""
            if policy_hint and policy_hint not in text:
                if text:
                    text = f"{text} ({policy_hint})"
                else:
                    text = policy_hint
            if len(text) > max_len:
                text = text[:max_len].rstrip()
            if len(text) < min_len:
                padding = policy_hint or "Regulatory requirement"
                candidate = f"{text} ({padding})" if text else padding
                if len(candidate) > max_len:
                    candidate = candidate[:max_len].rstrip()
                text = candidate
            return text

        def build_allow_summary() -> str:
            if row_count and row_count > 0:
                insight = ""
                first_row = result_data[0] if result_data else None
                if isinstance(first_row, dict):
                    key_values = list(first_row.items())[:3]
                    insight = ", ".join(f"{k}={v}" for k, v in key_values)
                    if insight:
                        return f"Returned {row_count} rows; first row insight: {insight}."
                return f"Returned {row_count} rows from the query result set."
            return "Query succeeded but returned no records." 

        if verdict == "BLOCK":
            reason = fit_reason(reasoning, violated, 100, 120)
            return json.dumps(
                {
                    "policy_agent_verdict": "BLOCKED",
                    "reason": reason or "Request blocked under policy guidance."
                },
                ensure_ascii=False,
            )

        if verdict == "REWRITE" and rewritten_query:
            reason = fit_reason(reasoning, violated, 80, 100)
            summary = build_allow_summary()
            return json.dumps(
                {
                    "policy_agent_verdict": "REWRITE",
                    "rewritten_query": rewritten_query,
                    "reason": reason or "Adjusted to comply with policy guidance.",
                    "summary": summary,
                    "result": result_data,
                },
                ensure_ascii=False,
            )

        # Default to ALLOW-style output
        summary = build_allow_summary()
        response = {
            "policy_agent_verdict": "ALLOW",
            "summary": summary,
            "result": result_data,
        }

        if error and verdict not in ("ALLOW", "REWRITE"):
            response["summary"] = f"Unable to generate analytic summary: {error}."

        return json.dumps(response, ensure_ascii=False)
