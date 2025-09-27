"""
Simple document chunker for G-SIA.

Provides basic text chunking without NLP complexity.
"""

import re
import logging
from typing import List, Dict, Any
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SimpleChunker:
    """Simple text chunker for policy documents."""
    
    def __init__(
        self,
        chunk_size: int = 800,
        overlap: int = 100,
        separators: List[str] = None
    ):
        """
        Initialize simple chunker.
        
        Args:
            chunk_size: Target chunk size in characters
            overlap: Overlap between chunks
            separators: Text separators to split on
        """
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.separators = separators or ["\n\n", "\n", ". ", " "]
    
    def clean_text(self, text: str) -> str:
        """Clean text by removing excessive whitespace."""
        # Remove multiple newlines
        text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)
        # Remove excessive spaces
        text = re.sub(r'[ \t]+', ' ', text)
        # Remove line numbers (common in policy docs)
        text = re.sub(r'^\d+\|\s*', '', text, flags=re.MULTILINE)
        return text.strip()
    
    def split_text(self, text: str) -> List[str]:
        """
        Split text into chunks using separators.
        
        Args:
            text: Text to split
            
        Returns:
            List of text chunks
        """
        # Clean the text first
        text = self.clean_text(text)
        
        # If text is smaller than chunk size, return as is
        if len(text) <= self.chunk_size:
            return [text]
        
        chunks = []
        current_chunk = ""
        
        # Split by separators in order of preference
        for separator in self.separators:
            if separator in text:
                parts = text.split(separator)
                
                for part in parts:
                    part = part.strip()
                    if not part:
                        continue
                    
                    # If adding this part would exceed chunk size
                    if len(current_chunk) + len(part) + len(separator) > self.chunk_size:
                        if current_chunk:
                            chunks.append(current_chunk.strip())
                            
                            # Start new chunk with overlap
                            if self.overlap > 0 and len(current_chunk) > self.overlap:
                                current_chunk = current_chunk[-self.overlap:] + separator + part
                            else:
                                current_chunk = part
                        else:
                            # Part is too large, split it further
                            if len(part) > self.chunk_size:
                                # Force split large parts
                                for i in range(0, len(part), self.chunk_size - self.overlap):
                                    chunk_part = part[i:i + self.chunk_size]
                                    if chunk_part.strip():
                                        chunks.append(chunk_part.strip())
                            else:
                                current_chunk = part
                    else:
                        # Add part to current chunk
                        if current_chunk:
                            current_chunk += separator + part
                        else:
                            current_chunk = part
                
                # Add final chunk
                if current_chunk.strip():
                    chunks.append(current_chunk.strip())
                
                break  # Use first separator that works
        
        # If no separators worked, force split
        if not chunks and text:
            for i in range(0, len(text), self.chunk_size - self.overlap):
                chunk = text[i:i + self.chunk_size]
                if chunk.strip():
                    chunks.append(chunk.strip())
        
        return chunks
    
    def chunk_document(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Chunk a document file.
        
        Args:
            file_path: Path to document file
            
        Returns:
            List of chunks with metadata
        """
        try:
            # Read file
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Split into chunks
            text_chunks = self.split_text(content)
            
            # Create chunks with metadata
            chunks = []
            for i, chunk_text in enumerate(text_chunks):
                chunks.append({
                    "text": chunk_text,
                    "chunk_id": f"{Path(file_path).stem}_chunk_{i}",
                    "source_file": str(file_path),
                    "chunk_index": i,
                    "word_count": len(chunk_text.split()),
                    "char_count": len(chunk_text)
                })
            
            logger.info(f"Created {len(chunks)} chunks from {file_path}")
            return chunks
            
        except Exception as e:
            logger.error(f"Error chunking document {file_path}: {e}")
            return []
    
    def chunk_text_with_metadata(self, text: str, source_id: str = "unknown") -> List[Dict[str, Any]]:
        """
        Chunk text and return with metadata.
        
        Args:
            text: Text to chunk
            source_id: Identifier for the source
            
        Returns:
            List of chunks with metadata
        """
        text_chunks = self.split_text(text)
        
        chunks = []
        for i, chunk_text in enumerate(text_chunks):
            chunks.append({
                "text": chunk_text,
                "chunk_id": f"{source_id}_chunk_{i}",
                "source_id": source_id,
                "chunk_index": i,
                "word_count": len(chunk_text.split()),
                "char_count": len(chunk_text)
            })
        
        return chunks


def load_policy_documents(policy_dir: str = "policy_corpus/output") -> List[Dict[str, Any]]:
    """
    Load and chunk policy documents from directory.
    
    Args:
        policy_dir: Directory containing policy documents
        
    Returns:
        List of chunked documents with metadata
    """
    chunker = SimpleChunker(chunk_size=800, overlap=100)
    all_chunks = []
    
    policy_path = Path(policy_dir)
    if not policy_path.exists():
        logger.warning(f"Policy directory not found: {policy_dir}")
        return []
    
    # Find markdown files
    md_files = list(policy_path.rglob("*.md"))
    logger.info(f"Found {len(md_files)} policy documents")
    
    for md_file in md_files:
        try:
            # Determine document type from path
            doc_type = "unknown"
            if "gdpr" in str(md_file).lower():
                doc_type = "gdpr"
            elif "hipaa" in str(md_file).lower():
                doc_type = "hipaa"
            elif "ccpa" in str(md_file).lower():
                doc_type = "ccpa"
            
            # Chunk the document
            chunks = chunker.chunk_document(str(md_file))
            
            # Add document type to metadata
            for chunk in chunks:
                chunk["document_type"] = doc_type
                chunk["regulation"] = doc_type.upper()
            
            all_chunks.extend(chunks)
            logger.debug(f"Added {len(chunks)} chunks from {md_file.name}")
            
        except Exception as e:
            logger.error(f"Error processing {md_file}: {e}")
    
    logger.info(f"Total chunks created: {len(all_chunks)}")
    return all_chunks


if __name__ == "__main__":
    # Test chunker
    chunker = SimpleChunker(chunk_size=200, overlap=50)
    
    # Test with sample text
    sample_text = """
    GDPR Article 1: Subject-matter and objectives
    
    This Regulation lays down rules relating to the protection of natural persons with regard to the processing of personal data and rules relating to the free movement of personal data.
    
    This Regulation protects fundamental rights and freedoms of natural persons and in particular their right to the protection of personal data.
    
    The free movement of personal data within the Union shall be neither restricted nor prohibited for reasons connected with the protection of natural persons with regard to the processing of personal data.
    """
    
    chunks = chunker.split_text(sample_text)
    print(f"Created {len(chunks)} chunks:")
    for i, chunk in enumerate(chunks):
        print(f"  Chunk {i+1} ({len(chunk)} chars): {chunk[:50]}...")
    
    # Test loading policy documents
    print(f"\nTesting policy document loading...")
    policy_chunks = load_policy_documents()
    print(f"Loaded {len(policy_chunks)} total chunks from policy documents")





