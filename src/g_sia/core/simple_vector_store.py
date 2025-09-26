"""
Simple vector store for G-SIA Policy Agent.

Provides basic Qdrant operations without over-engineering.
"""

import logging
from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient
from qdrant_client.http import models
from qdrant_client.http.models import Distance, VectorParams, PointStruct
from langchain_openai import OpenAIEmbeddings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SimpleVectorStore:
    """Simple vector store for policy documents."""
    
    def __init__(
        self,
        collection_name: str = "policy_documents",
        qdrant_url: str = "http://localhost:6333",
        embedding_model: str = "text-embedding-ada-002"
    ):
        """
        Initialize simple vector store.
        
        Args:
            collection_name: Qdrant collection name
            qdrant_url: Qdrant server URL  
            embedding_model: OpenAI embedding model
        """
        self.collection_name = collection_name
        
        # Initialize Qdrant client
        self.client = QdrantClient(url=qdrant_url)
        
        # Initialize embeddings
        self.embeddings = OpenAIEmbeddings(model=embedding_model)
        
        # Setup collection
        self._setup_collection()
    
    def _setup_collection(self):
        """Setup Qdrant collection if it doesn't exist."""
        try:
            # Check if collection exists
            collections = self.client.get_collections()
            collection_exists = any(
                col.name == self.collection_name 
                for col in collections.collections
            )
            
            if not collection_exists:
                # Create collection
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=1536,  # OpenAI embedding size
                        distance=Distance.COSINE
                    )
                )
                logger.info(f"Created collection: {self.collection_name}")
            else:
                logger.info(f"Collection exists: {self.collection_name}")
                
        except Exception as e:
            logger.error(f"Error setting up collection: {e}")
            raise
    
    def add_documents(self, documents: List[str], metadata: List[Dict[str, Any]] = None) -> bool:
        """
        Add documents to vector store.
        
        Args:
            documents: List of document texts
            metadata: Optional metadata for each document
            
        Returns:
            Success status
        """
        try:
            logger.info(f"Adding {len(documents)} documents to vector store")
            
            # Generate embeddings
            embeddings = self.embeddings.embed_documents(documents)
            
            # Prepare points
            points = []
            for i, (doc, embedding) in enumerate(zip(documents, embeddings)):
                point = PointStruct(
                    id=i,
                    vector=embedding,
                    payload={
                        "text": doc,
                        **(metadata[i] if metadata and i < len(metadata) else {})
                    }
                )
                points.append(point)
            
            # Upload to Qdrant
            self.client.upsert(
                collection_name=self.collection_name,
                points=points
            )
            
            logger.info(f"Successfully added {len(documents)} documents")
            return True
            
        except Exception as e:
            logger.error(f"Error adding documents: {e}")
            return False
    
    def search(
        self, 
        query: str, 
        limit: int = 8, 
        score_threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        """
        Search for similar documents.
        
        Args:
            query: Search query
            limit: Maximum results to return
            score_threshold: Minimum similarity score
            
        Returns:
            List of search results
        """
        try:
            # Generate query embedding
            query_embedding = self.embeddings.embed_query(query)
            
            # Search in Qdrant
            results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                limit=limit,
                score_threshold=score_threshold,
                with_payload=True
            )
            
            # Format results
            formatted_results = []
            for result in results:
                # Check for text in different possible fields
                text_content = (
                    result.payload.get("text", "") or 
                    result.payload.get("content", "") or 
                    result.payload.get("chunk_text", "") or
                    ""
                )
                
                formatted_results.append({
                    "text": text_content,
                    "score": result.score,
                    "metadata": {k: v for k, v in result.payload.items() if k not in ["text", "content", "chunk_text"]}
                })
            
            logger.debug(f"Found {len(formatted_results)} similar documents")
            return formatted_results
            
        except Exception as e:
            logger.error(f"Error searching documents: {e}")
            return []
    
    def get_collection_info(self) -> Dict[str, Any]:
        """Get basic collection information."""
        try:
            info = self.client.get_collection(self.collection_name)
            return {
                "name": self.collection_name,
                "status": "active",
                "points_count": getattr(info, 'points_count', 0),
                "vectors_count": getattr(info, 'vectors_count', 0)
            }
        except Exception as e:
            logger.error(f"Error getting collection info: {e}")
            return {
                "name": self.collection_name,
                "status": "unknown",
                "points_count": 0,
                "vectors_count": 0
            }
    
    def clear_collection(self) -> bool:
        """Clear all documents from collection."""
        try:
            # Delete collection and recreate it
            self.client.delete_collection(self.collection_name)
            self._setup_collection()
            logger.info(f"Cleared collection: {self.collection_name}")
            return True
        except Exception as e:
            logger.error(f"Error clearing collection: {e}")
            return False


# Global vector store instance  
_vector_store_instance = None

def get_vector_store(
    collection_name: str = "policy_documents",
    qdrant_url: str = "http://localhost:6333"
) -> SimpleVectorStore:
    """Get global vector store instance."""
    global _vector_store_instance
    if _vector_store_instance is None:
        _vector_store_instance = SimpleVectorStore(
            collection_name=collection_name,
            qdrant_url=qdrant_url
        )
    return _vector_store_instance


if __name__ == "__main__":
    # Test vector store
    try:
        vs = SimpleVectorStore(collection_name="test_collection")
        
        print("Testing vector store...")
        
        # Test adding documents
        test_docs = [
            "GDPR protects personal data privacy",
            "HIPAA ensures healthcare data security", 
            "Data subjects have the right to access their data"
        ]
        
        success = vs.add_documents(test_docs)
        if success:
            print("✅ Documents added successfully!")
            
            # Test search
            results = vs.search("data privacy rights", limit=2)
            print(f"🔍 Found {len(results)} similar documents:")
            for result in results:
                print(f"  - Score: {result['score']:.3f}")
                print(f"    Text: {result['text'][:50]}...")
            
            # Show collection info
            info = vs.get_collection_info()
            print(f"📊 Collection info: {info}")
            
        else:
            print("❌ Failed to add documents!")
            
    except Exception as e:
        print(f"❌ Error: {e}")
