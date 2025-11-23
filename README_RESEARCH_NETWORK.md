# Research Network Module - Quick Start Guide

## Overview

The Research Network module has been successfully integrated into this project. It provides:

- **Lab Member Management** - Track researchers, roles, and permissions
- **Research Projects** - Organize collaborative research efforts
- **Paper Corpus** - Semantic search using ChromaDB
- **Experiment Tracking** - Link to Version Stack for protocols and data

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Start the API Server

**Option A: Using the start script**
```bash
python start_api.py
```

**Option B: Direct uvicorn**
```bash
cd backend/research_network
python api.py
```

The API will be available at `http://localhost:8000`

### 3. Access API Documentation

Open your browser to:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### 4. Run Tests

```bash
pytest backend/tests/test_research_network.py -v
```

## Directory Structure

```
.
├── backend/
│   ├── research_network/          # Main module
│   │   ├── api.py                 # FastAPI application
│   │   ├── database.py            # Database setup
│   │   ├── lab_manager.py         # Lab member CRUD
│   │   ├── collaboration.py       # Project management
│   │   ├── paper_corpus.py        # ChromaDB integration
│   │   └── experiment_tracker.py  # Experiment tracking
│   ├── tests/
│   │   └── test_research_network.py
│   └── data/                      # Auto-created on first run
│       ├── research_network.db    # SQLite database
│       └── chroma/                # Vector embeddings
├── frontend-app/
│   └── src/components/
│       └── ResearchDashboard.tsx  # React dashboard
├── docs/
│   └── RESEARCH_NETWORK.md        # Full documentation
├── requirements.txt
└── start_api.py                   # Quick start script
```

## Example Workflow

### 1. Create Lab Members

```bash
curl -X POST "http://localhost:8000/api/members" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "jbatley001",
    "name": "Jacqui Batley",
    "role": "PI",
    "permissions": ["admin"],
    "email": "jacqui@batleylab.org"
  }'

curl -X POST "http://localhost:8000/api/members" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "tbatley001",
    "name": "Tom",
    "role": "PhD",
    "permissions": ["read_projects", "write_experiments"]
  }'
```

### 2. Create a Research Project

```bash
curl -X POST "http://localhost:8000/api/projects" \
  -H "Content-Type: application/json" \
  -d '{
    "project_id": "proj_blackleg_2024",
    "title": "Canola Blackleg Resistance Genomics",
    "description": "Investigating genetic markers for blackleg resistance",
    "member_ids": ["jbatley001", "tbatley001"],
    "status": "active"
  }'
```

### 3. Index Papers

```bash
curl -X POST "http://localhost:8000/api/papers/index" \
  -H "Content-Type: application/json" \
  -d '{
    "paper_id": "batley2024_blackleg",
    "title": "Novel genetic markers for blackleg resistance in canola",
    "abstract": "This study identifies new genetic markers...",
    "authors": ["Batley, J.", "Edwards, D."],
    "year": 2024,
    "journal": "Plant Genomics"
  }'
```

### 4. Search Papers

```bash
curl "http://localhost:8000/api/papers/search?query=blackleg%20resistance&top_k=5"
```

### 5. Create an Experiment

```bash
curl -X POST "http://localhost:8000/api/experiments" \
  -H "Content-Type: application/json" \
  -d '{
    "experiment_id": "exp_field_trial_001",
    "project_id": "proj_blackleg_2024",
    "title": "Field Trial - Blackleg Resistance",
    "protocol_reference": "vstack://protocols/field_trial_v2",
    "status": "running"
  }'
```

### 6. View All Projects

```bash
curl "http://localhost:8000/api/projects"
```

## Frontend Dashboard

A minimal React dashboard is provided in `frontend-app/`.

To use it:

1. Set up a React build tool (Vite recommended)
2. Install dependencies: `cd frontend-app && npm install`
3. Configure API URL: `REACT_APP_API_URL=http://localhost:8000`
4. Start dev server

See `frontend-app/README.md` for detailed instructions.

## Key Features

### Semantic Paper Search

ChromaDB provides semantic search capabilities:

```python
from backend.research_network.paper_corpus import PaperCorpusManager

manager = PaperCorpusManager()
results = manager.semantic_search(
    query="genetic markers for disease resistance",
    top_k=10
)
```

### Version Stack Integration

Experiments can link to Version Stack entries:

```python
protocol_reference = "vstack://protocols/field_trial_v2"
data_reference = "vstack://data/trial_results/2024"
```

### Flexible Permissions

Role-based access control:

```python
from backend.research_network.lab_manager import LabMemberManager

can_write = LabMemberManager.check_permission(
    db, "user_id", "write_experiments"
)
```

## API Endpoints Summary

| Resource | Endpoints |
|----------|-----------|
| **Members** | POST/GET/PUT/DELETE `/api/members` |
| **Projects** | POST/GET/PUT/DELETE `/api/projects` |
| **Experiments** | POST/GET/PUT/DELETE `/api/experiments` |
| **Papers** | POST `/api/papers/index`, GET `/api/papers/search` |
| **Stats** | GET `/api/experiments/stats`, `/api/papers/stats` |

## Testing

Comprehensive test suite included:

```bash
# Run all tests
pytest backend/tests/test_research_network.py -v

# Run specific test
pytest backend/tests/test_research_network.py::test_create_lab_member -v

# Run with coverage
pytest backend/tests/test_research_network.py --cov=backend.research_network
```

## Next Steps

1. **Data Population**: Load your actual lab members, projects, and papers
2. **Frontend Setup**: Configure and customize the React dashboard
3. **Authentication**: Integrate with your auth system
4. **Customization**: Extend models with lab-specific fields
5. **Integration**: Connect with Version Stack and other WENDI modules

## Full Documentation

See `docs/RESEARCH_NETWORK.md` for complete API reference, data models, and advanced usage.

## Support

For issues or questions about the Research Network module, refer to the main WENDI documentation or contact your development team.

---

**Built for Batley Lab @ UWA**
Domain: Canola blackleg resistance, plant genomics
