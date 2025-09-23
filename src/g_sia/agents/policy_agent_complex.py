"""
Refactored Policy compliance agent using centralized configuration and infrastructure.

This module implements a sophisticated policy agent that analyzes user queries
against GDPR, HIPAA, and other compliance documents using the new G-SIA infrastructure.
"""

import json
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional

# Add src directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))

from src.g_sia.core.base_agent import BaseAgent, AgentResult, ValidationError
from src.g_sia.config.agent_config import PolicyAgentConfig
from src.g_sia.config.vector_store_config import VectorStoreConfig
from src.g_sia.config.security_config import PolicyVerdict, RiskLevel
from src.g_sia.prompts.prompt_manager import PROMPT_MANAGER
from src.g_sia.core.qdrant_vector_store import QdrantPolicyVectorStore
from src.g_sia.core.document_parser import PolicyDocumentParser, DocumentType
from src.g_sia.core.content_aware_chunker import ContentAwareChunker


class PolicyAgent(BaseAgent):
    """
    Advanced policy compliance agent using centralized configuration.
    
    This agent analyzes user queries against compliance documents
    using the new G-SIA infrastructure for configuration, prompts, and error handling.
    """
    
    def __init__(
        self, 
        config: Optional[PolicyAgentConfig] = None,
        vector_store_config: Optional[VectorStoreConfig] = None
    ):
        """
        Initialize the policy agent with centralized configuration.
        
        Args:
            config: Policy agent configuration (uses defaults if None)
            vector_store_config: Vector store configuration (uses defaults if None)
        """
        # Use default configuration if not provided
        self.policy_config = config or PolicyAgentConfig()
        self.vector_config = vector_store_config or VectorStoreConfig()
        
        # Initialize base agent
        super().__init__(self.policy_config, "PolicyAgent")
        
        # Initialize components with configuration
        self._initialize_components()
        
        self.logger.info(f"PolicyAgent initialized with collection: {self.vector_config.collection_name}")
    
    def _initialize_components(self):
        """Initialize agent components with centralized configuration."""
        try:
            # Initialize vector store with configuration
            self.vector_store = QdrantPolicyVectorStore(
                collection_name=self.vector_config.collection_name,
                qdrant_url=self.vector_config.qdrant_url,
                qdrant_api_key=self.vector_config.qdrant_api_key,
                embedding_model=self.vector_config.embedding_model,
                vector_size=self.vector_config.vector_size,
                distance_metric=self.vector_config.distance_metric
            )
            
            # Initialize document processing components with configuration
            self.document_parser = PolicyDocumentParser()
            self.chunker = ContentAwareChunker(
                target_chunk_size=self.vector_config.target_chunk_size,
                max_chunk_size=self.vector_config.max_chunk_size,
                min_chunk_size=self.vector_config.min_chunk_size,
                overlap_size=self.vector_config.overlap_size
            )
            
            self.logger.debug("All components initialized successfully")
            
        except Exception as e:
            raise ValidationError(f"Failed to initialize components: {e}", self.agent_name)
    
    def initialize_vector_store(
        self,
        policy_documents_dir: Optional[str] = None,
        clear_existing: bool = False
    ) -> AgentResult:
        """
        Initialize the vector store with policy documents.
        
        Args:
            policy_documents_dir: Directory containing policy documents
            clear_existing: Whether to clear existing data
            
        Returns:
            AgentResult with processing results
        """
        def _process():
            # Use configured directory if not provided
            documents_dir = policy_documents_dir or self.policy_config.policy_documents_dir
            policy_dir = Path(documents_dir)
            
            if not policy_dir.exists():
                raise ValidationError(f"Policy documents directory not found: {policy_dir}")
            
            # Find policy document files
            policy_files = []
            for doc_dir in policy_dir.iterdir():
                if doc_dir.is_dir():
                    md_files = list(doc_dir.glob("*.md"))
                    policy_files.extend([str(f) for f in md_files])
            
            if not policy_files:
                raise ValidationError(f"No policy documents found in {policy_dir}")
            
            self.logger.info(f"Found {len(policy_files)} policy documents to process")
            
            # Clear existing data if requested
            if clear_existing:
                self.logger.info("Clearing existing vector store...")
                self.vector_store.clear_collection()
            
            # Process documents
            all_chunks = []
            total_sections = 0
            
            for file_path in policy_files:
                self.logger.info(f"Processing {Path(file_path).name}...")
                
                # Parse document
                sections = self.document_parser.parse_document(file_path)
                if sections:
                    total_sections += len(sections)
                    
                    # Create chunks
                    chunks = self.chunker.chunk_document_sections(sections)
                    all_chunks.extend(chunks)
                    
                    self.logger.info(f"  → {len(sections)} sections, {len(chunks)} chunks")
                else:
                    self.logger.warning(f"  → No sections extracted from {file_path}")
            
            if not all_chunks:
                raise ValidationError("No chunks created from any documents")
            
            # Add chunks to vector store
            self.logger.info(f"Storing {len(all_chunks)} chunks in vector store...")
            success = self.vector_store.add_chunks(all_chunks)
            
            if not success:
                raise ValidationError("Failed to add chunks to vector store")
            
            # Mark agent as initialized
            self.mark_initialized()
            
            return {
                "documents_count": len(policy_files),
                "sections_count": total_sections,
                "chunks_count": len(all_chunks),
                "file_paths": policy_files
            }
        
        return self.safe_execute(_process)
    
    def retrieve_relevant_policies(
        self,
        query: str,
        limit: Optional[int] = None,
        score_threshold: Optional[float] = None,
        document_types: Optional[List[str]] = None
    ) -> AgentResult:
        """
        Retrieve relevant policy documents for a query.
        
        Args:
            query: User query
            limit: Maximum number of results (uses config default if None)
            score_threshold: Minimum similarity score (uses config default if None)
            document_types: Optional filter by document types
            
        Returns:
            AgentResult with relevant policy chunks
        """
        def _retrieve():
            self.validate_input(query, "query")
            
            # Use configuration defaults if not provided
            limit = limit or self.vector_config.default_limit
            score_threshold = score_threshold or self.vector_config.default_score_threshold
            
            # Prepare filter conditions
            filter_conditions = {}
            if document_types:
                filter_conditions["document_type"] = document_types
            
            # Search for relevant policies
            results = self.vector_store.search_similar(
                query=query,
                limit=limit,
                score_threshold=score_threshold,
                filter_conditions=filter_conditions if filter_conditions else None
            )
            
            self.logger.debug(f"Retrieved {len(results)} relevant policy chunks")
            return {"relevant_policies": results, "query": query}
        
        return self.safe_execute(_retrieve)
    
    def get_policy_verdict(
        self, 
        query: str, 
        prompt_version: str = "latest",
        **kwargs
    ) -> AgentResult:
        """
        Analyze a user query against policy documents and return compliance verdict.
        
        Args:
            query: User query to analyze
            prompt_version: Version of prompt to use ("v1", "v2", "latest")
            **kwargs: Additional parameters for retrieval
            
        Returns:
            AgentResult with compliance verdict and detailed analysis
        """
        def _analyze():
            self.validate_input(query, "query")
            
            # Check if agent is ready
            if not self.is_ready():
                return {
                    "verdict": PolicyVerdict.BLOCK.value,
                    "reasoning": "Policy agent not initialized. Please initialize with policy documents first.",
                    "violated_policies": [],
                    "suggested_modifications": "",
                    "risk_level": RiskLevel.HIGH.value,
                    "applicable_regulations": [],
                    "compliance_requirements": [],
                    "confidence_score": 1.0
                }
            
            # Retrieve relevant policy information
            self.logger.debug("Retrieving relevant policy information...")
            retrieval_result = self.retrieve_relevant_policies(query, **kwargs)
            
            if not retrieval_result.success:
                return {
                    "verdict": PolicyVerdict.BLOCK.value,
                    "reasoning": f"Failed to retrieve policy context: {retrieval_result.error}",
                    "violated_policies": [],
                    "suggested_modifications": "",
                    "risk_level": RiskLevel.HIGH.value,
                    "applicable_regulations": [],
                    "compliance_requirements": [],
                    "confidence_score": 0.5
                }
            
            relevant_docs = retrieval_result.data.get("relevant_policies", [])
            
            if not relevant_docs:
                self.logger.warning("No relevant policy documents found")
                return {
                    "verdict": PolicyVerdict.BLOCK.value,
                    "reasoning": "Unable to determine compliance due to lack of relevant policy context",
                    "violated_policies": [],
                    "suggested_modifications": "",
                    "risk_level": RiskLevel.HIGH.value,
                    "applicable_regulations": [],
                    "compliance_requirements": [],
                    "confidence_score": 0.5
                }
            
            # Format context for LLM analysis
            context = self._format_policy_context(relevant_docs)
            
            # Get prompt from prompt manager
            try:
                prompt = PROMPT_MANAGER.get_prompt(
                    "policy_analysis",
                    version=prompt_version,
                    query=query,
                    context=context
                )
            except ValueError as e:
                self.logger.error(f"Failed to get prompt: {e}")
                # Fallback to v1 if latest fails
                prompt = PROMPT_MANAGER.get_prompt(
                    "policy_analysis",
                    version="v1",
                    query=query,
                    context=context
                )
            
            # Analyze with LLM
            self.logger.debug("Performing compliance analysis...")
            response = self.llm.invoke(prompt)
            
            # Parse and validate response
            return self._parse_policy_response(response.content, query)
        
        return self.safe_execute(_analyze)
    
    def _format_policy_context(self, relevant_docs: List[Dict[str, Any]]) -> str:
        """Format policy documents for LLM context."""
        context_parts = []
        for i, doc in enumerate(relevant_docs):
            metadata = doc.get('metadata', {})
            
            # Create source information
            source_info = []
            if metadata.get('document_type'):
                source_info.append(metadata['document_type'].upper())
            if metadata.get('section_type') and metadata.get('section_id'):
                source_info.append(f"{metadata['section_type']} {metadata['section_id']}")
            if metadata.get('section_title'):
                source_info.append(metadata['section_title'])
            
            source_str = " | ".join(source_info) if source_info else f"Document {i+1}"
            
            context_parts.append(
                f"[{source_str}] (Relevance: {doc.get('score', 0):.3f})\n"
                f"{doc.get('content', '')}\n"
            )
        
        return "\n" + "="*80 + "\n".join(context_parts)
    
    def _parse_policy_response(self, response_content: str, original_query: str) -> Dict[str, Any]:
        """Parse and validate LLM policy analysis response."""
        try:
            result = json.loads(response_content)
            
            # Validate and set defaults for required fields
            defaults = {
                "verdict": PolicyVerdict.BLOCK.value,
                "reasoning": "Unknown",
                "violated_policies": [],
                "suggested_modifications": "",
                "risk_level": RiskLevel.HIGH.value,
                "applicable_regulations": [],
                "compliance_requirements": [],
                "confidence_score": 0.5
            }
            
            for field, default_value in defaults.items():
                if field not in result:
                    result[field] = default_value
            
            # Validate verdict
            valid_verdicts = [v.value for v in PolicyVerdict]
            if result["verdict"] not in valid_verdicts:
                result["verdict"] = PolicyVerdict.BLOCK.value
                result["reasoning"] = f"Invalid verdict format. Defaulting to BLOCK for safety."
            
            # Validate risk level
            valid_risks = [r.value for r in RiskLevel]
            if result["risk_level"] not in valid_risks:
                result["risk_level"] = RiskLevel.HIGH.value
            
            # Ensure confidence score is valid
            try:
                confidence = float(result["confidence_score"])
                result["confidence_score"] = max(0.0, min(1.0, confidence))
            except (ValueError, TypeError):
                result["confidence_score"] = 0.5
            
            # Add metadata
            result["original_query"] = original_query
            result["agent_name"] = self.agent_name
            
            self.logger.info(f"Analysis complete. Verdict: {result['verdict']} (Confidence: {result['confidence_score']:.2f})")
            return result
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Error parsing LLM response: {e}")
            return {
                "verdict": PolicyVerdict.BLOCK.value,
                "reasoning": f"Error in policy analysis response parsing: {str(e)}",
                "violated_policies": [],
                "suggested_modifications": "",
                "risk_level": RiskLevel.HIGH.value,
                "applicable_regulations": [],
                "compliance_requirements": [],
                "confidence_score": 0.0,
                "original_query": original_query,
                "agent_name": self.agent_name
            }
    
    def analyze_query_by_regulation(
        self,
        query: str,
        regulation: str,
        limit: int = 5
    ) -> AgentResult:
        """
        Analyze query against a specific regulation.
        
        Args:
            query: User query
            regulation: Regulation to check against ('gdpr', 'hipaa', 'ccpa')
            limit: Number of relevant chunks to retrieve
            
        Returns:
            AgentResult with regulation-specific analysis
        """
        def _analyze_regulation():
            self.validate_input(query, "query")
            self.validate_input(regulation, "regulation")
            
            # Validate regulation
            supported_regs = [reg.lower() for reg in self.security_config.SUPPORTED_REGULATIONS]
            if regulation.lower() not in supported_regs:
                raise ValidationError(f"Unsupported regulation: {regulation}. Supported: {supported_regs}")
            
            # Get verdict with regulation filter
            verdict_result = self.get_policy_verdict(
                query,
                document_types=[regulation.lower()],
                limit=limit
            )
            
            if verdict_result.success:
                # Add regulation-specific metadata
                verdict_result.data["target_regulation"] = regulation.upper()
                verdict_result.data["regulation_specific"] = True
            
            return verdict_result.data if verdict_result.success else {}
        
        return self.safe_execute(_analyze_regulation)
    
    def get_vector_store_info(self) -> AgentResult:
        """Get information about the underlying vector store."""
        def _get_info():
            info = self.vector_store.get_collection_info()
            return {
                "vector_store_info": info,
                "agent_config": {
                    "collection_name": self.vector_config.collection_name,
                    "qdrant_url": self.vector_config.qdrant_url,
                    "chunk_size": self.vector_config.target_chunk_size
                }
            }
        
        return self.safe_execute(_get_info)
    
    def process(self, input_data: Any) -> AgentResult:
        """
        Process input data (implementation of BaseAgent abstract method).
        
        Args:
            input_data: Dictionary containing query and optional parameters
            
        Returns:
            AgentResult with policy verdict
        """
        if isinstance(input_data, str):
            # Simple string query
            return self.get_policy_verdict(input_data)
        elif isinstance(input_data, dict):
            # Dictionary with query and parameters
            query = input_data.get("query")
            if not query:
                return self.create_error_result("Missing 'query' in input_data")
            
            # Extract optional parameters
            kwargs = {k: v for k, v in input_data.items() if k != "query"}
            return self.get_policy_verdict(query, **kwargs)
        else:
            return self.create_error_result(f"Invalid input type: {type(input_data)}")


