"""
Paper Corpus Management Module.

This module provides functionality for indexing and semantically searching
research papers using ChromaDB vector database.
"""

from __future__ import annotations

from typing import List, Optional, Dict, Any
from pathlib import Path
import chromadb
from chromadb.config import Settings
from pydantic import BaseModel, Field

# ChromaDB configuration
CHROMA_DIR = Path(__file__).parent.parent / "data" / "chroma"
CHROMA_DIR.mkdir(parents=True, exist_ok=True)


# Pydantic Models
class Paper(BaseModel):
    """Schema for a research paper."""

    paper_id: str = Field(..., description="Unique paper identifier")
    title: str = Field(..., description="Paper title")
    abstract: Optional[str] = Field(None, description="Paper abstract")
    full_text: Optional[str] = Field(None, description="Full paper text")
    authors: List[str] = Field(default_factory=list, description="List of authors")
    year: Optional[int] = Field(None, description="Publication year")
    journal: Optional[str] = Field(None, description="Journal or venue")
    doi: Optional[str] = Field(None, description="DOI")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    class Config:
        json_schema_extra = {
            "example": {
                "paper_id": "batley2024_blackleg",
                "title": "Novel genetic markers for blackleg resistance in canola",
                "abstract": "This study identifies new genetic markers...",
                "authors": ["Batley, J.", "Smith, A."],
                "year": 2024,
                "journal": "Plant Genomics",
                "doi": "10.1234/pg.2024.001"
            }
        }


class SearchResult(BaseModel):
    """Schema for a search result."""

    paper_id: str
    title: str
    abstract: Optional[str]
    score: float
    metadata: Dict[str, Any]


