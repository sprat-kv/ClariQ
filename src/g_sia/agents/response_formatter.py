from typing import Any, Dict, List, Optional

import json

from langchain_openai import ChatOpenAI


class ResponseFormatter:
    """Generate concise analyst-style summaries for workflow results."""

    def __init__(self, model: str = "gpt-4.1") -> None:
        self.model = model
        self.llm = ChatOpenAI(model=model, temperature=0.0)

    def format_response(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Return a concise narrative summarising the workflow outcome."""
        prompt = self._build_prompt(context)

        try:
            response = self.llm.invoke(prompt)
            summary = response.content.strip()

            if not summary:
                raise ValueError("Empty summary")

            return {
                "success": True,
                "summary": summary,
                "model_used": self.model,
            }
        except Exception as exc:
            return {
                "success": False,
                "summary": self._fallback_summary(context, str(exc)),
                "model_used": self.model,
                "error": str(exc),
            }

    def _build_prompt(self, context: Dict[str, Any]) -> str:
        verdict = context.get("verdict", "UNKNOWN")
        result_data: List[Dict[str, Any]] = context.get("data", []) or []
        result_data_json = json.dumps(result_data, ensure_ascii=False)

        prompt = f"""You are a healthcare data analyst. Produce the final response as VALID JSON ONLY (no markdown, no commentary). Follow these rules:

- Always output a JSON object with double-quoted keys and string values where appropriate.
- The JSON MUST contain the field "policy_agent_verdict" matching the verdict required for each scenario below.
- Use the provided result_data array EXACTLY (without truncation) as the value for the "result" field when it is required.
- Be concise, precise, and data-driven in your summary. Mention relevant quantitative insights when possible.
- Never mention compliance or policies in summaries for ALLOW scenarios.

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
