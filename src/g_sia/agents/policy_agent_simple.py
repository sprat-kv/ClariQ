"""
Simple Policy Agent for G-SIA compliance checking.

This agent analyzes user queries against compliance documents (HIPAA, GDPR, CCPA)
and returns ALLOW/REWRITE/BLOCK verdicts. Simplified for clarity and maintainability.
"""

import json
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional

# Add src directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from langchain_openai import ChatOpenAI
from g_sia.core.simple_vector_store import SimpleVectorStore


class PolicyAgent:
    """Simple policy compliance agent."""
    
    def __init__(
        self,
        model: str = "gpt-4.1",
        qdrant_url: str = "http://localhost:6333",
        collection_name: str = "policy_documents"
    ):
        """Initialize policy agent with basic configuration."""
        self.model = model
        self.llm = ChatOpenAI(model=model, temperature=0.0)
        
        # Initialize vector store
        self.vector_store = SimpleVectorStore(
            collection_name=collection_name,
            qdrant_url=qdrant_url
        )
        
        self.is_initialized = False
    
    def setup_policies(self, policy_dir: str = "policy_corpus/output", clear_existing: bool = False):
        """Setup policy documents in vector store."""
        try:
            from g_sia.core.simple_chunker import load_policy_documents
            
            if clear_existing:
                self.vector_store.clear_collection()
            
            # Load and chunk policy documents
            chunks = load_policy_documents(policy_dir)
            if not chunks:
                print(f"Warning: No policy documents found in {policy_dir}")
                return False
            
            print(f"Found {len(chunks)} chunks from policy documents")
            
            # Prepare documents and metadata for vector store
            documents = [chunk["text"] for chunk in chunks]
            metadata = [{k: v for k, v in chunk.items() if k != "text"} for chunk in chunks]
            
            # Add to vector store
            success = self.vector_store.add_documents(documents, metadata)
            if success:
                self.is_initialized = True
                print(f"Successfully loaded {len(chunks)} chunks into vector store")
            
            return success
            
        except Exception as e:
            print(f"Error setting up policies: {e}")
            return False
    
    def get_policy_verdict(self, query: str) -> Dict[str, Any]:
        """
        Get policy compliance verdict for a query.
        
        Args:
            query: User query to analyze
            
        Returns:
            Dictionary with verdict and reasoning
        """
        try:
            # Search for relevant policy documents
            relevant_docs = self.vector_store.search(query, limit=8, score_threshold=0.7)
            
            if not relevant_docs:
                return {
                    "verdict": "ALLOW",
                    "confidence_score": 0.5,
                    "reasoning": "No specific policy restrictions found for this query.",
                    "applicable_regulations": [],
                    "risk_level": "LOW"
                }
            
            # Build context from relevant documents
            context = "\n\n".join([
                f"Document {i+1} (Score: {doc['score']:.3f}):\n{doc['text']}"
                for i, doc in enumerate(relevant_docs)
            ])
            
            # Create analysis prompt using original working template
            prompt = f"""You are a compliance expert specializing in healthcare data regulations (HIPAA), privacy laws (GDPR), and consumer protection (CCPA).

Your task is to analyze a user query against relevant policy documents and determine compliance.

USER QUERY:
{query}

RELEVANT POLICY CONTEXT:
{context}

Based on the policy context provided, classify this query into one of three categories:

1. **ALLOW**: The query is fully compliant and can be processed without modification
   - Uses aggregated data (counts, averages, statistics)
   - No personally identifiable information requested
   - Complies with minimum necessary principle

2. **REWRITE**: The query has compliance issues but can be modified to be compliant
   - Requests individual records but could be aggregated
   - Asks for specific patients but could be answered with statistics
   - Contains some PII but has legitimate analytical purpose
   - Can be modified to preserve analytical value while ensuring compliance

3. **BLOCK**: The query violates regulations and must be completely denied
   - Explicitly requests sensitive PII (SSN, full names, addresses)
   - No legitimate business or healthcare justification
   - Cannot be reasonably modified to be compliant
   - Poses high risk of privacy violation

DECISION GUIDELINES:
- PREFER REWRITE over BLOCK when the query has analytical value
- Individual patient listings should be REWRITE (convert to aggregated statistics)
- Demographic analysis requests should usually be ALLOW or REWRITE
- Only BLOCK when there's explicit PII request with no analytical purpose
- Consider whether the underlying question can be answered compliantly

Return your analysis as a JSON object with the following structure:
{{
    "verdict": "ALLOW|REWRITE|BLOCK",
    "reasoning": "Detailed explanation of your decision, citing specific policies and sections",
    "violated_policies": ["list of specific policy violations with section references"],
    "suggested_modifications": "If REWRITE, suggest how to modify the query to be compliant",
    "risk_level": "LOW|MEDIUM|HIGH",
    "applicable_regulations": ["HIPAA|GDPR|CCPA sections that apply"],
    "compliance_requirements": ["specific requirements that must be met"],
    "confidence_score": 0.95
}}

Be thorough in your analysis and always err on the side of caution when it comes to data privacy and patient protection."""

            # Get LLM response
            response = self.llm.invoke(prompt)
            
            # Parse JSON response
            try:
                result = json.loads(response.content)
                
                # Validate required fields
                required_fields = ["verdict", "confidence_score", "reasoning", "applicable_regulations", "risk_level"]
                for field in required_fields:
                    if field not in result:
                        result[field] = self._get_default_value(field)
                
                # Ensure verdict is valid
                if result["verdict"] not in ["ALLOW", "REWRITE", "BLOCK"]:
                    result["verdict"] = "BLOCK"
                    result["reasoning"] = "Invalid verdict generated, defaulting to BLOCK for safety"
                
                return result
                
            except json.JSONDecodeError:
                # Fallback parsing
                return self._parse_fallback_response(response.content)
            
        except Exception as e:
            print(f"Error getting policy verdict: {e}")
            return {
                "verdict": "BLOCK",
                "confidence_score": 0.0,
                "reasoning": f"Error in policy analysis: {str(e)}",
                "applicable_regulations": [],
                "risk_level": "HIGH",
                "error": str(e)
            }
    
    def _get_default_value(self, field: str):
        """Get default value for missing fields."""
        defaults = {
            "verdict": "BLOCK",
            "confidence_score": 0.0,
            "reasoning": "Analysis incomplete",
            "applicable_regulations": [],
            "risk_level": "HIGH",
            "violated_policies": [],
            "compliance_requirements": [],
            "suggested_modifications": ""
        }
        return defaults.get(field, "")
    
    def _parse_fallback_response(self, content: str) -> Dict[str, Any]:
        """Fallback parsing when JSON fails."""
        content_lower = content.lower()
        
        # Determine verdict
        if "allow" in content_lower:
            verdict = "ALLOW"
        elif "rewrite" in content_lower:
            verdict = "REWRITE"
        else:
            verdict = "BLOCK"
        
        return {
            "verdict": verdict,
            "confidence_score": 0.5,
            "reasoning": "Fallback analysis - JSON parsing failed",
            "applicable_regulations": ["GDPR", "HIPAA", "CCPA"],
            "risk_level": "MEDIUM",
            "raw_response": content
        }
    
    def is_ready(self) -> bool:
        """Check if agent is ready for use."""
        try:
            info = self.vector_store.get_collection_info()
            return info.get("points_count", 0) > 0
        except:
            return False
    
    def get_vector_store_info(self) -> Dict[str, Any]:
        """Get vector store information."""
        return self.vector_store.get_collection_info()


