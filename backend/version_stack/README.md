# Version Stack Module

A comprehensive system for output provenance tracking, version management, and research integrity.

## Overview

The Version Stack module provides:

- **SHA-256 Content Hashing**: Cryptographic verification of content integrity
- **Semantic Versioning**: Clear version identification with semver support
- **Version Lineage**: Track parent-child relationships for full provenance
- **Export/Import**: Package versions with full metadata in ZIP archives
- **Blockchain Integration**: Optional blockchain proof for immutable verification
- **Database Persistence**: SQLAlchemy-based storage (PostgreSQL, SQLite, MySQL)

## Features

### Core Capabilities

1. **Content Hashing**
   - SHA-256 cryptographic hashing
   - Text and binary content support
   - Line ending normalization
   - File hashing utilities

2. **Version Manifests**
   - Unique version identifiers (semver or custom)
   - Content hash verification
   - Creator attribution
   - Temporal tracking (created_at timestamps)
   - Custom metadata (JSON-serializable)
   - Optional blockchain proof

3. **Lineage Tracking**
   - Parent-child relationships
   - Multi-parent support (merge scenarios)
   - Ancestry queries
   - Lineage depth calculation

4. **Export/Import**
   - ZIP-based packaging
   - Manifest embedding
   - Lineage preservation
   - Hash validation on import
   - Multi-version export

5. **Query and Search**
   - Find by version ID
   - Search by content hash
   - Filter by metadata
   - Creator-based queries
   - Pagination support

## Architecture

```
backend/version_stack/
├── __init__.py              # Module exports
├── hash_generator.py        # SHA-256 hashing utilities
├── manifest_db.py           # SQLAlchemy models and database operations
├── stack_manager.py         # High-level Version Stack manager
├── README.md                # This file
└── USAGE_EXAMPLES.md        # Comprehensive usage examples

backend/migrations/
├── 001_create_version_manifests.sql  # Database schema
└── README.md                          # Migration instructions

backend/tests/
└── test_version_stack.py    # 52 comprehensive tests
```

## Installation

### 1. Install Dependencies

```bash
pip install sqlalchemy pytest
```

For PostgreSQL support:
```bash
pip install psycopg2-binary
```

For MySQL support:
```bash
pip install pymysql
```

### 2. Database Setup

#### Option A: Automatic (Development)

The Version Stack automatically creates tables when initialized:

```python
from backend.version_stack import VersionStackManager

# Tables created automatically
manager = VersionStackManager(database_url="sqlite:///version_stack.db")
```

#### Option B: Manual Migration (Production)

Apply the SQL migration:

```bash
# PostgreSQL
psql -U username -d database_name -f backend/migrations/001_create_version_manifests.sql

# SQLite
sqlite3 database.db < backend/migrations/001_create_version_manifests.sql
```

See `backend/migrations/README.md` for Alembic setup.

## Quick Start

```python
from backend.version_stack import VersionStackManager

# Initialize manager
manager = VersionStackManager(
    database_url="postgresql://user:pass@localhost/mydb"
)

# Create a version
content = "My important research findings"
manifest = manager.create_version(
    content=content,
    created_by="researcher@university.edu",
    version_id="1.0.0",
    metadata={"project": "Research-A", "status": "draft"},
)

print(f"Created version: {manifest.version_id}")
print(f"Content hash: {manifest.content_hash}")

# Export with lineage
manager.export_version(
    version_id="1.0.0",
    content=content,
    output_path="research_v1.zip",
)

# Import to another system
imported = manager.import_version("research_v1.zip")
```

## Database Schema

### version_manifests Table

| Column | Type | Description |
|--------|------|-------------|
| `version_id` | VARCHAR(255) PRIMARY KEY | Unique version identifier |
| `content_hash` | VARCHAR(64) NOT NULL | SHA-256 hash (hex) |
| `created_at` | TIMESTAMP NOT NULL | Creation timestamp |
| `created_by` | VARCHAR(255) NOT NULL | Creator identifier |
| `parent_versions` | TEXT NOT NULL | JSON array of parent IDs |
| `metadata_json` | TEXT NOT NULL | JSON object with metadata |
| `blockchain_proof` | TEXT | Optional blockchain proof |

**Indexes:**
- `content_hash` - Fast lookup by hash
- `created_at` - Time-based queries
- `created_by` - Creator-based queries

## API Reference

### VersionStackManager

#### `__init__(database_url, echo=False)`
Initialize the Version Stack manager.

**Parameters:**
- `database_url` (str): SQLAlchemy database URL
- `echo` (bool): Enable SQL query logging

#### `create_version(content, created_by, metadata=None, version_id=None, parent_versions=None, blockchain_proof=None)`
Create a new version.