# Factory function for creating PolicyAgent with different configurations
def create_policy_agent(
    model: str = "gpt-4.1",
    temperature: float = 0.0,
    collection_name: str = "policy_documents",
    qdrant_url: str = "http://localhost:6333",
    **kwargs
) -> PolicyAgent:
    """
    Factory function to create PolicyAgent with custom configuration.
    
    Args:
        model: LLM model to use
        temperature: LLM temperature
        collection_name: Qdrant collection name
        qdrant_url: Qdrant server URL
        **kwargs: Additional configuration parameters
        
    Returns:
        Configured PolicyAgent instance
    """
    policy_config = PolicyAgentConfig(
        model=model,
        temperature=temperature,
        collection_name=collection_name,
        **{k: v for k, v in kwargs.items() if hasattr(PolicyAgentConfig, k)}
    )
    
    vector_config = VectorStoreConfig(
        collection_name=collection_name,
        qdrant_url=qdrant_url,
        **{k: v for k, v in kwargs.items() if hasattr(VectorStoreConfig, k)}
    )
    
    return PolicyAgent(policy_config, vector_config)


# Global instance for backward compatibility
_policy_agent = None

def get_policy_verdict(query: str) -> Dict[str, Any]:
    """
    Legacy function wrapper for backward compatibility.
    
    Args:
        query: User query to analyze
        
    Returns:
        Policy verdict dictionary
    """
    global _policy_agent
    
    if _policy_agent is None:
        _policy_agent = create_policy_agent()
    
    result = _policy_agent.get_policy_verdict(query)
    return result.data if result.success else {"error": result.error}
