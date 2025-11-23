"""
Comprehensive tests for Version Stack system.

Tests cover:
- Hash generation and verification
- Manifest database CRUD operations
- Version Stack manager functionality
- Export/import with ZIP packaging
- Lineage tracking
- Error handling
"""

import json
import os
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

import pytest

from backend.version_stack.hash_generator import (
    generate_hash,
    normalize_content,
    verify_hash,
    hash_file,
)
from backend.version_stack.manifest_db import (
    ManifestDB,
    VersionManifest,
)
from backend.version_stack.stack_manager import VersionStackManager


# ============================================================================
# Hash Generator Tests
# ============================================================================

class TestHashGenerator:
    """Tests for hash_generator module."""

    def test_generate_hash_string(self):
        """Test hash generation for text content."""
        content = "Hello World"
        hash_result = generate_hash(content)

        assert isinstance(hash_result, str)
        assert len(hash_result) == 64  # SHA-256 produces 64 hex chars
        assert hash_result == "a591a6d40bf420404a011733cfb7b190d62c65bf0bcda32b57b277d9ad9f146e"

    def test_generate_hash_bytes(self):
        """Test hash generation for binary content."""
        content = b"Hello World"
        hash_result = generate_hash(content)

        assert isinstance(hash_result, str)
        assert len(hash_result) == 64
        assert hash_result == "a591a6d40bf420404a011733cfb7b190d62c65bf0bcda32b57b277d9ad9f146e"

    def test_generate_hash_consistency(self):
        """Test that same content produces same hash."""
        content1 = "Test content"
        content2 = "Test content"

        hash1 = generate_hash(content1)
        hash2 = generate_hash(content2)

        assert hash1 == hash2

    def test_generate_hash_different_content(self):
        """Test that different content produces different hashes."""
        hash1 = generate_hash("Content A")
        hash2 = generate_hash("Content B")

        assert hash1 != hash2

    def test_normalize_content_string(self):
        """Test content normalization for strings."""
        content = "Line 1\nLine 2\r\nLine 3  \n"
        normalized = normalize_content(content)

        assert isinstance(normalized, bytes)
        # Should normalize line endings and strip trailing whitespace per line
        # Note: trailing newline is preserved as empty line
        expected = b"Line 1\nLine 2\nLine 3\n"
        assert normalized == expected

    def test_normalize_content_bytes(self):
        """Test content normalization for bytes."""
        content = b"\x00\x01\x02\xff"
        normalized = normalize_content(content)

        assert isinstance(normalized, bytes)
        assert normalized == content  # Bytes returned as-is

    def test_normalize_content_invalid_type(self):
        """Test error on invalid content type."""
        with pytest.raises(TypeError, match="Content must be str or bytes"):
            normalize_content(123)

    def test_verify_hash_valid(self):
        """Test hash verification with valid hash."""
        content = "test content"
        expected_hash = generate_hash(content)

        assert verify_hash(content, expected_hash) is True

    def test_verify_hash_invalid(self):
        """Test hash verification with invalid hash."""
        content = "test content"
        wrong_hash = "0" * 64

        assert verify_hash(content, wrong_hash) is False

    def test_verify_hash_case_insensitive(self):
        """Test hash verification is case insensitive."""
        content = "test"
        hash_lower = generate_hash(content)
        hash_upper = hash_lower.upper()

        assert verify_hash(content, hash_upper) is True

    def test_hash_file(self):
        """Test file hashing."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
            f.write("Test file content")
            temp_path = f.name

        try:
            file_hash = hash_file(temp_path)
            assert isinstance(file_hash, str)
            assert len(file_hash) == 64

            # Verify against content hash
            expected_hash = generate_hash("Test file content")
            assert file_hash == expected_hash
        finally:
            os.unlink(temp_path)

    def test_hash_file_not_found(self):
        """Test error when file doesn't exist."""
        with pytest.raises(FileNotFoundError):
            hash_file("/nonexistent/file.txt")


# ============================================================================
# Manifest Database Tests
# ============================================================================

