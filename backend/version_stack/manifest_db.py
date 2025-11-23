"""
Manifest Database Module

Provides SQLAlchemy models and CRUD operations for version manifests.
Stores version metadata, content hashes, lineage, and optional blockchain proofs.
"""

import json
from datetime import datetime
from typing import Any, Dict, List, Optional, Union

from sqlalchemy import (
    Column,
    String,
    DateTime,
    Text,
    create_engine,
    Index,
)
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy.pool import StaticPool

Base = declarative_base()


class VersionManifest(Base):
    """
    SQLAlchemy model for version manifests.

    Stores comprehensive metadata about versioned outputs including:
    - Semantic version ID
    - SHA-256 content hash
    - Creation timestamp and author
    - Parent version lineage
    - Custom metadata (JSON)
    - Optional blockchain proof
    """

    __tablename__ = 'version_manifests'

    # Primary identifier
    version_id = Column(String(255), primary_key=True, nullable=False)

    # Content identification
    content_hash = Column(String(64), nullable=False, index=True)

    # Temporal metadata
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    # Authorship
    created_by = Column(String(255), nullable=False)

    # Lineage tracking (JSON array of parent version IDs)
    parent_versions = Column(Text, nullable=False, default='[]')

    # Custom metadata (JSON object) - renamed to avoid SQLAlchemy reserved keyword
    metadata_json = Column(Text, nullable=False, default='{}')

    # Optional blockchain proof
    blockchain_proof = Column(Text, nullable=True)

    # Indexes for common queries
    __table_args__ = (
        Index('ix_version_manifests_created_at', 'created_at'),
        Index('ix_version_manifests_created_by', 'created_by'),
    )

    def to_dict(self) -> Dict[str, Any]:
        """Convert manifest to dictionary."""
        return {
            'version_id': self.version_id,
            'content_hash': self.content_hash,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'created_by': self.created_by,
            'parent_versions': json.loads(self.parent_versions),
            'metadata': json.loads(self.metadata_json),
            'blockchain_proof': self.blockchain_proof,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'VersionManifest':
        """Create manifest from dictionary."""
        return cls(
            version_id=data['version_id'],
            content_hash=data['content_hash'],
            created_at=datetime.fromisoformat(data['created_at']) if isinstance(data.get('created_at'), str) else data.get('created_at'),
            created_by=data['created_by'],
            parent_versions=json.dumps(data.get('parent_versions', [])),
            metadata_json=json.dumps(data.get('metadata', {})),
            blockchain_proof=data.get('blockchain_proof'),
        )

    def __repr__(self) -> str:
        return f"<VersionManifest(version_id='{self.version_id}', hash='{self.content_hash[:8]}...')>"


class ManifestDB:
    """
    Database interface for version manifests.

    Provides CRUD operations and querying capabilities for version tracking.
    """

    def __init__(self, database_url: str = "sqlite:///:memory:", echo: bool = False):
        """
        Initialize database connection.

        Args:
            database_url: SQLAlchemy database URL
                         Default: in-memory SQLite (for testing)
                         Production example: "postgresql://user:pass@localhost/dbname"
            echo: Enable SQL query logging
        """
        # Use StaticPool for SQLite in-memory databases to avoid connection issues
        if database_url == "sqlite:///:memory:":
            self.engine = create_engine(
                database_url,
                echo=echo,
                connect_args={"check_same_thread": False},
                poolclass=StaticPool
            )
        else:
            self.engine = create_engine(database_url, echo=echo)

        self.SessionLocal = sessionmaker(bind=self.engine)

        # Create tables if they don't exist
        Base.metadata.create_all(self.engine)

    def get_session(self) -> Session:
        """Get a new database session."""
        return self.SessionLocal()

    def create_manifest(
        self,
        version_id: str,
        content_hash: str,
        created_by: str,
        parent_versions: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        blockchain_proof: Optional[str] = None,
        created_at: Optional[datetime] = None,
    ) -> VersionManifest:
        """
        Create a new version manifest.

        Args:
            version_id: Semantic version identifier (e.g., "1.0.0", "2.1.3-beta")
            content_hash: SHA-256 hash of content
            created_by: Author/creator identifier
            parent_versions: List of parent version IDs
            metadata: Custom metadata dictionary
            blockchain_proof: Optional blockchain proof string
            created_at: Creation timestamp (defaults to now)

        Returns:
            Created VersionManifest instance

        Raises:
            ValueError: If version_id already exists
        """
        session = self.get_session()
        try:
            # Check if version already exists
            existing = session.query(VersionManifest).filter_by(version_id=version_id).first()
            if existing:
                raise ValueError(f"Version '{version_id}' already exists")

            manifest = VersionManifest(
                version_id=version_id,
                content_hash=content_hash,
                created_by=created_by,
                parent_versions=json.dumps(parent_versions or []),
                metadata_json=json.dumps(metadata or {}),
                blockchain_proof=blockchain_proof,
                created_at=created_at or datetime.utcnow(),
            )

            session.add(manifest)
            session.commit()
            session.refresh(manifest)
            return manifest
        finally:
            session.close()

    def get_version(self, version_id: str) -> Optional[VersionManifest]:
        """
        Retrieve manifest by version ID.

        Args:
            version_id: Version identifier to retrieve

        Returns:
            VersionManifest if found, None otherwise
        """
        session = self.get_session()
        try:
            return session.query(VersionManifest).filter_by(version_id=version_id).first()
        finally:
            session.close()

    def find_versions_by_hash(self, content_hash: str) -> List[VersionManifest]:
        """
        Find all versions with a specific content hash.

        Useful for identifying duplicate content or finding all versions
        of the same content.

        Args:
            content_hash: SHA-256 hash to search for

        Returns:
            List of matching VersionManifest instances
        """
        session = self.get_session()
        try:
            return session.query(VersionManifest).filter_by(content_hash=content_hash).all()
        finally:
            session.close()

    def find_versions_by_creator(self, created_by: str) -> List[VersionManifest]:
        """
        Find all versions by a specific creator.

        Args:
            created_by: Creator identifier

        Returns:
            List of VersionManifest instances
        """
        session = self.get_session()
        try:
            return session.query(VersionManifest).filter_by(created_by=created_by).order_by(VersionManifest.created_at.desc()).all()
        finally:
            session.close()

    def search_versions_by_metadata(
        self,
        filters: Dict[str, Any],
        limit: Optional[int] = None
    ) -> List[VersionManifest]:
        """
        Search versions by metadata fields.

        Note: This performs JSON field matching. For complex queries,
        consider using PostgreSQL's native JSON operators.

        Args:
            filters: Dictionary of metadata key-value pairs to match
            limit: Maximum number of results to return

        Returns:
            List of matching VersionManifest instances
        """
        session = self.get_session()
        try:
            query = session.query(VersionManifest)

            # Filter by checking if metadata JSON contains all filter key-value pairs
            all_versions = query.all()
            matching = []

            for version in all_versions:
                version_metadata = json.loads(version.metadata_json)
                if all(version_metadata.get(k) == v for k, v in filters.items()):
                    matching.append(version)

            # Apply limit
            if limit:
                matching = matching[:limit]

            return matching
        finally:
            session.close()

    def get_lineage(self, version_id: str) -> List[VersionManifest]:
        """
        Get full ancestor lineage of a version.

        Recursively retrieves all parent versions up to the root.

        Args:
            version_id: Version to get lineage for

        Returns:
            List of VersionManifest instances from immediate parents to roots
            Empty list if version not found or has no parents
        """
        session = self.get_session()
        try:
            lineage = []
            visited = set()
            to_process = [version_id]

            while to_process:
                current_id = to_process.pop(0)

                # Avoid cycles
                if current_id in visited:
                    continue
                visited.add(current_id)

                # Get current version
                version = session.query(VersionManifest).filter_by(version_id=current_id).first()
                if not version:
                    continue

                # Skip the original version (don't include it in lineage)
                if current_id != version_id:
                    lineage.append(version)

                # Add parents to process queue
                parent_ids = json.loads(version.parent_versions)
                to_process.extend(parent_ids)

            return lineage
        finally:
            session.close()

    def update_manifest(
        self,
        version_id: str,
        metadata: Optional[Dict[str, Any]] = None,
        blockchain_proof: Optional[str] = None,
    ) -> Optional[VersionManifest]:
        """
        Update manifest metadata or blockchain proof.

        Note: Version ID, content hash, creator, and creation date are immutable.

        Args:
            version_id: Version to update
            metadata: New metadata to merge with existing
            blockchain_proof: Blockchain proof to set

        Returns:
            Updated VersionManifest or None if not found
        """
        session = self.get_session()
        try:
            manifest = session.query(VersionManifest).filter_by(version_id=version_id).first()
            if not manifest:
                return None

            if metadata is not None:
                # Merge metadata
                existing_metadata = json.loads(manifest.metadata_json)
                existing_metadata.update(metadata)
                manifest.metadata_json = json.dumps(existing_metadata)

            if blockchain_proof is not None:
                manifest.blockchain_proof = blockchain_proof

            session.commit()
            session.refresh(manifest)
            return manifest
        finally:
            session.close()

    def delete_manifest(self, version_id: str) -> bool:
        """
        Delete a version manifest.

        Args:
            version_id: Version to delete

        Returns:
            True if deleted, False if not found
        """
        session = self.get_session()
        try:
            manifest = session.query(VersionManifest).filter_by(version_id=version_id).first()
            if not manifest:
                return False

            session.delete(manifest)
            session.commit()
            return True
        finally:
            session.close()

    def list_all_versions(
        self,
        limit: Optional[int] = None,
        offset: int = 0,
        order_by: str = 'created_at'
    ) -> List[VersionManifest]:
        """
        List all version manifests.

        Args:
            limit: Maximum number of results
            offset: Number of results to skip
            order_by: Field to order by (created_at, version_id, created_by)

        Returns:
            List of VersionManifest instances
        """
        session = self.get_session()
        try:
            query = session.query(VersionManifest)

            # Order by specified field
            if order_by == 'created_at':
                query = query.order_by(VersionManifest.created_at.desc())
            elif order_by == 'version_id':
                query = query.order_by(VersionManifest.version_id)
            elif order_by == 'created_by':
                query = query.order_by(VersionManifest.created_by)

            # Apply offset and limit
            query = query.offset(offset)
            if limit:
                query = query.limit(limit)

            return query.all()
        finally:
            session.close()