class PaperCorpusManager:
    """Manager class for paper corpus operations using ChromaDB."""

    def __init__(self, collection_name: str = "batley_lab_papers"):
        """
        Initialize the paper corpus manager.

        Args:
            collection_name: Name of the ChromaDB collection

        Example:
            >>> manager = PaperCorpusManager()
        """
        self.collection_name = collection_name

        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=str(CHROMA_DIR),
            settings=Settings(
                anonymized_telemetry=False,
            )
        )

        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"description": "Research papers for semantic search"}
        )

    def index_paper(
        self,
        paper_id: str,
        title: str,
        abstract: Optional[str] = None,
        full_text: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Index a paper in the ChromaDB collection.

        Args:
            paper_id: Unique paper identifier
            title: Paper title
            abstract: Paper abstract
            full_text: Full paper text
            metadata: Additional metadata

        Returns:
            True if indexed successfully

        Example:
            >>> manager = PaperCorpusManager()
            >>> manager.index_paper(
            ...     paper_id="batley2024_blackleg",
            ...     title="Novel genetic markers for blackleg resistance",
            ...     abstract="This study identifies new genetic markers..."
            ... )
        """
        # Combine text for embedding
        text_parts = [title]
        if abstract:
            text_parts.append(abstract)
        if full_text:
            text_parts.append(full_text)

        document_text = " ".join(text_parts)

        # Prepare metadata
        paper_metadata = {
            "title": title,
            "has_abstract": abstract is not None,
            "has_full_text": full_text is not None,
        }
        if metadata:
            paper_metadata.update(metadata)

        # Add to collection
        self.collection.add(
            ids=[paper_id],
            documents=[document_text],
            metadatas=[paper_metadata]
        )

        return True

    def index_papers_bulk(self, papers: List[Paper]) -> int:
        """
        Index multiple papers in bulk.

        Args:
            papers: List of Paper objects to index

        Returns:
            Number of papers indexed

        Example:
            >>> manager = PaperCorpusManager()
            >>> papers = [
            ...     Paper(paper_id="p1", title="Paper 1", abstract="Abstract 1"),
            ...     Paper(paper_id="p2", title="Paper 2", abstract="Abstract 2")
            ... ]
            >>> count = manager.index_papers_bulk(papers)
        """
        ids = []
        documents = []
        metadatas = []

        for paper in papers:
            # Combine text for embedding
            text_parts = [paper.title]
            if paper.abstract:
                text_parts.append(paper.abstract)
            if paper.full_text:
                text_parts.append(paper.full_text)

            document_text = " ".join(text_parts)

            # Prepare metadata
            paper_metadata = {
                "title": paper.title,
                "has_abstract": paper.abstract is not None,
                "has_full_text": paper.full_text is not None,
                "authors": ",".join(paper.authors) if paper.authors else "",
                "year": paper.year or 0,
                "journal": paper.journal or "",
                "doi": paper.doi or "",
            }
            paper_metadata.update(paper.metadata)

            ids.append(paper.paper_id)
            documents.append(document_text)
            metadatas.append(paper_metadata)

        # Add to collection
        self.collection.add(
            ids=ids,
            documents=documents,
            metadatas=metadatas
        )

        return len(papers)

    def semantic_search(
        self,
        query: str,
        top_k: int = 10,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        """
        Perform semantic search on the paper corpus.

        Args:
            query: Search query text
            top_k: Number of results to return
            filter_metadata: Optional metadata filter (e.g., {"year": 2024})

        Returns:
            List of search results ordered by relevance

        Example:
            >>> manager = PaperCorpusManager()
            >>> results = manager.semantic_search(
            ...     query="blackleg resistance mechanisms",
            ...     top_k=5
            ... )
            >>> for result in results:
            ...     print(f"{result.title} (score: {result.score})")
        """
        # Perform query
        results = self.collection.query(
            query_texts=[query],
            n_results=top_k,
            where=filter_metadata
        )

        # Convert to SearchResult objects
        search_results = []
        if results["ids"] and results["ids"][0]:
            for i, paper_id in enumerate(results["ids"][0]):
                metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                distance = results["distances"][0][i] if results["distances"] else 0.0

                # Convert distance to similarity score (1 - distance)
                score = 1.0 - distance

                search_results.append(SearchResult(
                    paper_id=paper_id,
                    title=metadata.get("title", ""),
                    abstract=None,  # Abstract not stored in metadata
                    score=score,
                    metadata=metadata
                ))

        return search_results

    def get_paper(self, paper_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a specific paper by ID.

        Args:
            paper_id: Paper identifier

        Returns:
            Paper data or None if not found

        Example:
            >>> manager = PaperCorpusManager()
            >>> paper = manager.get_paper("batley2024_blackleg")
        """
        try:
            results = self.collection.get(
                ids=[paper_id],
                include=["metadatas", "documents"]
            )

            if results["ids"]:
                return {
                    "paper_id": results["ids"][0],
                    "document": results["documents"][0] if results["documents"] else None,
                    "metadata": results["metadatas"][0] if results["metadatas"] else {}
                }
        except Exception:
            pass

        return None

    def delete_paper(self, paper_id: str) -> bool:
        """
        Delete a paper from the corpus.

        Args:
            paper_id: Paper identifier

        Returns:
            True if deleted successfully

        Example:
            >>> manager = PaperCorpusManager()
            >>> success = manager.delete_paper("batley2024_blackleg")
        """
        try:
            self.collection.delete(ids=[paper_id])
            return True
        except Exception:
            return False

    def get_collection_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the paper corpus.

        Returns:
            Dictionary with collection statistics

        Example:
            >>> manager = PaperCorpusManager()
            >>> stats = manager.get_collection_stats()
            >>> print(f"Total papers: {stats['count']}")
        """
        count = self.collection.count()
        return {
            "collection_name": self.collection_name,
            "count": count,
            "path": str(CHROMA_DIR)
        }

    def get_references(self, paper_ids: List[str]) -> List[Dict[str, Any]]:
        """
        Get formatted references for a list of papers.

        Args:
            paper_ids: List of paper identifiers

        Returns:
            List of paper references with metadata

        Example:
            >>> manager = PaperCorpusManager()
            >>> refs = manager.get_references(["batley2024_blackleg", "smith2023_genomics"])
            >>> for ref in refs:
            ...     print(f"{ref['title']} - {ref['metadata'].get('year')}")
        """
        references = []

        for paper_id in paper_ids:
            paper = self.get_paper(paper_id)
            if paper:
                references.append({
                    "paper_id": paper_id,
                    "title": paper["metadata"].get("title", ""),
                    "authors": paper["metadata"].get("authors", ""),
                    "year": paper["metadata"].get("year", ""),
                    "journal": paper["metadata"].get("journal", ""),
                    "doi": paper["metadata"].get("doi", ""),
                    "metadata": paper["metadata"]
                })

        return references

    def clear_collection(self) -> bool:
        """
        Clear all papers from the collection.

        WARNING: This will delete all indexed papers!

        Returns:
            True if cleared successfully

        Example:
            >>> manager = PaperCorpusManager()
            >>> manager.clear_collection()
        """
        try:
            # Delete the collection and recreate it
            self.client.delete_collection(name=self.collection_name)
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "Research papers for semantic search"}
            )
            return True
        except Exception:
            return False