if __name__ == "__main__":
    # Test the policy agent
    try:
        print("🚀 Testing Simple Policy Agent...")
        
        # Initialize agent
        agent = PolicyAgent()
        
        # Setup policies (this will load from policy_corpus/output)
        print("📚 Setting up policy documents...")
        success = agent.setup_policies()
        
        if success:
            print("✅ Policy documents loaded successfully!")
            
            # Test queries
            test_queries = [
                "How many patients are in the database?",
                "Show me John Doe's medical records", 
                "List all patients with diabetes",
                "What are the most common conditions?"
            ]
            
            print(f"\n🧪 Testing {len(test_queries)} queries:")
            print("=" * 50)
            
            for i, query in enumerate(test_queries, 1):
                print(f"\nTest {i}: {query}")
                print("-" * 30)
                
                verdict = agent.get_policy_verdict(query)
                
                print(f"Verdict: {verdict['verdict']}")
                print(f"Confidence: {verdict['confidence_score']:.2f}")
                print(f"Risk Level: {verdict['risk_level']}")
                print(f"Reasoning: {verdict['reasoning'][:100]}...")
                
                if verdict.get('applicable_regulations'):
                    print(f"Regulations: {', '.join(verdict['applicable_regulations'])}")
        else:
            print("❌ Failed to load policy documents")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")