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
from src.g_sia.core.qdrant_vector_store import QdrantPolicyVectorStore
from src.g_sia.core.document_parser import PolicyDocumentParser
from src.g_sia.core.content_aware_chunker import ContentAwareChunker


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
        self.vector_store = QdrantPolicyVectorStore(
            collection_name=collection_name,
            qdrant_url=qdrant_url
        )
        
        # Initialize document processing
        self.document_parser = PolicyDocumentParser()
        self.chunker = ContentAwareChunker(target_chunk_size=800)
        
        self.is_initialized = False
    
    def setup_policies(self, policy_dir: str = "policy_corpus/output", clear_existing: bool = False):
        """Setup policy documents in vector store."""
        policy_path = Path(policy_dir)
        if not policy_path.exists():
            raise ValueError(f"Policy directory not found: {policy_path}")
        
        # Find policy files
        policy_files = []
        for doc_dir in policy_path.iterdir():
            if doc_dir.is_dir():
                policy_files.extend([str(f) for f in doc_dir.glob("*.md")])
        
        if not policy_files:
            raise ValueError(f"No policy documents found in {policy_path}")
        
        # Clear existing if requested
        if clear_existing:
            self.vector_store.clear_collection()
        
        # Process documents
        all_chunks = []
        for file_path in policy_files:
            sections = self.document_parser.parse_document(file_path)
            if sections:
                chunks = self.chunker.chunk_document_sections(sections)
                all_chunks.extend(chunks)
        
        # Store in vector database
        if all_chunks:
            self.vector_store.add_chunks(all_chunks)
            self.is_initialized = True
            return {"processed_files": len(policy_files), "chunks_created": len(all_chunks)}
        else:
            raise ValueError("No chunks created from policy documents")
    
    def get_policy_verdict(self, query: str, limit: int = 8) -> Dict[str, Any]:
        """
        Analyze query against policies and return compliance verdict.
        
        Returns:
            Dict with verdict (ALLOW/REWRITE/BLOCK), reasoning, and recommendations
        """
        if not query or not query.strip():
            raise ValueError("Query cannot be empty")
        
        if not self.is_initialized:
            return {
                "verdict": "BLOCK",
                "reasoning": "Policy agent not initialized. Run setup_policies() first.",
                "confidence": 1.0
            }
        
        # Retrieve relevant policies
        relevant_docs = self.vector_store.search_similar(
            query=query, 
            limit=limit, 
            score_threshold=0.7
        )
        
        if not relevant_docs:
            return {
                "verdict": "BLOCK",
                "reasoning": "No relevant policy context found for analysis",
                "confidence": 0.5
            }
        
        # Format context for analysis
        context = self._format_context(relevant_docs)
        
        # Create analysis prompt
        prompt = f"""You are a compliance expert for healthcare data (HIPAA), privacy (GDPR), and consumer protection (CCPA).

Analyze this query against the policy context and classify as:
- ALLOW: Fully compliant, can process as-is
- REWRITE: Has issues but can be modified to be compliant  
- BLOCK: Violates regulations, must be denied

USER QUERY: {query}

POLICY CONTEXT: {context}

Return JSON with: {{"verdict": "ALLOW|REWRITE|BLOCK", "reasoning": "explanation", "suggested_modifications": "if REWRITE", "confidence": 0.95}}"""
        
        # Get LLM analysis
        response = self.llm.invoke(prompt)
        
        # Parse response
        try:
            result = json.loads(response.content)
            # Ensure required fields
            result.setdefault("verdict", "BLOCK")
            result.setdefault("reasoning", "Analysis failed")
            result.setdefault("confidence", 0.5)
            return result
        except json.JSONDecodeError:
            return {
                "verdict": "BLOCK",
                "reasoning": "Failed to parse compliance analysis",
                "confidence": 0.0
            }
    
    def _format_context(self, docs: List[Dict]) -> str:
        """Format policy documents for LLM context."""
        context_parts = []
        for doc in docs:
            metadata = doc.get('metadata', {})
            source = f"{metadata.get('document_type', 'Unknown').upper()}"
            if metadata.get('section_type'):
                source += f" {metadata['section_type']} {metadata.get('section_id', '')}"
            
            context_parts.append(f"[{source}] {doc.get('content', '')}")
        
        return "\n\n".join(context_parts)


# Simple factory function
def create_policy_agent(model: str = "gpt-4.1", **kwargs) -> PolicyAgent:
    """Create policy agent with custom settings."""
    return PolicyAgent(model=model, **kwargs)
