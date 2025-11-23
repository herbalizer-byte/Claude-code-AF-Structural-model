# Research Network Module Documentation

## Overview

The Research Network module provides a comprehensive backend system for managing research lab operations, including:

- **Lab Member Management**: Track lab members, roles, and permissions
- **Research Projects**: Organize and manage research projects
- **Paper Corpus**: Index and semantically search research papers using ChromaDB
- **Experiment Tracking**: Track experiments with Version Stack integration

## Architecture

```
backend/
├── research_network/
│   ├── __init__.py
│   ├── database.py           # SQLAlchemy setup and utilities
│   ├── lab_manager.py         # Lab member management
│   ├── collaboration.py       # Research project management
│   ├── paper_corpus.py        # ChromaDB paper indexing
│   ├── experiment_tracker.py  # Experiment tracking
│   └── api.py                 # FastAPI REST endpoints
├── tests/
│   └── test_research_network.py
└── data/
    ├── research_network.db    # SQLite database (auto-created)
    └── chroma/                # ChromaDB vector storage
```

## Getting Started

### Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Start the API server:
```bash
cd backend/research_network
python api.py
```

The API will be available at `http://localhost:8000`

### API Documentation

Interactive API documentation is available at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## API Endpoints

### Lab Members

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/members` | Create a new lab member |
| GET | `/api/members/{user_id}` | Get a lab member |
| PUT | `/api/members/{user_id}` | Update a lab member |
| DELETE | `/api/members/{user_id}` | Delete a lab member |
| GET | `/api/members` | List all lab members |
| POST | `/api/members/{user_id}/projects/{project_id}` | Assign member to project |

### Research Projects

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/projects` | Create a new project |
| GET | `/api/projects/{project_id}` | Get a project |
| PUT | `/api/projects/{project_id}` | Update a project |
| DELETE | `/api/projects/{project_id}` | Delete a project |
| GET | `/api/projects` | List all projects |
| GET | `/api/members/{user_id}/projects` | List projects for a member |
| POST | `/api/projects/{project_id}/papers/{paper_id}` | Attach paper to project |
| POST | `/api/projects/{project_id}/experiments/{experiment_id}` | Attach experiment to project |

### Experiments

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/experiments` | Create a new experiment |
| GET | `/api/experiments/{experiment_id}` | Get an experiment |
| PUT | `/api/experiments/{experiment_id}` | Update an experiment |
| DELETE | `/api/experiments/{experiment_id}` | Delete an experiment |
| GET | `/api/experiments` | List all experiments |
| GET | `/api/projects/{project_id}/timeline` | Get experiment timeline |
| GET | `/api/experiments/stats` | Get experiment statistics |

### Papers

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/papers/index` | Index a single paper |
| POST | `/api/papers/index_bulk` | Index multiple papers |
| GET | `/api/papers/search?query={query}&top_k={k}` | Semantic search |
| GET | `/api/papers/{paper_id}` | Get a paper |
| DELETE | `/api/papers/{paper_id}` | Delete a paper |
| GET | `/api/papers/stats` | Get corpus statistics |

## Usage Examples

### Creating a Lab Member

```bash
curl -X POST "http://localhost:8000/api/members" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "jbatley001",
    "name": "Jacqui Batley",
    "role": "PI",
    "permissions": ["admin", "read_all", "write_all"],
    "email": "jacqui@batleylab.org"
  }'
```

### Creating a Research Project

```bash
curl -X POST "http://localhost:8000/api/projects" \
  -H "Content-Type: application/json" \
  -d '{
    "project_id": "proj_blackleg_2024",
    "title": "Canola Blackleg Resistance Genomics",
    "description": "Investigating genetic markers for blackleg resistance in Brassica napus",
    "member_ids": ["jbatley001", "tbatley001"],
    "status": "active",
    "metadata": {
      "funding": "ARC Grant",
      "start_date": "2024-01-01"
    }
  }'
```

### Indexing a Paper

```bash
curl -X POST "http://localhost:8000/api/papers/index" \
  -H "Content-Type: application/json" \
  -d '{
    "paper_id": "batley2024_blackleg",
    "title": "Novel genetic markers for blackleg resistance in canola",
    "abstract": "This study identifies new genetic markers associated with blackleg resistance in Brassica napus...",
    "authors": ["Batley, J.", "Edwards, D."],
    "year": 2024,
    "journal": "Plant Genomics",
    "doi": "10.1234/pg.2024.001"
  }'
```

### Searching Papers

```bash
curl "http://localhost:8000/api/papers/search?query=blackleg%20resistance%20mechanisms&top_k=5"
```

### Creating an Experiment

```bash
curl -X POST "http://localhost:8000/api/experiments" \
  -H "Content-Type: application/json" \
  -d '{
    "experiment_id": "exp_field_trial_001",
    "project_id": "proj_blackleg_2024",
    "title": "Field Trial - Blackleg Resistance",
    "description": "Testing resistance markers in field conditions",
    "protocol_reference": "vstack://protocols/field_trial_v2",
    "data_reference": "vstack://data/trial_001",
    "status": "running",
    "metadata": {
      "location": "UWA Research Farm",
      "start_date": "2024-03-15",
      "num_plots": 120
    }
  }'
```

## Python Usage

### Direct Module Usage