class TestManifestDB:
    """Tests for manifest_db module."""

    @pytest.fixture
    def db(self):
        """Create in-memory database for testing."""
        return ManifestDB(database_url="sqlite:///:memory:")

    def test_create_manifest(self, db):
        """Test creating a version manifest."""
        manifest = db.create_manifest(
            version_id="1.0.0",
            content_hash="abc123" * 10 + "abcd",  # 64 chars
            created_by="test@example.com",
            metadata={"project": "test", "type": "report"},
        )

        assert manifest.version_id == "1.0.0"
        assert manifest.content_hash == "abc123" * 10 + "abcd"
        assert manifest.created_by == "test@example.com"
        assert json.loads(manifest.metadata_json) == {"project": "test", "type": "report"}
        assert json.loads(manifest.parent_versions) == []
        assert isinstance(manifest.created_at, datetime)

    def test_create_manifest_duplicate(self, db):
        """Test error when creating duplicate version."""
        db.create_manifest(
            version_id="1.0.0",
            content_hash="a" * 64,
            created_by="user1",
        )

        with pytest.raises(ValueError, match="already exists"):
            db.create_manifest(
                version_id="1.0.0",
                content_hash="b" * 64,
                created_by="user2",
            )

    def test_get_version(self, db):
        """Test retrieving a version."""
        created = db.create_manifest(
            version_id="2.0.0",
            content_hash="b" * 64,
            created_by="user@test.com",
        )

        retrieved = db.get_version("2.0.0")

        assert retrieved is not None
        assert retrieved.version_id == created.version_id
        assert retrieved.content_hash == created.content_hash

    def test_get_version_not_found(self, db):
        """Test retrieving non-existent version."""
        result = db.get_version("nonexistent")
        assert result is None

    def test_find_versions_by_hash(self, db):
        """Test finding versions by content hash."""
        test_hash = "c" * 64

        db.create_manifest("v1", test_hash, "user1")
        db.create_manifest("v2", test_hash, "user2")
        db.create_manifest("v3", "d" * 64, "user3")

        results = db.find_versions_by_hash(test_hash)

        assert len(results) == 2
        assert all(v.content_hash == test_hash for v in results)

    def test_find_versions_by_creator(self, db):
        """Test finding versions by creator."""
        creator = "alice@example.com"

        db.create_manifest("v1", "a" * 64, creator)
        db.create_manifest("v2", "b" * 64, creator)
        db.create_manifest("v3", "c" * 64, "bob@example.com")

        results = db.find_versions_by_creator(creator)

        assert len(results) == 2
        assert all(v.created_by == creator for v in results)

    def test_search_versions_by_metadata(self, db):
        """Test searching versions by metadata fields."""
        db.create_manifest("v1", "a" * 64, "user1", metadata={"project": "A", "status": "draft"})
        db.create_manifest("v2", "b" * 64, "user2", metadata={"project": "A", "status": "final"})
        db.create_manifest("v3", "c" * 64, "user3", metadata={"project": "B", "status": "draft"})

        results = db.search_versions_by_metadata({"project": "A"})
        assert len(results) == 2

        results = db.search_versions_by_metadata({"project": "A", "status": "final"})
        assert len(results) == 1
        assert results[0].version_id == "v2"

    def test_get_lineage_simple(self, db):
        """Test getting version lineage."""
        db.create_manifest("v1.0", "a" * 64, "user1")
        db.create_manifest("v2.0", "b" * 64, "user2", parent_versions=["v1.0"])
        db.create_manifest("v3.0", "c" * 64, "user3", parent_versions=["v2.0"])

        lineage = db.get_lineage("v3.0")

        assert len(lineage) == 2
        version_ids = [v.version_id for v in lineage]
        assert "v2.0" in version_ids
        assert "v1.0" in version_ids

    def test_get_lineage_multiple_parents(self, db):
        """Test lineage with multiple parents (merge scenario)."""
        db.create_manifest("v1.0", "a" * 64, "user1")
        db.create_manifest("v2.0", "b" * 64, "user2")
        db.create_manifest("v3.0", "c" * 64, "user3", parent_versions=["v1.0", "v2.0"])

        lineage = db.get_lineage("v3.0")

        assert len(lineage) == 2
        version_ids = [v.version_id for v in lineage]
        assert "v1.0" in version_ids
        assert "v2.0" in version_ids

    def test_update_manifest(self, db):
        """Test updating manifest metadata."""
        db.create_manifest(
            "v1.0",
            "a" * 64,
            "user1",
            metadata={"status": "draft"}
        )

        updated = db.update_manifest(
            "v1.0",
            metadata={"status": "final", "reviewed": True}
        )

        assert updated is not None
        metadata = json.loads(updated.metadata_json)
        assert metadata["status"] == "final"
        assert metadata["reviewed"] is True

    def test_update_manifest_blockchain_proof(self, db):
        """Test adding blockchain proof."""
        db.create_manifest("v1.0", "a" * 64, "user1")

        proof = "0x1234567890abcdef"
        updated = db.update_manifest("v1.0", blockchain_proof=proof)

        assert updated.blockchain_proof == proof

    def test_delete_manifest(self, db):
        """Test deleting a manifest."""
        db.create_manifest("v1.0", "a" * 64, "user1")

        result = db.delete_manifest("v1.0")
        assert result is True

        retrieved = db.get_version("v1.0")
        assert retrieved is None

    def test_delete_manifest_not_found(self, db):
        """Test deleting non-existent manifest."""
        result = db.delete_manifest("nonexistent")
        assert result is False

    def test_list_all_versions(self, db):
        """Test listing all versions with pagination."""
        for i in range(5):
            db.create_manifest(f"v{i}", "a" * 64, f"user{i}")

        all_versions = db.list_all_versions()
        assert len(all_versions) == 5

        limited = db.list_all_versions(limit=2)
        assert len(limited) == 2

        offset_versions = db.list_all_versions(limit=2, offset=2)
        assert len(offset_versions) == 2

    def test_manifest_to_dict(self, db):
        """Test converting manifest to dictionary."""
        manifest = db.create_manifest(
            "v1.0",
            "a" * 64,
            "user@test.com",
            metadata={"key": "value"},
            parent_versions=["v0.9"],
        )

        data = manifest.to_dict()

        assert data["version_id"] == "v1.0"
        assert data["content_hash"] == "a" * 64
        assert data["created_by"] == "user@test.com"
        assert data["metadata"] == {"key": "value"}
        assert data["parent_versions"] == ["v0.9"]
        assert isinstance(data["created_at"], str)

    def test_manifest_from_dict(self):
        """Test creating manifest from dictionary."""
        data = {
            "version_id": "v1.0",
            "content_hash": "a" * 64,
            "created_by": "user@test.com",
            "created_at": "2025-01-23T14:30:00",
            "metadata": {"key": "value"},
            "parent_versions": ["v0.9"],
            "blockchain_proof": "0xabc",
        }

        manifest = VersionManifest.from_dict(data)

        assert manifest.version_id == "v1.0"
        assert manifest.content_hash == "a" * 64
        assert manifest.created_by == "user@test.com"
        assert json.loads(manifest.metadata_json) == {"key": "value"}
        assert json.loads(manifest.parent_versions) == ["v0.9"]
        assert manifest.blockchain_proof == "0xabc"


