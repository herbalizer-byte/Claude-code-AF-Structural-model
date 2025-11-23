"""
Research Network REST API.

FastAPI application providing REST endpoints for the Research Network module.
"""

from __future__ import annotations

from typing import List, Optional
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .database import get_db, init_db
from .lab_manager import (
    LabMemberManager,
    LabMemberCreate,
    LabMemberUpdate,
    LabMember
)
from .collaboration import (
    ProjectManager,
    ResearchProjectCreate,
    ResearchProjectUpdate,
    ResearchProject
)
from .experiment_tracker import (
    ExperimentManager,
    ExperimentCreate,
    ExperimentUpdate,
    Experiment
)
from .paper_corpus import (
    PaperCorpusManager,
    Paper,
    SearchResult
)

# Create FastAPI app
app = FastAPI(
    title="Research Network API",
    description="API for managing research labs, projects, papers, and experiments",
    version="0.1.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize paper corpus manager
paper_manager = PaperCorpusManager()


# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    init_db()


# Health check
@app.get("/")
async def root():
    """Root endpoint - health check."""
    return {
        "status": "ok",
        "service": "Research Network API",
        "version": "0.1.0"
    }


# ============================================================================
# Lab Member Endpoints
# ============================================================================

@app.post("/api/members", response_model=LabMember, status_code=201)
async def create_member(
    member_data: LabMemberCreate,
    db: Session = Depends(get_db)
):
    """Create a new lab member."""
    try:
        member = LabMemberManager.create_member(db, member_data)
        return member
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/members/{user_id}", response_model=LabMember)
async def get_member(user_id: str, db: Session = Depends(get_db)):
    """Get a lab member by user ID."""
    member = LabMemberManager.get_member(db, user_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return member


@app.put("/api/members/{user_id}", response_model=LabMember)
async def update_member(
    user_id: str,
    update_data: LabMemberUpdate,
    db: Session = Depends(get_db)
):
    """Update a lab member."""
    member = LabMemberManager.update_member(db, user_id, update_data)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return member


@app.delete("/api/members/{user_id}", status_code=204)
async def delete_member(user_id: str, db: Session = Depends(get_db)):
    """Delete a lab member."""
    success = LabMemberManager.delete_member(db, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Member not found")


@app.get("/api/members", response_model=List[LabMember])
async def list_members(
    role: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """List lab members with optional role filter."""
    members = LabMemberManager.list_members(db, role=role, limit=limit, offset=offset)
    return members


@app.post("/api/members/{user_id}/projects/{project_id}", status_code=200)
async def assign_member_to_project(
    user_id: str,
    project_id: str,
    db: Session = Depends(get_db)
):
    """Assign a lab member to a project."""
    success = LabMemberManager.assign_to_project(db, user_id, project_id)
    if not success:
        raise HTTPException(status_code=404, detail="Member not found")
    return {"status": "ok", "message": "Member assigned to project"}


# ============================================================================
# Project Endpoints
# ============================================================================

@app.post("/api/projects", response_model=ResearchProject, status_code=201)
async def create_project(
    project_data: ResearchProjectCreate,
    db: Session = Depends(get_db)
):
    """Create a new research project."""
    try:
        project = ProjectManager.create_project(db, project_data)
        return project
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/projects/{project_id}", response_model=ResearchProject)
async def get_project(project_id: str, db: Session = Depends(get_db)):
    """Get a research project by ID."""
    project = ProjectManager.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@app.put("/api/projects/{project_id}", response_model=ResearchProject)
async def update_project(
    project_id: str,
    update_data: ResearchProjectUpdate,
    db: Session = Depends(get_db)
):
    """Update a research project."""
    project = ProjectManager.update_project(db, project_id, update_data)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@app.delete("/api/projects/{project_id}", status_code=204)
async def delete_project(project_id: str, db: Session = Depends(get_db)):
    """Delete a research project."""
    success = ProjectManager.delete_project(db, project_id)
    if not success:
        raise HTTPException(status_code=404, detail="Project not found")


@app.get("/api/projects", response_model=List[ResearchProject])
async def list_projects(
    status: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """List research projects with optional status filter."""
    projects = ProjectManager.list_projects(db, status=status, limit=limit, offset=offset)
    return projects


@app.get("/api/members/{user_id}/projects", response_model=List[ResearchProject])
async def list_projects_for_member(user_id: str, db: Session = Depends(get_db)):
    """List all projects for a specific lab member."""
    projects = ProjectManager.list_projects_for_member(db, user_id)
    return projects


@app.post("/api/projects/{project_id}/papers/{paper_id}", status_code=200)
async def attach_paper_to_project(
    project_id: str,
    paper_id: str,
    db: Session = Depends(get_db)
):
    """Attach a paper to a project."""
    success = ProjectManager.attach_paper(db, project_id, paper_id)
    if not success:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"status": "ok", "message": "Paper attached to project"}


@app.post("/api/projects/{project_id}/experiments/{experiment_id}", status_code=200)
async def attach_experiment_to_project(
    project_id: str,
    experiment_id: str,
    db: Session = Depends(get_db)
):
    """Attach an experiment to a project."""
    success = ProjectManager.attach_experiment(db, project_id, experiment_id)
    if not success:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"status": "ok", "message": "Experiment attached to project"}


# ============================================================================
# Experiment Endpoints
# ============================================================================

@app.post("/api/experiments", response_model=Experiment, status_code=201)
async def create_experiment(
    experiment_data: ExperimentCreate,
    db: Session = Depends(get_db)
):
    """Create a new experiment."""
    try:
        experiment = ExperimentManager.create_experiment(db, experiment_data)
        return experiment
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/experiments/{experiment_id}", response_model=Experiment)
async def get_experiment(experiment_id: str, db: Session = Depends(get_db)):
    """Get an experiment by ID."""
    experiment = ExperimentManager.get_experiment(db, experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return experiment


@app.put("/api/experiments/{experiment_id}", response_model=Experiment)
async def update_experiment(
    experiment_id: str,
    update_data: ExperimentUpdate,
    db: Session = Depends(get_db)
):
    """Update an experiment."""
    experiment = ExperimentManager.update_experiment(db, experiment_id, update_data)
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return experiment


@app.delete("/api/experiments/{experiment_id}", status_code=204)
async def delete_experiment(experiment_id: str, db: Session = Depends(get_db)):
    """Delete an experiment."""
    success = ExperimentManager.delete_experiment(db, experiment_id)
    if not success:
        raise HTTPException(status_code=404, detail="Experiment not found")


@app.get("/api/experiments", response_model=List[Experiment])
async def list_experiments(
    project_id: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """List experiments with optional filtering."""
    experiments = ExperimentManager.list_experiments(
        db, project_id=project_id, status=status, limit=limit, offset=offset
    )
    return experiments


@app.get("/api/projects/{project_id}/timeline")
async def get_project_timeline(project_id: str, db: Session = Depends(get_db)):
    """Get experiment timeline for a project."""
    timeline = ExperimentManager.get_experiment_timeline(db, project_id)
    return {"project_id": project_id, "timeline": timeline}


@app.get("/api/experiments/stats")
async def get_experiment_stats(
    project_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get experiment statistics."""
    stats = ExperimentManager.get_statistics(db, project_id)
    return stats


# ============================================================================
# Paper Corpus Endpoints
# ============================================================================

@app.post("/api/papers/index", status_code=201)
async def index_paper(paper: Paper):
    """Index a paper in the corpus."""
    success = paper_manager.index_paper(
        paper_id=paper.paper_id,
        title=paper.title,
        abstract=paper.abstract,
        full_text=paper.full_text,
        metadata={
            "authors": ",".join(paper.authors) if paper.authors else "",
            "year": paper.year or 0,
            "journal": paper.journal or "",
            "doi": paper.doi or "",
            **paper.metadata
        }
    )
    if success:
        return {"status": "ok", "message": "Paper indexed successfully"}
    raise HTTPException(status_code=500, detail="Failed to index paper")


@app.post("/api/papers/index_bulk", status_code=201)
async def index_papers_bulk(papers: List[Paper]):
    """Index multiple papers in bulk."""
    count = paper_manager.index_papers_bulk(papers)
    return {"status": "ok", "indexed": count}


@app.get("/api/papers/search", response_model=List[SearchResult])
async def search_papers(query: str, top_k: int = 10):
    """Perform semantic search on the paper corpus."""
    results = paper_manager.semantic_search(query, top_k=top_k)
    return results


@app.get("/api/papers/{paper_id}")
async def get_paper(paper_id: str):
    """Get a specific paper by ID."""
    paper = paper_manager.get_paper(paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return paper


@app.delete("/api/papers/{paper_id}", status_code=204)
async def delete_paper(paper_id: str):
    """Delete a paper from the corpus."""
    success = paper_manager.delete_paper(paper_id)
    if not success:
        raise HTTPException(status_code=404, detail="Paper not found")


@app.get("/api/papers/stats")
async def get_corpus_stats():
    """Get paper corpus statistics."""
    stats = paper_manager.get_collection_stats()
    return stats


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