**Returns:** `VersionManifest`

#### `export_version(version_id, content, output_path, include_lineage=True)`
Export version to ZIP file.

**Returns:** Path to created ZIP file

#### `import_version(zip_path, validate_hash=True, overwrite=False)`
Import version from ZIP file.

**Returns:** `VersionManifest`

#### `get_version_info(version_id)`
Get comprehensive version information including lineage.

**Returns:** Dictionary with manifest and lineage

### ManifestDB

#### `create_manifest(...)`
Create a new manifest (low-level).

#### `get_version(version_id)`
Retrieve manifest by ID.

#### `find_versions_by_hash(content_hash)`
Find all versions with specific hash.

#### `search_versions_by_metadata(filters)`
Search by metadata fields.

#### `get_lineage(version_id)`
Get full ancestor lineage.

### Hash Generator

#### `generate_hash(content)`
Generate SHA-256 hash of content.

**Returns:** Hex string (64 characters)

#### `verify_hash(content, expected_hash)`
Verify content matches expected hash.

**Returns:** Boolean

#### `hash_file(file_path)`
Hash a file.

**Returns:** Hex string

## Testing

Run the comprehensive test suite:

```bash
# All tests (52 tests)
python -m pytest backend/tests/test_version_stack.py -v

# Specific test class
python -m pytest backend/tests/test_version_stack.py::TestHashGenerator -v

# With coverage
python -m pytest backend/tests/test_version_stack.py --cov=backend.version_stack
```

## Usage Examples

See `USAGE_EXAMPLES.md` for comprehensive examples including:

- Basic version creation
- Version lineage tracking
- Export and import workflows
- AlphaFold report generator integration
- Research data pipeline
- Collaborative workflows
- Blockchain proof integration
- Advanced querying

## Configuration

### Database URLs

**SQLite:**
```python
# In-memory (testing)
"sqlite:///:memory:"

# File-based
"sqlite:///path/to/database.db"
```

**PostgreSQL:**
```python
"postgresql://user:password@host:port/database"
```

**MySQL:**
```python
"mysql+pymysql://user:password@host:port/database"
```

### Environment Variables

```bash
export VERSION_STACK_DB_URL="postgresql://user:pass@localhost/research_db"
```

```python
import os
db_url = os.getenv("VERSION_STACK_DB_URL", "sqlite:///default.db")
manager = VersionStackManager(database_url=db_url)
```

## Best Practices

1. **Use semantic versioning** for clarity (e.g., "1.0.0", "2.1.3-beta")
2. **Include rich metadata** to make versions discoverable
3. **Track lineage** by linking parent versions
4. **Export regularly** to create backups with full provenance
5. **Validate hashes** on import to ensure integrity
6. **Use consistent creator IDs** (emails, ORCIDs)
7. **Add blockchain proofs** for critical IP or compliance

## Integration Points

The Version Stack is designed to integrate with:

- **AlphaFold Integration**: Version protein structure predictions
- **Report Generators**: Version analysis reports
- **Data Pipelines**: Track data processing lineage
- **Research Workflows**: Collaborative version tracking
- **IP Management**: Blockchain-backed proof of creation
- **Regulatory Compliance**: Immutable audit trails

## Performance Considerations

- **Indexing**: Content hash, created_at, and created_by are indexed
- **Large files**: Use `hash_file()` for chunked reading
- **Batch operations**: Use database sessions for multiple operations
- **PostgreSQL JSON**: Native JSON queries for advanced metadata filtering
- **Connection pooling**: Configure SQLAlchemy pool for high load

## Security

- **Hash algorithm**: SHA-256 (cryptographically secure)
- **Content integrity**: Automatic verification on import
- **SQL injection**: Protected by SQLAlchemy parameterization
- **Blockchain**: Optional immutable timestamping
- **Access control**: Implement at application layer

## Troubleshooting

### "Attribute name 'metadata' is reserved"
This error occurs with older SQLAlchemy versions. The module uses `metadata_json` to avoid conflicts.

### Hash mismatch on import
Content has been modified. Verify the ZIP file integrity and source.

### Version already exists
Choose a different version ID or set `overwrite=True` on import.

### Database connection issues
- Verify database URL format
- Check network connectivity
- Ensure database exists and user has permissions

## Contributing

To contribute to the Version Stack module:

1. Add tests to `backend/tests/test_version_stack.py`
2. Run the full test suite
3. Update documentation
4. Follow existing code style

## License

[Add license information]

## Contact

[Add contact information]

---

**Version Stack Module v1.0.0**

Built for research integrity, IP protection, and collaborative workflows.