# ============================================================================
# Version Stack Manager Tests
# ============================================================================

class TestVersionStackManager:
    """Tests for stack_manager module."""

    @pytest.fixture
    def manager(self):
        """Create Version Stack Manager with in-memory database."""
        return VersionStackManager(database_url="sqlite:///:memory:")

    def test_create_version_basic(self, manager):
        """Test creating a basic version."""
        content = "Research findings from experiment A"
        manifest = manager.create_version(
            content=content,
            created_by="researcher@lab.edu",
            version_id="1.0.0",
        )

        assert manifest.version_id == "1.0.0"
        assert manifest.created_by == "researcher@lab.edu"
        assert len(manifest.content_hash) == 64
        assert verify_hash(content, manifest.content_hash)

    def test_create_version_with_metadata(self, manager):
        """Test creating version with metadata."""
        manifest = manager.create_version(
            content="Data analysis results",
            created_by="analyst@company.com",
            version_id="2.0.0",
            metadata={
                "project": "Project-X",
                "experiment_id": "EXP-001",
                "tags": ["protein", "structure"],
            },
        )

        metadata = json.loads(manifest.metadata_json)
        assert metadata["project"] == "Project-X"
        assert metadata["experiment_id"] == "EXP-001"
        assert "protein" in metadata["tags"]

    def test_create_version_auto_id(self, manager):
        """Test auto-generated version ID."""
        manifest = manager.create_version(
            content="Test content",
            created_by="user@example.com",
        )

        assert manifest.version_id.startswith("v")
        assert len(manifest.version_id) > 10  # Has timestamp and hash

    def test_create_version_with_parents(self, manager):
        """Test creating version with parent lineage."""
        # Create parent versions
        parent1 = manager.create_version(
            content="Version 1",
            created_by="user1",
            version_id="1.0.0",
        )

        parent2 = manager.create_version(
            content="Version 2",
            created_by="user2",
            version_id="2.0.0",
        )

        # Create child version
        child = manager.create_version(
            content="Merged version",
            created_by="user3",
            version_id="3.0.0",
            parent_versions=["1.0.0", "2.0.0"],
        )

        parent_ids = json.loads(child.parent_versions)
        assert "1.0.0" in parent_ids
        assert "2.0.0" in parent_ids

    def test_create_version_invalid_id(self, manager):
        """Test error on invalid version ID."""
        with pytest.raises(ValueError, match="Invalid version_id"):
            manager.create_version(
                content="Test",
                created_by="user",
                version_id="invalid version!@#",  # Contains invalid chars
            )

    def test_link_versions(self, manager):
        """Test linking versions after creation."""
        v1 = manager.create_version("Content 1", "user1", version_id="1.0.0")
        v2 = manager.create_version("Content 2", "user2", version_id="2.0.0")

        updated = manager.link_versions(
            parent_ids=["1.0.0"],
            child_version_id="2.0.0"
        )

        assert updated is not None
        parents = json.loads(updated.parent_versions)
        assert "1.0.0" in parents

    def test_link_versions_nonexistent_parent(self, manager):
        """Test error when linking nonexistent parent."""
        manager.create_version("Content", "user", version_id="1.0.0")

        with pytest.raises(ValueError, match="Parent version .* not found"):
            manager.link_versions(
                parent_ids=["nonexistent"],
                child_version_id="1.0.0"
            )

    def test_export_version(self, manager):
        """Test exporting version to ZIP."""
        content = "Important research data"
        manifest = manager.create_version(
            content=content,
            created_by="researcher",
            version_id="1.0.0",
            metadata={"project": "Research-A"},
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "export")
            result_path = manager.export_version(
                version_id="1.0.0",
                content=content,
                output_path=output_path,
            )

            assert result_path.endswith(".zip")
            assert os.path.exists(result_path)

            # Verify ZIP contents
            with zipfile.ZipFile(result_path, 'r') as zf:
                assert "manifest.json" in zf.namelist()
                assert "content.txt" in zf.namelist()
                assert "lineage.json" in zf.namelist()

                # Verify manifest
                manifest_data = json.loads(zf.read("manifest.json"))
                assert manifest_data["version_id"] == "1.0.0"
                assert manifest_data["metadata"]["project"] == "Research-A"

                # Verify content
                exported_content = zf.read("content.txt").decode('utf-8')
                assert exported_content == content

    def test_export_version_binary_content(self, manager):
        """Test exporting binary content."""
        content = b"\x00\x01\x02\xff\xfe"
        manifest = manager.create_version(
            content=content,
            created_by="user",
            version_id="1.0.0",
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "export.zip")
            result_path = manager.export_version(
                version_id="1.0.0",
                content=content,
                output_path=output_path,
            )

            with zipfile.ZipFile(result_path, 'r') as zf:
                assert "content.bin" in zf.namelist()
                exported_content = zf.read("content.bin")
                assert exported_content == content

    def test_export_version_with_lineage(self, manager):
        """Test export includes lineage."""
        v1 = manager.create_version("V1", "user1", version_id="1.0.0")
        v2 = manager.create_version("V2", "user2", version_id="2.0.0", parent_versions=["1.0.0"])

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "export.zip")
            manager.export_version("2.0.0", "V2", output_path, include_lineage=True)

            with zipfile.ZipFile(output_path, 'r') as zf:
                lineage_data = json.loads(zf.read("lineage.json"))
                assert len(lineage_data) == 1
                assert lineage_data[0]["version_id"] == "1.0.0"

    def test_export_version_hash_mismatch(self, manager):
        """Test error when export content doesn't match hash."""
        manager.create_version("Original", "user", version_id="1.0.0")

        with tempfile.TemporaryDirectory() as tmpdir:
            with pytest.raises(ValueError, match="Content hash mismatch"):
                manager.export_version(
                    version_id="1.0.0",
                    content="Different content",  # Wrong content!
                    output_path=os.path.join(tmpdir, "export.zip"),
                )

    def test_import_version(self, manager):
        """Test importing version from ZIP."""
        # First, export a version
        content = "Test data for import"
        manager.create_version(content, "user1", version_id="1.0.0")

        with tempfile.TemporaryDirectory() as tmpdir:
            export_path = os.path.join(tmpdir, "export.zip")
            manager.export_version("1.0.0", content, export_path)

            # Create new manager (clean database)
            new_manager = VersionStackManager(database_url="sqlite:///:memory:")

            # Import
            imported = new_manager.import_version(export_path)

            assert imported.version_id == "1.0.0"
            assert imported.created_by == "user1"

            # Verify it's in the database
            retrieved = new_manager.db.get_version("1.0.0")
            assert retrieved is not None

    def test_import_version_invalid_zip(self, manager):
        """Test error on invalid ZIP file."""
        with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as f:
            f.write(b"Not a valid ZIP")
            temp_path = f.name

        try:
            with pytest.raises(Exception):  # zipfile.BadZipFile
                manager.import_version(temp_path)
        finally:
            os.unlink(temp_path)

    def test_import_version_missing_manifest(self, manager):
        """Test error when ZIP missing manifest."""
        with tempfile.TemporaryDirectory() as tmpdir:
            zip_path = os.path.join(tmpdir, "invalid.zip")
            with zipfile.ZipFile(zip_path, 'w') as zf:
                zf.writestr("content.txt", "Some content")

            with pytest.raises(ValueError, match="missing manifest.json"):
                manager.import_version(zip_path)

    def test_import_version_hash_mismatch(self, manager):
        """Test error when imported content hash doesn't match."""
        with tempfile.TemporaryDirectory() as tmpdir:
            zip_path = os.path.join(tmpdir, "bad.zip")

            manifest_data = {
                "version_id": "1.0.0",
                "content_hash": "wrong_hash_" + "0" * 54,
                "created_by": "user",
                "created_at": datetime.utcnow().isoformat(),
                "parent_versions": [],
                "metadata": {},
                "blockchain_proof": None,
            }

            with zipfile.ZipFile(zip_path, 'w') as zf:
                zf.writestr("manifest.json", json.dumps(manifest_data))
                zf.writestr("content.txt", "Test content")

            with pytest.raises(ValueError, match="Content hash mismatch"):
                manager.import_version(zip_path, validate_hash=True)

    def test_import_version_duplicate(self, manager):
        """Test error when importing duplicate version."""
        content = "Test"
        manager.create_version(content, "user1", version_id="1.0.0")

        with tempfile.TemporaryDirectory() as tmpdir:
            export_path = os.path.join(tmpdir, "export.zip")
            manager.export_version("1.0.0", content, export_path)

            with pytest.raises(ValueError, match="already exists"):
                manager.import_version(export_path, overwrite=False)

    def test_import_version_overwrite(self, manager):
        """Test overwriting existing version on import."""
        content = "Test"
        original = manager.create_version(content, "user1", version_id="1.0.0")

        with tempfile.TemporaryDirectory() as tmpdir:
            export_path = os.path.join(tmpdir, "export.zip")
            manager.export_version("1.0.0", content, export_path)

            imported = manager.import_version(export_path, overwrite=True)
            assert imported.version_id == "1.0.0"

    def test_export_multiple_versions(self, manager):
        """Test exporting multiple versions in one ZIP."""
        v1_content = "Version 1 content"
        v2_content = "Version 2 content"

        manager.create_version(v1_content, "user1", version_id="1.0.0")
        manager.create_version(v2_content, "user2", version_id="2.0.0")

        content_map = {
            "1.0.0": v1_content,
            "2.0.0": v2_content,
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "multi_export.zip")
            result_path = manager.export_multiple_versions(
                version_ids=["1.0.0", "2.0.0"],
                content_map=content_map,
                output_path=output_path,
            )

            assert os.path.exists(result_path)

            with zipfile.ZipFile(result_path, 'r') as zf:
                assert "index.json" in zf.namelist()
                assert "versions/1.0.0/manifest.json" in zf.namelist()
                assert "versions/1.0.0/content.txt" in zf.namelist()
                assert "versions/2.0.0/manifest.json" in zf.namelist()
                assert "versions/2.0.0/content.txt" in zf.namelist()

                # Verify index
                index = json.loads(zf.read("index.json"))
                assert index["count"] == 2
                assert "1.0.0" in index["versions"]
                assert "2.0.0" in index["versions"]

    def test_get_version_info(self, manager):
        """Test getting comprehensive version info."""
        v1 = manager.create_version("V1", "user1", version_id="1.0.0")
        v2 = manager.create_version("V2", "user2", version_id="2.0.0", parent_versions=["1.0.0"])

        info = manager.get_version_info("2.0.0")

        assert info is not None
        assert info["manifest"]["version_id"] == "2.0.0"
        assert info["lineage_depth"] == 1
        assert len(info["lineage"]) == 1
        assert info["lineage"][0]["version_id"] == "1.0.0"

    def test_get_version_info_not_found(self, manager):
        """Test getting info for nonexistent version."""
        info = manager.get_version_info("nonexistent")
        assert info is None

    def test_version_id_validation(self, manager):
        """Test version ID validation."""
        # Valid IDs
        assert manager._is_valid_version_id("1.0.0")
        assert manager._is_valid_version_id("v2.1.3-beta")
        assert manager._is_valid_version_id("project-v1")
        assert manager._is_valid_version_id("2024.01.15")

        # Invalid IDs
        assert not manager._is_valid_version_id("")
        assert not manager._is_valid_version_id("version with spaces")
        assert not manager._is_valid_version_id("version@special!")


