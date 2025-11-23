"""
Version Stack Module for Output Provenance

This module provides comprehensive version tracking and provenance management
for research outputs, supporting:
- SHA-256 content hashing
- Semantic versioning
- Version lineage tracking
- Export/import with full provenance
- Optional blockchain proof integration
"""

from .hash_generator import generate_hash, normalize_content
from .stack_manager import VersionStackManager
from .manifest_db import VersionManifest, ManifestDB

__all__ = [
    "generate_hash",
    "normalize_content",
    "VersionStackManager",
    "VersionManifest",
    "ManifestDB",
]

__version__ = "1.0.0"
