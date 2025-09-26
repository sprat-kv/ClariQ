"""
Refactored Query Rewriter Agent using centralized configuration and infrastructure.

This agent takes queries marked as 'REWRITE' by the Policy Agent and modifies 
them to be compliant while preserving the user's intent as much as possible.
"""

import json
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional

# Add src directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))

from src.g_sia.core.base_agent import BaseAgent, AgentResult, ValidationError
from src.g_sia.config.agent_config import QueryRewriterConfig
from src.g_sia.config.security_config import SECURITY_CONFIG
from src.g_sia.prompts.prompt_manager import PROMPT_MANAGER


class QueryRewriter(BaseAgent):
    """
    Query Rewriter Agent using centralized configuration and infrastructure.
    
    This agent modifies non-compliant queries to be compliant while preserving
    the user's analytical intent using the new G-SIA infrastructure.
    """
    
    def __init__(self, config: Optional[QueryRewriterConfig] = None):
        """
        Initialize the query rewriter with centralized configuration.
        
        Args:
            config: Query rewriter configuration (uses defaults if None)
        """
        # Use default configuration if not provided
        self.rewriter_config = config or QueryRewriterConfig()
        
        # Initialize base agent
        super().__init__(self.rewriter_config, "QueryRewriter")
        
        # Get rewrite strategies from security config
        self.rewrite_strategies = SECURITY_CONFIG.REWRITE_STRATEGIES
        self.pii_patterns = SECURITY_CONFIG.PII_PATTERNS
        
        self.logger.info(f"QueryRewriter initialized with model: {self.config.model}")
    
    def identify_violations(
        self, 
        original_query: str, 
        policy_violations: List[str]
    ) -> AgentResult:
        """
        Identify specific types of violations in the query.
        
        Args:
            original_query: Original user query
            policy_violations: List of policy violations from Policy Agent
            
        Returns:
            AgentResult with categorized violations
        """
        def _identify():
            self.validate_input(original_query, "original_query")
            
            categorized = {
                "pii_requests": [],
                "individual_records": [],
                "insufficient_aggregation": [],
                "consent_issues": [],
                "scope_too_broad": []
            }
            
            query_lower = original_query.lower()
            
            # Check for PII patterns using security config
            for category, patterns in self.pii_patterns.items():
                for pattern in patterns:
                    if pattern.lower() in query_lower:
                        categorized["pii_requests"].append(f"Request for {pattern}")
            
            # Check for individual record requests
            individual_indicators = ["show me", "list", "give me", "patient", "specific", "individual"]
            if any(indicator in query_lower for indicator in individual_indicators):
                categorized["individual_records"].append("Request for individual records")
            
            # Check for aggregation needs
            aggregation_indicators = ["count", "average", "total", "sum", "statistics", "distribution"]
            if not any(indicator in query_lower for indicator in aggregation_indicators):
                categorized["insufficient_aggregation"].append("Query lacks aggregation")
            
            return {"categorized_violations": categorized, "original_query": original_query}
        
        return self.safe_execute(_identify)
    
    def suggest_rewrite_strategy(self, violations: Dict[str, List[str]]) -> str:
        """
        Suggest the best rewriting strategy based on violations.
        
        Args:
            violations: Categorized violations
            
        Returns:
            Recommended strategy key
        """
        if violations.get("pii_requests"):
            return "remove_pii"
        elif violations.get("individual_records"):
            return "add_aggregation"
        elif violations.get("insufficient_aggregation"):
            return "add_aggregation"
        elif violations.get("scope_too_broad"):
            return "limit_scope"
        else:
            return "add_anonymization"
    
    def rewrite_query(
        self,
        original_query: str,
        policy_violations: List[str],
        compliance_requirements: List[str],
        suggested_modifications: str = "",
        prompt_version: str = "latest"
    ) -> AgentResult:
        """
        Rewrite a non-compliant query to make it compliant.
        
        Args:
            original_query: Original user query
            policy_violations: List of policy violations
            compliance_requirements: List of compliance requirements
            suggested_modifications: Optional suggestions from Policy Agent
            prompt_version: Version of prompt to use ("v1", "v2", "latest")
            
        Returns:
            AgentResult with rewriting results and metadata
        """
        def _rewrite():
            self.validate_input(original_query, "original_query")
            
            self.logger.info(f"Rewriting query: '{original_query}'")
            
            # Identify violation patterns using our method
            violations_result = self.identify_violations(original_query, policy_violations)
            if not violations_result.success:
                return {"error": f"Failed to identify violations: {violations_result.error}"}
            
            violations = violations_result.data["categorized_violations"]
            
            # Suggest strategy using security config
            strategy = self.suggest_rewrite_strategy(violations)
            
            # Format requirements for prompt
            violations_text = "; ".join(policy_violations) if policy_violations else "General compliance issues"
            requirements_text = "; ".join(compliance_requirements) if compliance_requirements else "HIPAA, GDPR, CCPA compliance"
            
            # Add suggested modifications if provided
            if suggested_modifications:
                requirements_text += f"; Suggested: {suggested_modifications}"
            
            # Get prompt from prompt manager
            try:
                prompt = PROMPT_MANAGER.get_prompt(
                    "query_rewrite",
                    version=prompt_version,
                    original_query=original_query,
                    violations=violations_text,
                    requirements=requirements_text
                )
            except ValueError as e:
                self.logger.error(f"Failed to get prompt: {e}")
                # Fallback to v1 if latest fails
                prompt = PROMPT_MANAGER.get_prompt(
                    "query_rewrite",
                    version="v1",
                    original_query=original_query,
                    violations=violations_text,
                    requirements=requirements_text
                )
            
            # Generate rewritten query
            response = self.llm.invoke(prompt)
            
            # Parse and validate response
            return self._parse_rewrite_response(
                response.content, 
                original_query, 
                violations, 
                strategy
            )
        
        return self.safe_execute(_rewrite)
    
    def _parse_rewrite_response(
        self, 
        response_content: str, 
        original_query: str, 
        violations: Dict[str, List[str]], 
        strategy: str
    ) -> Dict[str, Any]:
        """Parse and validate LLM rewrite response."""
        try:
            result = json.loads(response_content)
            
            # Validate and set defaults for required fields
            defaults = {
                "rewritten_query": f"Please provide aggregated statistics instead of: {original_query}",
                "rewrite_strategy": strategy,
                "changes_made": ["Automated compliance rewrite"],
                "compliance_rationale": "Query rewritten to ensure compliance",
                "data_utility_preserved": "Analytical intent maintained through aggregation",
                "additional_safeguards": [],
                "confidence_score": 0.8
            }
            
            for field, default_value in defaults.items():
                if field not in result:
                    result[field] = default_value
            
            # Ensure confidence score is valid
            try:
                confidence = float(result["confidence_score"])
                result["confidence_score"] = max(0.0, min(1.0, confidence))
            except (ValueError, TypeError):
                result["confidence_score"] = 0.8
            
            # Add metadata
            result.update({
                "success": True,
                "original_query": original_query,
                "violations_identified": violations,
                "recommended_strategy": strategy,
                "agent_name": self.agent_name,
                "model_used": self.config.model
            })
            
            self.logger.info(f"Query rewritten successfully. Strategy: {result['rewrite_strategy']}")
            return result
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse rewriter response as JSON: {e}")
            
            # Fallback: extract rewritten query from response
            lines = response_content.split('\n')
            rewritten_query = None
            
            for line in lines:
                if line.strip().startswith('"rewritten_query"'):
                    # Try to extract the query
                    try:
                        rewritten_query = line.split(':', 1)[1].strip().strip('"').strip(',')
                    except:
                        pass
            
            if not rewritten_query:
                rewritten_query = f"Please provide aggregated statistics instead of: {original_query}"
            
            return {
                "success": True,
                "original_query": original_query,
                "rewritten_query": rewritten_query,
                "rewrite_strategy": strategy,
                "changes_made": ["Automated compliance rewrite"],
                "compliance_rationale": "Query rewritten to ensure compliance",
                "data_utility_preserved": "Analytical intent maintained through aggregation",
                "confidence_score": 0.6,
                "violations_identified": violations,
                "parsing_error": str(e),
                "agent_name": self.agent_name,
                "model_used": self.config.model
            }
    
    def validate_rewrite(
        self, 
        original_query: str, 
        rewritten_query: str
    ) -> AgentResult:
        """
        Validate that the rewritten query is actually more compliant.
        
        Args:
            original_query: Original query
            rewritten_query: Rewritten query
            
        Returns:
            AgentResult with validation results
        """
        def _validate():
            self.validate_input(original_query, "original_query")
            self.validate_input(rewritten_query, "rewritten_query")
            
            validation = {
                "is_improved": False,
                "improvements": [],
                "remaining_concerns": [],
                "confidence": 0.0
            }
            
            original_lower = original_query.lower()
            rewritten_lower = rewritten_query.lower()
            
            # Check for PII removal using security config
            for pii_field in SECURITY_CONFIG.PII_FIELDS:
                pii_lower = pii_field.lower()
                if pii_lower in original_lower and pii_lower not in rewritten_lower:
                    validation["improvements"].append(f"Removed {pii_field} reference")
            
            # Check for aggregation addition
            agg_terms = ["count", "average", "total", "statistics", "distribution", "summary"]
            if not any(term in original_lower for term in agg_terms) and any(term in rewritten_lower for term in agg_terms):
                validation["improvements"].append("Added aggregation")
            
            # Check for individual record requests
            individual_terms = ["show me", "list", "give me specific"]
            if any(term in original_lower for term in individual_terms) and not any(term in rewritten_lower for term in individual_terms):
                validation["improvements"].append("Removed individual record request")
            
            # Calculate confidence based on improvements
            validation["confidence"] = min(1.0, len(validation["improvements"]) * 0.3)
            validation["is_improved"] = len(validation["improvements"]) > 0
            
            return validation
        
        return self.safe_execute(_validate)
    
    def get_rewrite_suggestions(self, query_type: str) -> List[str]:
        """
        Get general rewrite suggestions for common query types.
        
        Args:
            query_type: Type of query (e.g., 'patient_lookup', 'demographics', 'clinical')
            
        Returns:
            List of rewrite suggestions
        """
        suggestions = {
            "patient_lookup": [
                "Convert to aggregated patient statistics",
                "Use demographic summaries instead of individual records",
                "Focus on population-level insights"
            ],
            "demographics": [
                "Use age ranges instead of specific ages",
                "Aggregate by geographic regions instead of specific addresses",
                "Group by categories rather than individual values"
            ],
            "clinical": [
                "Focus on condition prevalence rather than individual cases",
                "Use treatment outcome statistics",
                "Analyze trends rather than specific patient journeys"
            ],
            "default": [
                "Add aggregation to prevent individual identification",
                "Remove personally identifiable information",
                "Focus on statistical summaries"
            ]
        }
        
        return suggestions.get(query_type, suggestions["default"])
    
    def get_rewriter_info(self) -> AgentResult:
        """Get information about the query rewriter configuration."""
        def _get_info():
            return {
                "rewriter_config": {
                    "model": self.config.model,
                    "temperature": self.config.temperature,
                    "max_rewrite_attempts": self.rewriter_config.max_rewrite_attempts,
                    "confidence_threshold": self.rewriter_config.confidence_threshold
                },
                "available_strategies": list(self.rewrite_strategies.keys()),
                "pii_pattern_categories": list(self.pii_patterns.keys()),
                "agent_info": self.get_agent_info()
            }
        
        return self.safe_execute(_get_info)
    
    def process(self, input_data: Any) -> AgentResult:
        """
        Process input data (implementation of BaseAgent abstract method).
        
        Args:
            input_data: Dictionary containing query and rewrite parameters
            
        Returns:
            AgentResult with rewrite results
        """
        if isinstance(input_data, dict):
            # Dictionary with required parameters
            original_query = input_data.get("original_query")
            if not original_query:
                return self.create_error_result("Missing 'original_query' in input_data")
            
            policy_violations = input_data.get("policy_violations", [])
            compliance_requirements = input_data.get("compliance_requirements", [])
            suggested_modifications = input_data.get("suggested_modifications", "")
            
            return self.rewrite_query(
                original_query,
                policy_violations,
                compliance_requirements,
                suggested_modifications
            )
        else:
            return self.create_error_result(f"Invalid input type: {type(input_data)}. Expected dict with 'original_query'")