# ============================================================================
# Integration Tests
# ============================================================================

class TestIntegration:
    """Integration tests for complete workflows."""

    def test_full_version_lifecycle(self):
        """Test complete version lifecycle: create, link, export, import."""
        manager = VersionStackManager(database_url="sqlite:///:memory:")

        # Create version lineage
        v1_content = "Initial research data"
        v1 = manager.create_version(
            content=v1_content,
            created_by="alice@lab.edu",
            version_id="1.0.0",
            metadata={"status": "draft", "project": "AF-Research"},
        )

        v2_content = "Updated research data with corrections"
        v2 = manager.create_version(
            content=v2_content,
            created_by="bob@lab.edu",
            version_id="2.0.0",
            parent_versions=["1.0.0"],
            metadata={"status": "final", "project": "AF-Research"},
        )

        # Export v2 with lineage
        with tempfile.TemporaryDirectory() as tmpdir:
            export_path = os.path.join(tmpdir, "research_v2.zip")
            manager.export_version("2.0.0", v2_content, export_path, include_lineage=True)

            # Import into new database
            new_manager = VersionStackManager(database_url="sqlite:///:memory:")
            imported = new_manager.import_version(export_path)

            # Verify
            assert imported.version_id == "2.0.0"
            assert imported.created_by == "bob@lab.edu"

            metadata = json.loads(imported.metadata_json)
            assert metadata["status"] == "final"
            assert metadata["project"] == "AF-Research"

    def test_collaborative_workflow(self):
        """Test collaborative workflow with multiple researchers."""
        manager = VersionStackManager(database_url="sqlite:///:memory:")

        # Researcher A creates base version
        base = manager.create_version(
            content="Protein structure prediction results",
            created_by="researcher_a@lab.edu",
            version_id="1.0.0",
            metadata={"protein": "ABC1", "method": "AlphaFold"},
        )

        # Researcher B creates improved version
        improved = manager.create_version(
            content="Refined protein structure with validation",
            created_by="researcher_b@lab.edu",
            version_id="1.1.0",
            parent_versions=["1.0.0"],
            metadata={"protein": "ABC1", "method": "AlphaFold", "validated": True},
        )

        # Researcher C creates experimental variant
        variant = manager.create_version(
            content="Alternative prediction using different parameters",
            created_by="researcher_c@lab.edu",
            version_id="1.2.0-experimental",
            parent_versions=["1.0.0"],
            metadata={"protein": "ABC1", "method": "AlphaFold", "experimental": True},
        )

        # Find all versions for protein ABC1
        all_versions = manager.db.search_versions_by_metadata({"protein": "ABC1"})
        assert len(all_versions) == 3

        # Get lineage of improved version
        lineage = manager.db.get_lineage("1.1.0")
        assert len(lineage) == 1
        assert lineage[0].version_id == "1.0.0"

    def test_blockchain_proof_workflow(self):
        """Test adding blockchain proofs for immutable verification."""
        manager = VersionStackManager(database_url="sqlite:///:memory:")

        # Create version
        manifest = manager.create_version(
            content="Critical research finding",
            created_by="researcher@university.edu",
            version_id="1.0.0",
            metadata={"importance": "high", "category": "discovery"},
        )

        # Add blockchain proof (simulated)
        blockchain_proof = "0x1234567890abcdef"  # Mock blockchain transaction hash
        updated = manager.db.update_manifest(
            version_id="1.0.0",
            blockchain_proof=blockchain_proof,
        )

        assert updated.blockchain_proof == blockchain_proof

        # Export with proof
        with tempfile.TemporaryDirectory() as tmpdir:
            export_path = os.path.join(tmpdir, "proven_research.zip")
            manager.export_version("1.0.0", "Critical research finding", export_path)

            # Verify proof is in export
            with zipfile.ZipFile(export_path, 'r') as zf:
                manifest_data = json.loads(zf.read("manifest.json"))
                assert manifest_data["blockchain_proof"] == blockchain_proof


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