```python
from backend.research_network.database import get_db, init_db
from backend.research_network.lab_manager import LabMemberManager, LabMemberCreate
from backend.research_network.collaboration import ProjectManager, ResearchProjectCreate
from backend.research_network.paper_corpus import PaperCorpusManager, Paper
from backend.research_network.experiment_tracker import ExperimentManager, ExperimentCreate

# Initialize database
init_db()

# Get database session
db = next(get_db())

# Create a lab member
member_data = LabMemberCreate(
    user_id="tbatley001",
    name="Tom Batley",
    role="PhD",
    permissions=["read_projects", "write_experiments"]
)
member = LabMemberManager.create_member(db, member_data)

# Create a project
project_data = ResearchProjectCreate(
    project_id="proj_001",
    title="My Research Project",
    member_ids=["tbatley001"]
)
project = ProjectManager.create_project(db, project_data)

# Index papers
paper_manager = PaperCorpusManager()
paper_manager.index_paper(
    paper_id="paper_001",
    title="Important Paper",
    abstract="This paper discusses important findings..."
)

# Search papers
results = paper_manager.semantic_search(
    query="blackleg resistance",
    top_k=5
)

# Create an experiment
experiment_data = ExperimentCreate(
    experiment_id="exp_001",
    project_id="proj_001",
    title="My Experiment",
    status="planned"
)
experiment = ExperimentManager.create_experiment(db, experiment_data)
```

## Data Models

### LabMember

```python
{
    "user_id": str,              # Unique identifier
    "name": str,                 # Full name
    "role": str,                 # PI, postdoc, PhD, honours, other
    "permissions": List[str],    # List of permission strings
    "project_ids": List[str],    # Associated project IDs
    "email": Optional[str],      # Email address
    "metadata": Dict[str, Any],  # Additional metadata
    "created_at": datetime,
    "updated_at": datetime
}
```

### ResearchProject

```python
{
    "project_id": str,           # Unique identifier
    "title": str,                # Project title
    "description": Optional[str],
    "member_ids": List[str],     # List of user IDs
    "paper_ids": List[str],      # List of paper IDs
    "experiment_ids": List[str], # List of experiment IDs
    "status": str,               # active, completed, archived
    "metadata": Dict[str, Any],
    "created_at": datetime,
    "updated_at": datetime
}
```

### Experiment

```python
{
    "experiment_id": str,        # Unique identifier
    "project_id": str,           # Associated project ID
    "title": str,                # Experiment title
    "description": Optional[str],
    "protocol_reference": Optional[str],  # Can point to Version Stack
    "data_reference": Optional[str],      # Can point to Version Stack
    "status": str,               # planned, running, completed, failed
    "metadata": Dict[str, Any],
    "created_at": datetime,
    "updated_at": datetime
}
```

### Paper

```python
{
    "paper_id": str,             # Unique identifier
    "title": str,                # Paper title
    "abstract": Optional[str],   # Paper abstract
    "full_text": Optional[str],  # Full paper text
    "authors": List[str],        # List of authors
    "year": Optional[int],       # Publication year
    "journal": Optional[str],    # Journal or venue
    "doi": Optional[str],        # DOI
    "metadata": Dict[str, Any]
}
```

## Version Stack Integration

Experiments can reference Version Stack entries for protocols and data:

```python
# Protocol reference
protocol_reference = "vstack://protocols/field_trial_v2"

# Data reference
data_reference = "vstack://data/experiment_results/trial_001"
```

These references can be used to link experiments to versioned protocols and datasets stored in the Version Stack system.

## Testing

Run the test suite:

```bash
pytest backend/tests/test_research_network.py -v
```

The tests cover:
- Lab member CRUD operations
- Project management
- Experiment tracking
- Paper indexing and semantic search
- Integration between modules

## Frontend

A minimal React dashboard is provided in `frontend-app/src/components/ResearchDashboard.tsx`.

See `frontend-app/README.md` for setup instructions.

## Permissions System

The module includes a flexible permissions system. Common permissions:

- `admin` - Full access to all resources
- `read_projects` - Can view projects
- `write_projects` - Can create/modify projects
- `read_experiments` - Can view experiments
- `write_experiments` - Can create/modify experiments
- `read_papers` - Can search papers
- `write_papers` - Can index papers

Check permissions:
```python
can_write = LabMemberManager.check_permission(db, "user_id", "write_experiments")
```

## ChromaDB Semantic Search

The paper corpus uses ChromaDB for semantic search:

1. **Indexing**: Papers are automatically embedded using sentence transformers
2. **Search**: Queries are embedded and matched against the corpus
3. **Results**: Ordered by semantic similarity (cosine distance)

Example search workflow:
```python
# Index papers
manager = PaperCorpusManager()
manager.index_papers_bulk(papers)

# Semantic search
results = manager.semantic_search(
    query="genetic markers for disease resistance",
    top_k=10
)

# Results include relevance scores
for result in results:
    print(f"{result.title} - Score: {result.score:.3f}")
```

## Future Development

Planned enhancements:

1. **Authentication Integration**: Full auth system with JWT tokens
2. **Real-time Collaboration**: WebSocket support for live updates
3. **Data Visualization**: Charts and graphs for project metrics
4. **Advanced Search**: Filters, facets, and complex queries
5. **Export Functions**: Generate reports and citations
6. **Notification System**: Email/Slack notifications for updates
7. **Version Control**: Track changes to projects and experiments
8. **File Storage**: Upload and manage research documents

## Support

For issues, questions, or contributions, please refer to the main WENDI documentation.