# Factory function for creating QueryRewriter with different configurations
def create_query_rewriter(
    model: str = "gpt-5-mini",
    temperature: float = 0.1,
    **kwargs
) -> QueryRewriter:
    """
    Factory function to create QueryRewriter with custom configuration.
    
    Args:
        model: LLM model to use
        temperature: LLM temperature
        **kwargs: Additional configuration parameters
        
    Returns:
        Configured QueryRewriter instance
    """
    config = QueryRewriterConfig(
        model=model,
        temperature=temperature,
        **{k: v for k, v in kwargs.items() if hasattr(QueryRewriterConfig, k)}
    )
    
    return QueryRewriter(config)


# Global instance for backward compatibility
_query_rewriter = None

def rewrite_query(
    original_query: str,
    policy_violations: List[str],
    compliance_requirements: List[str],
    suggested_modifications: str = ""
) -> Dict[str, Any]:
    """
    Legacy function wrapper for backward compatibility.
    
    Args:
        original_query: Original user query
        policy_violations: List of policy violations
        compliance_requirements: List of compliance requirements
        suggested_modifications: Optional suggestions
        
    Returns:
        Rewrite result dictionary
    """
    global _query_rewriter
    
    if _query_rewriter is None:
        _query_rewriter = create_query_rewriter()
    
    result = _query_rewriter.rewrite_query(
        original_query, policy_violations, compliance_requirements, suggested_modifications
    )
    return result.data if result.success else {"error": result.error}


