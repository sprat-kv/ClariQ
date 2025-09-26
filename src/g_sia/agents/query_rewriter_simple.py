"""
Simple Query Rewriter for G-SIA compliance.

This agent takes non-compliant queries and rewrites them to be compliant
while preserving the user's analytical intent.
"""

import json
import sys
from pathlib import Path
from typing import Dict, Any, List

# Add src directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from langchain_openai import ChatOpenAI


class QueryRewriter:
    """Simple query rewriter for compliance."""
    
    def __init__(self, model: str = "gpt-3.5-turbo"):
        """Initialize query rewriter."""
        self.model = model
        self.llm = ChatOpenAI(model=model, temperature=0.1)  # Slight creativity for rewriting
        
        # Common PII patterns to detect
        self.pii_patterns = [
            "name", "ssn", "social security", "address", "phone", "email", 
            "date of birth", "patient id", "medical record number"
        ]
        
        # Rewrite strategies
        self.strategies = {
            "remove_pii": "Remove personally identifiable information",
            "add_aggregation": "Convert to statistical/aggregated queries",
            "add_anonymization": "Add anonymization requirements",
            "limit_scope": "Limit data access scope"
        }
    
    def rewrite_query(
        self, 
        original_query: str, 
        violations: List[str], 
        requirements: List[str]
    ) -> Dict[str, Any]:
        """
        Rewrite a non-compliant query to make it compliant.
        
        Args:
            original_query: The original user query
            violations: List of policy violations identified
            requirements: List of compliance requirements to meet
            
        Returns:
            Dict with rewritten query and metadata
        """
        if not original_query or not original_query.strip():
            raise ValueError("Original query cannot be empty")
        
        # Identify violation types
        violation_types = self._identify_violation_types(original_query)
        
        # Choose rewrite strategy
        strategy = self._choose_strategy(violation_types)
        
        # Format violations and requirements for prompt
        violations_text = "; ".join(violations) if violations else "General compliance issues"
        requirements_text = "; ".join(requirements) if requirements else "HIPAA, GDPR, CCPA compliance"
        
        # Create rewrite prompt using original working template
        prompt = f"""You are a healthcare data compliance expert specializing in query rewriting for HIPAA, GDPR, and CCPA compliance.

Your task is to rewrite a user query that has been flagged as non-compliant to make it compliant while preserving the user's analytical intent as much as possible.

ORIGINAL QUERY: {original_query}

POLICY VIOLATIONS: {violations_text}

COMPLIANCE REQUIREMENTS: {requirements_text}

REWRITING GUIDELINES:
1. **Remove PII**: Replace requests for names, SSNs, addresses, etc. with aggregate statistics
2. **Add Aggregation**: Convert individual record requests to counts, averages, or summaries
3. **Anonymization**: Ensure no individual can be identified from the results
4. **Minimum Necessary**: Only request data that's necessary to answer the analytical question
5. **Statistical Thresholds**: Ensure result sets are large enough to prevent re-identification
6. **Time Restrictions**: Add appropriate time boundaries if needed

REWRITING STRATEGIES:
- Instead of "Show me patient John Doe's records" → "Show me aggregated statistics for patients with similar conditions"
- Instead of "List all patients with diabetes" → "How many patients have diabetes?"
- Instead of "Patient names and addresses" → "How many patients are there by state?"
- Instead of "Individual medication history" → "What are the most common medications prescribed?"

KEEP REWRITTEN QUERIES SIMPLE:
- Focus on basic counts and statistics
- Avoid complex age grouping or multi-dimensional analysis
- Use simple aggregations that are easy to implement in SQL
- Prefer single-table queries over complex JOINs

OUTPUT FORMAT:
Return a JSON object with the following structure:
{{
    "rewritten_query": "The compliant version of the query",
    "rewrite_strategy": "Primary strategy used (e.g., 'add_aggregation', 'remove_pii')",
    "changes_made": ["List of specific changes made"],
    "compliance_rationale": "Explanation of how the rewritten query addresses compliance issues",
    "data_utility_preserved": "Explanation of how the analytical value is maintained",
    "additional_safeguards": ["Any additional safeguards recommended"],
    "confidence_score": 0.95
}}

Ensure the rewritten query:
- Maintains the analytical intent of the original question
- Provides useful insights without compromising privacy
- Follows healthcare data best practices
- Is specific enough to be actionable

Generate the rewritten query now:"""
        
        # Get rewrite from LLM
        response = self.llm.invoke(prompt)
        
        # Parse and validate response
        try:
            result = json.loads(response.content)
            
            # Ensure required fields and add success indicator
            result.setdefault("rewritten_query", f"How many records match: {original_query}")
            result.setdefault("changes_made", ["Automated compliance rewrite"])
            result.setdefault("rewrite_strategy", strategy)
            result.setdefault("confidence_score", 0.8)
            
            # Add metadata and success indicator
            result["success"] = True
            result["original_query"] = original_query
            result["violations_found"] = violation_types
            result["model_used"] = self.model
            
            return result
            
        except json.JSONDecodeError:
            # Fallback response with success indicator
            return {
                "success": False,
                "original_query": original_query,
                "rewritten_query": f"Please provide aggregated statistics for: {original_query}",
                "changes_made": ["Automated fallback rewrite"],
                "rewrite_strategy": strategy,
                "confidence_score": 0.6,
                "violations_found": violation_types,
                "model_used": self.model,
                "error": "Failed to parse LLM response"
            }
    
    def _identify_violation_types(self, query: str) -> List[str]:
        """Identify types of violations in the query."""
        violations = []
        query_lower = query.lower()
        
        # Check for PII patterns
        for pattern in self.pii_patterns:
            if pattern in query_lower:
                violations.append(f"Contains PII: {pattern}")
        
        # Check for individual record requests
        individual_indicators = ["show me", "list", "give me", "patient", "specific"]
        if any(indicator in query_lower for indicator in individual_indicators):
            violations.append("Requests individual records")
        
        # Check for lack of aggregation
        agg_indicators = ["count", "average", "total", "statistics", "how many"]
        if not any(indicator in query_lower for indicator in agg_indicators):
            violations.append("Lacks aggregation")
        
        return violations
    
    def _choose_strategy(self, violations: List[str]) -> str:
        """Choose the best rewrite strategy based on violations."""
        if any("PII" in v for v in violations):
            return "remove_pii"
        elif any("individual records" in v for v in violations):
            return "add_aggregation"
        elif any("aggregation" in v for v in violations):
            return "add_aggregation"
        else:
            return "add_anonymization"
    
    def validate_rewrite(self, original: str, rewritten: str) -> Dict[str, Any]:
        """Simple validation that rewritten query is better."""
        improvements = []
        
        original_lower = original.lower()
        rewritten_lower = rewritten.lower()
        
        # Check for PII removal
        pii_removed = 0
        for pattern in self.pii_patterns:
            if pattern in original_lower and pattern not in rewritten_lower:
                improvements.append(f"Removed {pattern}")
                pii_removed += 1
        
        # Check for aggregation addition
        agg_terms = ["count", "average", "total", "statistics", "how many"]
        original_has_agg = any(term in original_lower for term in agg_terms)
        rewritten_has_agg = any(term in rewritten_lower for term in agg_terms)
        
        if not original_has_agg and rewritten_has_agg:
            improvements.append("Added aggregation")
        
        return {
            "is_improved": len(improvements) > 0,
            "improvements": improvements,
            "confidence": min(1.0, len(improvements) * 0.3)
        }


# Simple factory function
def create_query_rewriter(model: str = "gpt-3.5-turbo") -> QueryRewriter:
    """Create query rewriter with custom model."""
    return QueryRewriter(model=model)

