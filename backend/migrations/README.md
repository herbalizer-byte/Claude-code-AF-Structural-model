# Database Migrations for Version Stack

This directory contains database migration scripts for the Version Stack system.

## Current Status

The Version Stack module uses SQLAlchemy ORM with automatic table creation. For production deployments, we recommend using Alembic for proper migration management.

## Migration Files

- `001_create_version_manifests.sql` - Initial schema for version_manifests table
  - Creates the main table for storing version manifests
  - Adds indexes for performance
  - Includes documentation comments

## Applying Migrations

### Option 1: Automatic (Development/Testing)

The Version Stack automatically creates tables when initialized:

```python
from backend.version_stack import VersionStackManager

# Tables are automatically created
manager = VersionStackManager(database_url="postgresql://user:pass@localhost/dbname")
```

### Option 2: Manual SQL (Production)

For PostgreSQL production databases:

```bash
# Apply migration
psql -U username -d database_name -f backend/migrations/001_create_version_manifests.sql
```

For SQLite:

```bash
# Remove PostgreSQL-specific COMMENT commands or use:
sqlite3 database.db < backend/migrations/001_create_version_manifests.sql
```

### Option 3: Alembic (Recommended for Production)

#### Setup Alembic

1. Install Alembic:
   ```bash
   pip install alembic
   ```

2. Initialize Alembic in your project:
   ```bash
   cd backend
   alembic init alembic
   ```

3. Configure `alembic.ini`:
   ```ini
   # Update the sqlalchemy.url line
   sqlalchemy.url = postgresql://user:pass@localhost/dbname
   ```

4. Update `alembic/env.py` to include Version Stack models:
   ```python
   from backend.version_stack.manifest_db import Base
   target_metadata = Base.metadata
   ```

5. Generate migration from models:
   ```bash
   alembic revision --autogenerate -m "Create version_manifests table"
   ```

6. Apply migration:
   ```bash
   alembic upgrade head
   ```

#### Alembic Configuration Template

Create `alembic.ini` in the backend directory:

```ini
[alembic]
script_location = alembic
prepend_sys_path = .
version_path_separator = os

sqlalchemy.url = postgresql://user:password@localhost/dbname

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

## Database Support

The Version Stack supports:

- **PostgreSQL** (recommended for production)
  - Full JSON query support
  - ACID compliance
  - Scalability

- **SQLite** (good for development/testing)
  - Zero configuration
  - File-based
  - Limited JSON queries

- **MySQL/MariaDB** (supported via SQLAlchemy)
  - JSON support in 5.7+
  - Good performance

## Schema Details

### version_manifests table

| Column | Type | Description |
|--------|------|-------------|
| version_id | VARCHAR(255) PRIMARY KEY | Unique version identifier |
| content_hash | VARCHAR(64) NOT NULL | SHA-256 hash of content |
| created_at | TIMESTAMP NOT NULL | Creation timestamp |
| created_by | VARCHAR(255) NOT NULL | Creator identifier |
| parent_versions | TEXT NOT NULL | JSON array of parent version IDs |
| metadata | TEXT NOT NULL | JSON object with custom metadata |
| blockchain_proof | TEXT | Optional blockchain proof |

### Indexes

- `ix_version_manifests_content_hash` - For finding versions by hash
- `ix_version_manifests_created_at` - For time-based queries
- `ix_version_manifests_created_by` - For creator-based queries

## Future Migrations

When adding new migrations:

1. Create numbered SQL files: `002_description.sql`, `003_description.sql`, etc.
2. Document changes in this README
3. Test on development database first
4. Use Alembic for production deployments

## Rollback

To rollback migrations with Alembic:

```bash
# Rollback one version
alembic downgrade -1

# Rollback to specific version
alembic downgrade <revision_id>

# Rollback all
alembic downgrade base
```

## Testing Migrations

Always test migrations on a copy of production data:

```bash
# Create test database
createdb test_database

# Apply migrations
alembic upgrade head

# Verify schema
psql -d test_database -c "\d version_manifests"
```
