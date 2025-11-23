-- Migration: Create version_manifests table
-- Version: 001
-- Description: Initial schema for Version Stack system
-- Database: PostgreSQL (compatible with SQLite with minor modifications)

-- Create version_manifests table
CREATE TABLE IF NOT EXISTS version_manifests (
    version_id VARCHAR(255) PRIMARY KEY NOT NULL,
    content_hash VARCHAR(64) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR(255) NOT NULL,
    parent_versions TEXT NOT NULL DEFAULT '[]',
    metadata_json TEXT NOT NULL DEFAULT '{}',
    blockchain_proof TEXT
);

-- Create indexes for common queries
CREATE INDEX IF NOT EXISTS ix_version_manifests_content_hash
    ON version_manifests(content_hash);

CREATE INDEX IF NOT EXISTS ix_version_manifests_created_at
    ON version_manifests(created_at);

CREATE INDEX IF NOT EXISTS ix_version_manifests_created_by
    ON version_manifests(created_by);

-- Comments for documentation
COMMENT ON TABLE version_manifests IS
    'Stores version manifests for output provenance tracking';

COMMENT ON COLUMN version_manifests.version_id IS
    'Semantic version identifier (e.g., 1.0.0, v20250123-143022-a3b5c7)';

COMMENT ON COLUMN version_manifests.content_hash IS
    'SHA-256 hash of versioned content (64-character hex string)';

COMMENT ON COLUMN version_manifests.created_at IS
    'Timestamp when version was created';

COMMENT ON COLUMN version_manifests.created_by IS
    'Creator/author identifier (email, username, etc.)';

COMMENT ON COLUMN version_manifests.parent_versions IS
    'JSON array of parent version IDs for lineage tracking';

COMMENT ON COLUMN version_manifests.metadata_json IS
    'JSON object containing custom metadata (project, tags, etc.)';

COMMENT ON COLUMN version_manifests.blockchain_proof IS
    'Optional blockchain proof string for immutable verification';
