# Version Stack Usage Examples

This document provides comprehensive examples of how to use the Version Stack system for output provenance tracking.

## Table of Contents

1. [Quick Start](#quick-start)
2. [Basic Version Creation](#basic-version-creation)
3. [Version Lineage Tracking](#version-lineage-tracking)
4. [Export and Import](#export-and-import)
5. [Integration Examples](#integration-examples)
   - [AlphaFold Report Generator](#alphafold-report-generator)
   - [Research Data Pipeline](#research-data-pipeline)
   - [Collaborative Workflow](#collaborative-workflow)
6. [Advanced Features](#advanced-features)
7. [Database Configuration](#database-configuration)

---

## Quick Start

```python
from backend.version_stack import VersionStackManager

# Initialize with in-memory database (for testing)
manager = VersionStackManager(database_url="sqlite:///:memory:")

# Create a version
content = "Research findings from experiment XYZ"
manifest = manager.create_version(
    content=content,
    created_by="researcher@university.edu",
    version_id="1.0.0",
    metadata={"project": "AF-Research", "experiment": "XYZ"},
)

print(f"Created version: {manifest.version_id}")
print(f"Content hash: {manifest.content_hash}")
```

---

## Basic Version Creation

### Example 1: Simple Report Versioning

```python
from backend.version_stack import VersionStackManager

# Initialize manager with PostgreSQL
manager = VersionStackManager(
    database_url="postgresql://user:password@localhost/research_db"
)

# Generate a research report
report_content = """
# AlphaFold Analysis Report

## Protein: ABC123
## Predicted Structure: High Confidence
## Analysis Date: 2025-01-23

[Detailed findings...]
"""

# Create version with metadata
manifest = manager.create_version(
    content=report_content,
    created_by="researcher@lab.edu",
    version_id="ABC123-v1.0.0",
    metadata={
        "protein_id": "ABC123",
        "analysis_type": "structure_prediction",
        "confidence": "high",
        "tool": "AlphaFold",
        "tool_version": "2.3.0",
    },
)

print(f"Report versioned: {manifest.version_id}")
print(f"SHA-256 hash: {manifest.content_hash}")
```

### Example 2: Auto-Generated Version IDs

```python
# Let Version Stack auto-generate version ID
manifest = manager.create_version(
    content="Preliminary analysis results",
    created_by="analyst@company.com",
    metadata={"status": "draft", "project": "Q1-2025"},
)

# Auto-generated ID format: v20250123-143022-a3b5c7
print(f"Auto-generated ID: {manifest.version_id}")
```

### Example 3: Binary Content Versioning

```python
# Version binary data (e.g., serialized models, images)
import pickle

model_data = {"weights": [0.1, 0.2, 0.3], "architecture": "CNN"}
binary_content = pickle.dumps(model_data)

manifest = manager.create_version(
    content=binary_content,
    created_by="ml_engineer@ai-lab.org",
    version_id="model-v2.1.0",
    metadata={
        "model_type": "CNN",
        "training_data": "dataset_2024",
        "accuracy": 0.94,
    },
)
```

---

## Version Lineage Tracking

### Example 4: Linear Version History

```python
# Create base version
v1 = manager.create_version(
    content="Initial protein structure prediction",
    created_by="researcher_a@lab.edu",
    version_id="1.0.0",
    metadata={"status": "draft"},
)

# Create updated version with parent reference
v2 = manager.create_version(
    content="Refined structure with validation",
    created_by="researcher_b@lab.edu",
    version_id="2.0.0",
    parent_versions=["1.0.0"],  # Links to v1
    metadata={"status": "validated"},
)

# Create final version
v3 = manager.create_version(
    content="Publication-ready structure with peer review",
    created_by="researcher_c@lab.edu",
    version_id="3.0.0",
    parent_versions=["2.0.0"],  # Links to v2
    metadata={"status": "published"},
)

# Query lineage
info = manager.get_version_info("3.0.0")
print(f"Version 3.0.0 has {info['lineage_depth']} ancestors")
for ancestor in info['lineage']:
    print(f"  - {ancestor['version_id']} by {ancestor['created_by']}")
```

### Example 5: Merge Scenario (Multiple Parents)

```python
# Two researchers work in parallel
branch_a = manager.create_version(
    content="Structure prediction with method A",
    created_by="researcher_a",
    version_id="1.1.0-method-a",
    parent_versions=["1.0.0"],
)

branch_b = manager.create_version(
    content="Structure prediction with method B",
    created_by="researcher_b",
    version_id="1.1.0-method-b",
    parent_versions=["1.0.0"],
)

# Merge both approaches
merged = manager.create_version(
    content="Consensus structure from both methods",
    created_by="researcher_c",
    version_id="2.0.0",
    parent_versions=["1.1.0-method-a", "1.1.0-method-b"],  # Multiple parents
    metadata={"merge": True, "methods": ["A", "B"]},
)
```

### Example 6: Linking Versions After Creation

```python
# Create versions separately
v1 = manager.create_version(content="Base", created_by="user1", version_id="v1")
v2 = manager.create_version(content="Derived", created_by="user2", version_id="v2")

# Link them later
manager.link_versions(parent_ids=["v1"], child_version_id="v2")
```

---

## Export and Import

### Example 7: Export Single Version

```python
# Create and export a version
content = "Critical research findings"
manifest = manager.create_version(
    content=content,
    created_by="pi@university.edu",
    version_id="findings-v1.0",
    metadata={"importance": "high", "grant": "NSF-12345"},
)

# Export to ZIP (includes manifest and lineage)
export_path = manager.export_version(
    version_id="findings-v1.0",
    content=content,
    output_path="/path/to/export/findings-v1.0.zip",
    include_lineage=True,
)

print(f"Exported to: {export_path}")
```

### Example 8: Import Version

```python
# Import from another system or backup
imported_manifest = manager.import_version(
    zip_path="/path/to/export/findings-v1.0.zip",
    validate_hash=True,  # Verify content integrity
    overwrite=False,     # Prevent accidental overwrite
)

print(f"Imported: {imported_manifest.version_id}")
print(f"Creator: {imported_manifest.created_by}")
```

### Example 9: Export Multiple Versions (Project Snapshot)

```python
# Create multiple related versions
versions = []
for i in range(3):
    content = f"Report section {i+1}"
    v = manager.create_version(
        content=content,
        created_by="team@project.org",
        version_id=f"section-{i+1}-v1.0",
        metadata={"section": i+1},
    )
    versions.append(v)

# Create content map
content_map = {
    "section-1-v1.0": "Report section 1",
    "section-2-v1.0": "Report section 2",
    "section-3-v1.0": "Report section 3",
}

# Export all together
export_path = manager.export_multiple_versions(
    version_ids=["section-1-v1.0", "section-2-v1.0", "section-3-v1.0"],
    content_map=content_map,
    output_path="/path/to/project_snapshot_2025-01.zip",
)
```

---

## Integration Examples

### AlphaFold Report Generator

Here's how a report generation module would integrate Version Stack:

```python
"""
alphafold_integration/reporting/report_generator.py

Example integration of Version Stack with AlphaFold report generation.
"""

from datetime import datetime
from backend.version_stack import VersionStackManager

class AlphaFoldReportGenerator:
    """Generate versioned AlphaFold analysis reports."""

    def __init__(self, database_url: str):
        self.version_manager = VersionStackManager(database_url=database_url)

    def generate_report(
        self,
        protein_id: str,
        structure_data: dict,
        analysis_results: dict,
        author: str,
        parent_version: str = None,
    ) -> tuple:
        """
        Generate a versioned analysis report.

        Returns:
            (report_content, version_manifest)
        """
        # Generate report content
        report = self._format_report(protein_id, structure_data, analysis_results)

        # Create version with provenance tracking
        version_id = f"{protein_id}-{datetime.utcnow().strftime('%Y%m%d')}"

        manifest = self.version_manager.create_version(
            content=report,
            created_by=author,
            version_id=version_id,
            parent_versions=[parent_version] if parent_version else None,
            metadata={
                "protein_id": protein_id,
                "structure_confidence": structure_data.get("confidence"),
                "analysis_date": datetime.utcnow().isoformat(),
                "alphafold_version": "2.3.0",
                "database_version": "2024-01",
            },
        )

        return report, manifest

    def export_report(self, version_id: str, output_dir: str):
        """Export report with full provenance."""
        # Get manifest
        manifest = self.version_manager.db.get_version(version_id)
        if not manifest:
            raise ValueError(f"Version {version_id} not found")

        # Reconstruct content (in real scenario, fetch from storage)
        report_content = self._fetch_report_content(version_id)

        # Export with lineage
        export_path = f"{output_dir}/{version_id}_report.zip"
        self.version_manager.export_version(
            version_id=version_id,
            content=report_content,
            output_path=export_path,
            include_lineage=True,
        )

        return export_path

    def _format_report(self, protein_id, structure_data, analysis_results):
        """Format report content."""
        return f"""
# AlphaFold Analysis Report
## Protein: {protein_id}

### Structure Prediction
- Confidence: {structure_data.get('confidence', 'N/A')}
- Model Quality: {structure_data.get('quality', 'N/A')}

### Analysis Results
{analysis_results}

### Provenance
This report is versioned and tracked for reproducibility.
        """.strip()

    def _fetch_report_content(self, version_id):
        """Fetch report content from storage."""
        # In real implementation, retrieve from file system or object storage
        # For example purposes, return placeholder
        return f"Report content for {version_id}"


# Usage Example
if __name__ == "__main__":
    # Initialize report generator
    generator = AlphaFoldReportGenerator(
        database_url="postgresql://user:pass@localhost/alphafold_db"
    )

    # Generate versioned report
    report, manifest = generator.generate_report(
        protein_id="P12345",
        structure_data={
            "confidence": 0.92,
            "quality": "high",
        },
        analysis_results="Predicted structure shows high confidence...",
        author="researcher@university.edu",
    )

    print(f"Generated report version: {manifest.version_id}")
    print(f"Content hash: {manifest.content_hash}")

    # Export report
    export_path = generator.export_report(
        version_id=manifest.version_id,
        output_dir="/exports"
    )
    print(f"Exported to: {export_path}")
```

### Research Data Pipeline

```python
"""
Example: Research data processing pipeline with version tracking
"""

from backend.version_stack import VersionStackManager

class ResearchDataPipeline:
    """Process and version research data through pipeline stages."""

    def __init__(self, db_url: str):
        self.version_manager = VersionStackManager(database_url=db_url)

    def process_raw_data(self, raw_data: str, researcher: str):
        """Stage 1: Process raw data."""
        processed = self._clean_data(raw_data)

        manifest = self.version_manager.create_version(
            content=processed,
            created_by=researcher,
            metadata={
                "stage": "raw_processing",
                "pipeline_version": "1.0",
            },
        )

        return processed, manifest.version_id

    def analyze_data(self, data: str, parent_version_id: str, analyst: str):
        """Stage 2: Analyze processed data."""
        analysis = self._perform_analysis(data)

        manifest = self.version_manager.create_version(
            content=analysis,
            created_by=analyst,
            parent_versions=[parent_version_id],
            metadata={
                "stage": "analysis",
                "pipeline_version": "1.0",
            },
        )

        return analysis, manifest.version_id

    def generate_final_report(
        self,
        analysis: str,
        parent_version_id: str,
        author: str
    ):
        """Stage 3: Generate final report."""
        report = self._format_final_report(analysis)

        manifest = self.version_manager.create_version(
            content=report,
            created_by=author,
            parent_versions=[parent_version_id],
            metadata={
                "stage": "final_report",
                "pipeline_version": "1.0",
                "status": "complete",
            },
        )

        return report, manifest.version_id

    def trace_provenance(self, version_id: str):
        """Trace full provenance of a result."""
        info = self.version_manager.get_version_info(version_id)

        print(f"\nProvenance for {version_id}:")
        print(f"Created by: {info['manifest']['created_by']}")
        print(f"Lineage depth: {info['lineage_depth']}")
        print("\nAncestors:")
        for ancestor in info['lineage']:
            stage = ancestor['metadata'].get('stage', 'unknown')
            creator = ancestor['created_by']
            print(f"  - {ancestor['version_id']} (stage: {stage}, by: {creator})")

    def _clean_data(self, raw_data):
        return f"Cleaned: {raw_data}"

    def _perform_analysis(self, data):
        return f"Analysis of: {data}"

    def _format_final_report(self, analysis):
        return f"Final Report\n{analysis}"


# Usage
pipeline = ResearchDataPipeline(db_url="sqlite:///research.db")

# Process data through pipeline
raw_data = "Raw experimental measurements..."
processed, v1 = pipeline.process_raw_data(raw_data, "researcher_a@lab.edu")

analysis, v2 = pipeline.analyze_data(processed, v1, "analyst_b@lab.edu")

report, v3 = pipeline.generate_final_report(analysis, v2, "pi@lab.edu")

# Trace provenance
pipeline.trace_provenance(v3)
```

### Collaborative Workflow

```python
"""
Example: Multi-researcher collaborative workflow
"""

from backend.version_stack import VersionStackManager

def collaborative_research_workflow():
    """Demonstrate collaborative research with version tracking."""

    manager = VersionStackManager(
        database_url="postgresql://user:pass@localhost/collaboration_db"
    )

    # Principal Investigator creates initial hypothesis
    hypothesis_v1 = manager.create_version(
        content="Initial hypothesis: Protein X binds to ligand Y",
        created_by="pi@university.edu",
        version_id="hypothesis-1.0",
        metadata={
            "type": "hypothesis",
            "project": "Protein-X-Study",
            "status": "proposed",
        },
    )

    # Researcher A: Computational prediction
    prediction_a = manager.create_version(
        content="Computational prediction: Strong binding affinity predicted",
        created_by="researcher_a@university.edu",
        version_id="prediction-comp-1.0",
        parent_versions=["hypothesis-1.0"],
        metadata={
            "type": "prediction",
            "method": "computational",
            "confidence": 0.87,
        },
    )

    # Researcher B: Experimental validation
    experiment_b = manager.create_version(
        content="Experimental result: Binding confirmed with KD = 10nM",
        created_by="researcher_b@university.edu",
        version_id="experiment-lab-1.0",
        parent_versions=["hypothesis-1.0"],
        metadata={
            "type": "experiment",
            "method": "SPR",
            "kd_value": "10nM",
        },
    )

    # PI: Synthesis of results
    synthesis = manager.create_version(
        content="""
        Synthesis: Both computational and experimental evidence support hypothesis.
        Protein X shows strong binding to ligand Y.
        """,
        created_by="pi@university.edu",
        version_id="synthesis-1.0",
        parent_versions=["prediction-comp-1.0", "experiment-lab-1.0"],
        metadata={
            "type": "synthesis",
            "status": "validated",
            "ready_for_publication": True,
        },
    )

    # Export complete research package
    content_map = {
        "hypothesis-1.0": "Initial hypothesis: Protein X binds to ligand Y",
        "prediction-comp-1.0": "Computational prediction: Strong binding affinity predicted",
        "experiment-lab-1.0": "Experimental result: Binding confirmed with KD = 10nM",
        "synthesis-1.0": "Synthesis: Both computational and experimental evidence support hypothesis.",
    }

    export_path = manager.export_multiple_versions(
        version_ids=list(content_map.keys()),
        content_map=content_map,
        output_path="protein_x_study_complete.zip",
    )

    print(f"Research package exported to: {export_path}")

    # Show lineage
    info = manager.get_version_info("synthesis-1.0")
    print(f"\nFinal synthesis has {info['lineage_depth']} supporting versions")


if __name__ == "__main__":
    collaborative_research_workflow()
```

---

## Advanced Features

### Blockchain Proof Integration

```python
# Add blockchain proof for immutable verification
manifest = manager.create_version(
    content="Critical IP-protected discovery",
    created_by="inventor@startup.com",
    version_id="discovery-v1.0",
    metadata={"patent_pending": True},
)

# Simulate blockchain timestamping
blockchain_tx_hash = "0x1234567890abcdef"  # From blockchain transaction

# Update with proof
manager.db.update_manifest(
    version_id="discovery-v1.0",
    blockchain_proof=blockchain_tx_hash,
)

# Verify
updated = manager.db.get_version("discovery-v1.0")
print(f"Blockchain proof: {updated.blockchain_proof}")
```

### Querying and Search

```python
# Find all versions by a specific creator
researcher_versions = manager.db.find_versions_by_creator("alice@lab.edu")
print(f"Found {len(researcher_versions)} versions by alice@lab.edu")

# Search by metadata
high_confidence = manager.db.search_versions_by_metadata(
    {"confidence": "high", "status": "validated"}
)

# Find versions by content hash (detect duplicates)
duplicates = manager.db.find_versions_by_hash(content_hash)
if len(duplicates) > 1:
    print("Warning: Duplicate content found!")
    for dup in duplicates:
        print(f"  - {dup.version_id} by {dup.created_by}")
```

---

## Database Configuration

### SQLite (Development/Testing)

```python
# In-memory (testing only)
manager = VersionStackManager(database_url="sqlite:///:memory:")

# File-based (development)
manager = VersionStackManager(database_url="sqlite:///version_stack.db")
```

### PostgreSQL (Production)

```python
# PostgreSQL with connection pooling
manager = VersionStackManager(
    database_url="postgresql://user:password@localhost:5432/research_db",
    echo=False,  # Set True for SQL debugging
)
```

### Environment Variables

```python
import os

# Use environment variable for database URL
db_url = os.getenv("VERSION_STACK_DB_URL", "sqlite:///default.db")
manager = VersionStackManager(database_url=db_url)
```

---

## Best Practices

1. **Always include metadata**: Rich metadata makes versions discoverable and useful
2. **Use semantic versioning**: Follow semver (X.Y.Z) for clarity
3. **Track lineage**: Link parent versions to maintain provenance
4. **Export regularly**: Create backups with full lineage
5. **Validate hashes**: Always verify content integrity on import
6. **Document creators**: Use consistent creator identifiers (emails, ORCIDs)
7. **Add blockchain proofs**: For critical IP or regulatory compliance

---

## Troubleshooting

### Version Already Exists

```python
try:
    manifest = manager.create_version(...)
except ValueError as e:
    if "already exists" in str(e):
        # Use different version ID or update existing
        print("Version ID collision - choose different ID")
```

### Hash Mismatch on Import

```python
try:
    manager.import_version(zip_path, validate_hash=True)
except ValueError as e:
    if "hash mismatch" in str(e):
        print("Content has been modified - integrity check failed")
```

---

## Summary

The Version Stack provides a robust foundation for research integrity, IP protection, and collaborative workflows. By tracking every version with SHA-256 hashes, metadata, and lineage, you ensure full provenance and reproducibility of your research outputs.

For more information, see:
- `backend/version_stack/README.md` - Architecture overview
- `backend/migrations/README.md` - Database setup
- `backend/tests/test_version_stack.py` - Complete test examples
