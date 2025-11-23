"""
Version Stack Manager

High-level interface for version management, export/import, and provenance tracking.
Orchestrates hash generation, manifest storage, and version lineage.
"""

import json
import os
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from .hash_generator import generate_hash, verify_hash
from .manifest_db import ManifestDB, VersionManifest


class VersionStackManager:
    """
    High-level manager for the Version Stack system.

    Provides a clean interface for:
    - Creating versioned outputs
    - Linking version lineage
    - Exporting with full provenance
    - Importing and validating versions
    """

    def __init__(self, database_url: str = "sqlite:///:memory:", echo: bool = False):
        """
        Initialize Version Stack Manager.

        Args:
            database_url: SQLAlchemy database URL
            echo: Enable SQL query logging
        """
        self.db = ManifestDB(database_url=database_url, echo=echo)

    def create_version(
        self,
        content: Union[str, bytes],
        created_by: str,
        metadata: Optional[Dict[str, Any]] = None,
        version_id: Optional[str] = None,
        parent_versions: Optional[List[str]] = None,
        blockchain_proof: Optional[str] = None,
    ) -> VersionManifest:
        """
        Create a new version with automatic hash generation.

        Args:
            content: Content to version (text or bytes)
            created_by: Creator/author identifier
            metadata: Custom metadata dictionary
            version_id: Semantic version ID (auto-generated if not provided)
            parent_versions: List of parent version IDs for lineage
            blockchain_proof: Optional blockchain proof

        Returns:
            Created VersionManifest

        Raises:
            ValueError: If version_id already exists or is invalid

        Examples:
            >>> manager = VersionStackManager()
            >>> manifest = manager.create_version(
            ...     content="Research findings...",
            ...     created_by="researcher@example.com",
            ...     metadata={"project": "AF-001", "type": "report"}
            ... )
        """
        # Generate content hash
        content_hash = generate_hash(content)

        # Auto-generate version ID if not provided
        if version_id is None:
            version_id = self._generate_version_id(created_by)

        # Validate version ID format (basic semver check)
        if not self._is_valid_version_id(version_id):
            raise ValueError(
                f"Invalid version_id '{version_id}'. "
                "Use semantic versioning format (e.g., '1.0.0', '2.1.3-beta')"
            )

        # Create manifest in database
        manifest = self.db.create_manifest(
            version_id=version_id,
            content_hash=content_hash,
            created_by=created_by,
            parent_versions=parent_versions,
            metadata=metadata,
            blockchain_proof=blockchain_proof,
        )

        return manifest

    def link_versions(
        self,
        parent_ids: List[str],
        child_version_id: str
    ) -> Optional[VersionManifest]:
        """
        Link existing versions by updating parent relationships.

        Args:
            parent_ids: List of parent version IDs to link
            child_version_id: Child version to update

        Returns:
            Updated VersionManifest or None if child not found

        Raises:
            ValueError: If any parent version doesn't exist
        """
        # Validate all parent versions exist
        for parent_id in parent_ids:
            parent = self.db.get_version(parent_id)
            if not parent:
                raise ValueError(f"Parent version '{parent_id}' not found")

        # Get current child version
        child = self.db.get_version(child_version_id)
        if not child:
            return None

        # Merge parent lists (avoid duplicates)
        existing_parents = json.loads(child.parent_versions)
        updated_parents = list(set(existing_parents + parent_ids))

        # Update in database
        session = self.db.get_session()
        try:
            child.parent_versions = json.dumps(updated_parents)
            session.add(child)
            session.commit()
            session.refresh(child)
            return child
        finally:
            session.close()

    def export_version(
        self,
        version_id: str,
        content: Union[str, bytes],
        output_path: str,
        include_lineage: bool = True,
    ) -> str:
        """
        Export version with full provenance as a ZIP file.

        Creates a ZIP archive containing:
        - manifest.json: Version manifest metadata
        - content: The actual content file
        - lineage.json: Ancestor lineage (if include_lineage=True)

        Args:
            version_id: Version to export
            content: Content to include in export
            output_path: Path for output ZIP file
            include_lineage: Include full ancestor lineage

        Returns:
            Path to created ZIP file

        Raises:
            ValueError: If version not found or hash mismatch
        """
        # Get version manifest
        manifest = self.db.get_version(version_id)
        if not manifest:
            raise ValueError(f"Version '{version_id}' not found")

        # Verify content hash matches
        if not verify_hash(content, manifest.content_hash):
            raise ValueError(
                f"Content hash mismatch for version '{version_id}'. "
                f"Expected: {manifest.content_hash}, "
                f"Got: {generate_hash(content)}"
            )

        # Ensure output path has .zip extension
        if not output_path.endswith('.zip'):
            output_path += '.zip'

        # Create ZIP archive
        with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            # Write manifest
            manifest_json = json.dumps(manifest.to_dict(), indent=2)
            zf.writestr('manifest.json', manifest_json)

            # Write content
            if isinstance(content, str):
                zf.writestr('content.txt', content)
            else:
                zf.writestr('content.bin', content)

            # Write lineage if requested
            if include_lineage:
                lineage = self.db.get_lineage(version_id)
                lineage_data = [m.to_dict() for m in lineage]
                lineage_json = json.dumps(lineage_data, indent=2)
                zf.writestr('lineage.json', lineage_json)

        return output_path

    def import_version(
        self,
        zip_path: str,
        validate_hash: bool = True,
        overwrite: bool = False,
    ) -> VersionManifest:
        """
        Import version from ZIP archive.

        Reads ZIP file, validates content hash, and stores manifest in database.

        Args:
            zip_path: Path to ZIP file to import
            validate_hash: Verify content hash matches manifest
            overwrite: Overwrite existing version if it exists

        Returns:
            Imported VersionManifest

        Raises:
            ValueError: If ZIP is invalid, hash mismatch, or version exists
            FileNotFoundError: If ZIP file not found
        """
        if not os.path.exists(zip_path):
            raise FileNotFoundError(f"ZIP file not found: {zip_path}")

        # Read ZIP contents
        with zipfile.ZipFile(zip_path, 'r') as zf:
            # Read manifest
            if 'manifest.json' not in zf.namelist():
                raise ValueError("ZIP file missing manifest.json")

            manifest_data = json.loads(zf.read('manifest.json').decode('utf-8'))

            # Read content
            content = None
            if 'content.txt' in zf.namelist():
                content = zf.read('content.txt').decode('utf-8')
            elif 'content.bin' in zf.namelist():
                content = zf.read('content.bin')
            else:
                raise ValueError("ZIP file missing content (content.txt or content.bin)")

            # Validate hash if requested
            if validate_hash:
                expected_hash = manifest_data['content_hash']
                if not verify_hash(content, expected_hash):
                    raise ValueError(
                        f"Content hash mismatch. "
                        f"Expected: {expected_hash}, "
                        f"Got: {generate_hash(content)}"
                    )

            # Check if version already exists
            version_id = manifest_data['version_id']
            existing = self.db.get_version(version_id)

            if existing and not overwrite:
                raise ValueError(
                    f"Version '{version_id}' already exists. "
                    "Use overwrite=True to replace."
                )

            if existing and overwrite:
                self.db.delete_manifest(version_id)

            # Create manifest in database
            manifest = VersionManifest.from_dict(manifest_data)
            session = self.db.get_session()
            try:
                session.add(manifest)
                session.commit()
                session.refresh(manifest)
                return manifest
            finally:
                session.close()

    def export_multiple_versions(
        self,
        version_ids: List[str],
        content_map: Dict[str, Union[str, bytes]],
        output_path: str,
    ) -> str:
        """
        Export multiple versions with shared lineage.

        Useful for exporting a complete research package or project snapshot.

        Args:
            version_ids: List of version IDs to export
            content_map: Dictionary mapping version_id to content
            output_path: Path for output ZIP file

        Returns:
            Path to created ZIP file

        Raises:
            ValueError: If any version not found or content missing
        """
        # Validate all versions exist
        manifests = {}
        for version_id in version_ids:
            manifest = self.db.get_version(version_id)
            if not manifest:
                raise ValueError(f"Version '{version_id}' not found")
            manifests[version_id] = manifest

            # Validate content provided
            if version_id not in content_map:
                raise ValueError(f"Content missing for version '{version_id}'")

        # Ensure output path has .zip extension
        if not output_path.endswith('.zip'):
            output_path += '.zip'

        # Create ZIP archive
        with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            # Write top-level manifest index
            index = {
                'exported_at': datetime.utcnow().isoformat(),
                'versions': version_ids,
                'count': len(version_ids),
            }
            zf.writestr('index.json', json.dumps(index, indent=2))

            # Write each version
            for version_id in version_ids:
                manifest = manifests[version_id]
                content = content_map[version_id]

                # Create subdirectory for each version
                prefix = f"versions/{version_id}/"

                # Write manifest
                manifest_json = json.dumps(manifest.to_dict(), indent=2)
                zf.writestr(f"{prefix}manifest.json", manifest_json)

                # Write content
                if isinstance(content, str):
                    zf.writestr(f"{prefix}content.txt", content)
                else:
                    zf.writestr(f"{prefix}content.bin", content)

        return output_path

    def get_version_info(self, version_id: str) -> Optional[Dict[str, Any]]:
        """
        Get comprehensive version information including lineage.

        Args:
            version_id: Version to query

        Returns:
            Dictionary with version info and lineage, or None if not found
        """
        manifest = self.db.get_version(version_id)
        if not manifest:
            return None

        lineage = self.db.get_lineage(version_id)

        return {
            'manifest': manifest.to_dict(),
            'lineage': [m.to_dict() for m in lineage],
            'lineage_depth': len(lineage),
        }

    def _generate_version_id(self, created_by: str) -> str:
        """
        Auto-generate a version ID.

        Format: v{timestamp}-{creator_hash}
        Example: v20250123-143022-a3b5c7

        Args:
            created_by: Creator identifier

        Returns:
            Generated version ID
        """
        timestamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
        creator_hash = generate_hash(created_by)[:6]
        return f"v{timestamp}-{creator_hash}"

    def _is_valid_version_id(self, version_id: str) -> bool:
        """
        Validate version ID format.

        Accepts:
        - Semantic versioning: "1.0.0", "2.1.3-beta", "3.0.0-rc.1"
        - Auto-generated format: "v20250123-143022-a3b5c7"
        - Custom alphanumeric with dots/dashes: "project-v1", "report.2024.01"

        Args:
            version_id: Version ID to validate

        Returns:
            True if valid format
        """
        if not version_id:
            return False

        # Allow alphanumeric, dots, dashes, underscores
        allowed_chars = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-_")
        return all(c in allowed_chars for c in version_id)
