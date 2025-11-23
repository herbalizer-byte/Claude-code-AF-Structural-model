"""
Comprehensive tests for Research Network module.

Tests cover:
- Lab member management
- Research project collaboration
- Paper corpus indexing and search
- Experiment tracking
- Integration between modules
"""

from __future__ import annotations

import pytest
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.research_network.database import Base
from backend.research_network.lab_manager import (
    LabMemberManager,
    LabMemberCreate,
    LabMemberUpdate
)
from backend.research_network.collaboration import (
    ProjectManager,
    ResearchProjectCreate,
    ResearchProjectUpdate
)
from backend.research_network.experiment_tracker import (
    ExperimentManager,
    ExperimentCreate,
    ExperimentUpdate
)
from backend.research_network.paper_corpus import (
    PaperCorpusManager,
    Paper
)


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def db_session():
    """Create a test database session."""
    # Create in-memory SQLite database
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()

    yield session

    session.close()


@pytest.fixture
def temp_chroma_dir():
    """Create a temporary directory for ChromaDB."""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)


@pytest.fixture
def paper_manager(temp_chroma_dir, monkeypatch):
    """Create a paper corpus manager with temporary storage."""
    # Monkeypatch the CHROMA_DIR to use temp directory
    import backend.research_network.paper_corpus as pc_module
    monkeypatch.setattr(pc_module, "CHROMA_DIR", Path(temp_chroma_dir))

    manager = PaperCorpusManager(collection_name="test_papers")
    yield manager

    # Cleanup
    manager.clear_collection()


# ============================================================================
# Lab Member Tests
# ============================================================================

def test_create_lab_member(db_session):
    """Test creating a lab member."""
    member_data = LabMemberCreate(
        user_id="jbatley001",
        name="Jacqui Batley",
        role="PI",
        permissions=["admin", "read_all", "write_all"],
        email="jacqui@batleylab.org"
    )

    member = LabMemberManager.create_member(db_session, member_data)

    assert member.user_id == "jbatley001"
    assert member.name == "Jacqui Batley"
    assert member.role == "PI"
    assert "admin" in member.permissions
    assert member.email == "jacqui@batleylab.org"


def test_create_duplicate_member_fails(db_session):
    """Test that creating a duplicate member raises an error."""
    member_data = LabMemberCreate(
        user_id="tbatley001",
        name="Tom",
        role="PhD"
    )

    LabMemberManager.create_member(db_session, member_data)

    with pytest.raises(ValueError, match="already exists"):
        LabMemberManager.create_member(db_session, member_data)


def test_get_lab_member(db_session):
    """Test retrieving a lab member."""
    member_data = LabMemberCreate(
        user_id="obatley001",
        name="Owen",
        role="postdoc"
    )

    LabMemberManager.create_member(db_session, member_data)
    retrieved = LabMemberManager.get_member(db_session, "obatley001")

    assert retrieved is not None
    assert retrieved.user_id == "obatley001"
    assert retrieved.name == "Owen"


def test_update_lab_member(db_session):
    """Test updating a lab member."""
    member_data = LabMemberCreate(
        user_id="abatley001",
        name="Aria",
        role="PhD"
    )

    LabMemberManager.create_member(db_session, member_data)

    update_data = LabMemberUpdate(
        role="postdoc",
        permissions=["read_projects", "write_experiments"]
    )
    updated = LabMemberManager.update_member(db_session, "abatley001", update_data)

    assert updated.role == "postdoc"
    assert "read_projects" in updated.permissions


def test_delete_lab_member(db_session):
    """Test deleting a lab member."""
    member_data = LabMemberCreate(
        user_id="temp001",
        name="Temp User",
        role="honours"
    )

    LabMemberManager.create_member(db_session, member_data)
    success = LabMemberManager.delete_member(db_session, "temp001")

    assert success is True
    assert LabMemberManager.get_member(db_session, "temp001") is None


def test_list_members_by_role(db_session):
    """Test listing members filtered by role."""
    # Create multiple members with different roles
    LabMemberManager.create_member(
        db_session,
        LabMemberCreate(user_id="phd1", name="PhD Student 1", role="PhD")
    )
    LabMemberManager.create_member(
        db_session,
        LabMemberCreate(user_id="phd2", name="PhD Student 2", role="PhD")
    )
    LabMemberManager.create_member(
        db_session,
        LabMemberCreate(user_id="postdoc1", name="Postdoc 1", role="postdoc")
    )

    phd_students = LabMemberManager.list_members(db_session, role="PhD")
    assert len(phd_students) == 2

    postdocs = LabMemberManager.list_members(db_session, role="postdoc")
    assert len(postdocs) == 1


def test_assign_member_to_project(db_session):
    """Test assigning a member to a project."""
    member_data = LabMemberCreate(
        user_id="test001",
        name="Test User",
        role="PhD"
    )

    LabMemberManager.create_member(db_session, member_data)
    success = LabMemberManager.assign_to_project(db_session, "test001", "proj_001")

    assert success is True

    member = LabMemberManager.get_member(db_session, "test001")
    assert "proj_001" in member.project_ids


def test_check_permission(db_session):
    """Test checking member permissions."""
    member_data = LabMemberCreate(
        user_id="perm_test",
        name="Permission Test",
        role="PhD",
        permissions=["read_projects", "write_experiments"]
    )

    LabMemberManager.create_member(db_session, member_data)

    assert LabMemberManager.check_permission(db_session, "perm_test", "read_projects") is True
    assert LabMemberManager.check_permission(db_session, "perm_test", "admin") is False


# ============================================================================
# Research Project Tests
# ============================================================================

def test_create_project(db_session):
    """Test creating a research project."""
    project_data = ResearchProjectCreate(
        project_id="proj_blackleg_2024",
        title="Canola Blackleg Resistance Genomics",
        description="Investigating genetic markers for blackleg resistance",
        member_ids=["jbatley001", "tbatley001"],
        metadata={"funding": "ARC Grant"}
    )

    project = ProjectManager.create_project(db_session, project_data)

    assert project.project_id == "proj_blackleg_2024"
    assert project.title == "Canola Blackleg Resistance Genomics"
    assert len(project.member_ids) == 2
    assert project.metadata["funding"] == "ARC Grant"


def test_create_duplicate_project_fails(db_session):
    """Test that creating a duplicate project raises an error."""
    project_data = ResearchProjectCreate(
        project_id="proj_duplicate",
        title="Duplicate Project"
    )

    ProjectManager.create_project(db_session, project_data)

    with pytest.raises(ValueError, match="already exists"):
        ProjectManager.create_project(db_session, project_data)


def test_update_project(db_session):
    """Test updating a research project."""
    project_data = ResearchProjectCreate(
        project_id="proj_update_test",
        title="Original Title",
        status="active"
    )

    ProjectManager.create_project(db_session, project_data)

    update_data = ResearchProjectUpdate(
        title="Updated Title",
        status="completed"
    )
    updated = ProjectManager.update_project(db_session, "proj_update_test", update_data)

    assert updated.title == "Updated Title"
    assert updated.status == "completed"


def test_list_projects_for_member(db_session):
    """Test listing projects for a specific member."""
    # Create projects
    ProjectManager.create_project(
        db_session,
        ResearchProjectCreate(
            project_id="proj_001",
            title="Project 1",
            member_ids=["user1", "user2"]
        )
    )
    ProjectManager.create_project(
        db_session,
        ResearchProjectCreate(
            project_id="proj_002",
            title="Project 2",
            member_ids=["user2", "user3"]
        )
    )
    ProjectManager.create_project(
        db_session,
        ResearchProjectCreate(
            project_id="proj_003",
            title="Project 3",
            member_ids=["user3"]
        )
    )

    user2_projects = ProjectManager.list_projects_for_member(db_session, "user2")
    assert len(user2_projects) == 2


def test_attach_paper_to_project(db_session):
    """Test attaching a paper to a project."""
    project_data = ResearchProjectCreate(
        project_id="proj_papers",
        title="Project with Papers"
    )

    ProjectManager.create_project(db_session, project_data)
    success = ProjectManager.attach_paper(db_session, "proj_papers", "paper_001")

    assert success is True

    project = ProjectManager.get_project(db_session, "proj_papers")
    assert "paper_001" in project.paper_ids


def test_attach_experiment_to_project(db_session):
    """Test attaching an experiment to a project."""
    project_data = ResearchProjectCreate(
        project_id="proj_experiments",
        title="Project with Experiments"
    )

    ProjectManager.create_project(db_session, project_data)
    success = ProjectManager.attach_experiment(db_session, "proj_experiments", "exp_001")

    assert success is True

    project = ProjectManager.get_project(db_session, "proj_experiments")
    assert "exp_001" in project.experiment_ids


# ============================================================================
# Experiment Tracker Tests
# ============================================================================

def test_create_experiment(db_session):
    """Test creating an experiment."""
    experiment_data = ExperimentCreate(
        experiment_id="exp_field_trial_001",
        project_id="proj_blackleg_2024",
        title="Field Trial - Blackleg Resistance",
        description="Testing resistance markers in field conditions",
        protocol_reference="vstack://protocols/field_trial_v2",
        metadata={"location": "UWA Research Farm"}
    )

    experiment = ExperimentManager.create_experiment(db_session, experiment_data)

    assert experiment.experiment_id == "exp_field_trial_001"
    assert experiment.project_id == "proj_blackleg_2024"
    assert experiment.protocol_reference == "vstack://protocols/field_trial_v2"
    assert experiment.metadata["location"] == "UWA Research Farm"


def test_update_experiment_status(db_session):
    """Test updating an experiment's status."""
    experiment_data = ExperimentCreate(
        experiment_id="exp_status_test",
        project_id="proj_001",
        title="Status Test Experiment",
        status="planned"
    )

    ExperimentManager.create_experiment(db_session, experiment_data)

    update_data = ExperimentUpdate(status="running")
    updated = ExperimentManager.update_experiment(db_session, "exp_status_test", update_data)

    assert updated.status == "running"


def test_list_experiments_by_project(db_session):
    """Test listing experiments for a specific project."""
    # Create experiments for different projects
    ExperimentManager.create_experiment(
        db_session,
        ExperimentCreate(
            experiment_id="exp_p1_1",
            project_id="proj_001",
            title="Project 1 Exp 1"
        )
    )
    ExperimentManager.create_experiment(
        db_session,
        ExperimentCreate(
            experiment_id="exp_p1_2",
            project_id="proj_001",
            title="Project 1 Exp 2"
        )
    )
    ExperimentManager.create_experiment(
        db_session,
        ExperimentCreate(
            experiment_id="exp_p2_1",
            project_id="proj_002",
            title="Project 2 Exp 1"
        )
    )

    proj_001_experiments = ExperimentManager.list_experiments(db_session, project_id="proj_001")
    assert len(proj_001_experiments) == 2


def test_link_experiment_to_version_stack(db_session):
    """Test linking an experiment to Version Stack."""
    experiment_data = ExperimentCreate(
        experiment_id="exp_vstack_test",
        project_id="proj_001",
        title="Version Stack Test"
    )

    ExperimentManager.create_experiment(db_session, experiment_data)

    success = ExperimentManager.link_to_version_stack(
        db_session,
        "exp_vstack_test",
        "data",
        "vstack://data/trial_results_v3"
    )

    assert success is True

    experiment = ExperimentManager.get_experiment(db_session, "exp_vstack_test")
    assert experiment.data_reference == "vstack://data/trial_results_v3"


def test_get_experiment_timeline(db_session):
    """Test getting experiment timeline for a project."""
    # Create multiple experiments
    for i in range(3):
        ExperimentManager.create_experiment(
            db_session,
            ExperimentCreate(
                experiment_id=f"exp_timeline_{i}",
                project_id="proj_timeline",
                title=f"Timeline Experiment {i}",
                status="completed" if i == 0 else "running"
            )
        )

    timeline = ExperimentManager.get_experiment_timeline(db_session, "proj_timeline")
    assert len(timeline) == 3
    assert all("title" in exp for exp in timeline)


def test_get_experiment_statistics(db_session):
    """Test getting experiment statistics."""
    # Create experiments with different statuses
    ExperimentManager.create_experiment(
        db_session,
        ExperimentCreate(experiment_id="e1", project_id="p1", title="E1", status="planned")
    )
    ExperimentManager.create_experiment(
        db_session,
        ExperimentCreate(experiment_id="e2", project_id="p1", title="E2", status="running")
    )
    ExperimentManager.create_experiment(
        db_session,
        ExperimentCreate(experiment_id="e3", project_id="p1", title="E3", status="running")
    )

    stats = ExperimentManager.get_statistics(db_session, project_id="p1")
    assert stats["total"] == 3
    assert stats["by_status"]["running"] == 2
    assert stats["by_status"]["planned"] == 1


# ============================================================================
# Paper Corpus Tests
# ============================================================================

def test_index_paper(paper_manager):
    """Test indexing a single paper."""
    success = paper_manager.index_paper(
        paper_id="batley2024_blackleg",
        title="Novel genetic markers for blackleg resistance in canola",
        abstract="This study identifies new genetic markers associated with blackleg resistance.",
        metadata={"year": 2024, "journal": "Plant Genomics"}
    )

    assert success is True


def test_index_papers_bulk(paper_manager):
    """Test indexing multiple papers in bulk."""
    papers = [
        Paper(
            paper_id="paper_001",
            title="Genomic analysis of Brassica napus",
            abstract="Comprehensive genomic study of canola varieties.",
            authors=["Batley, J.", "Edwards, D."],
            year=2023,
            journal="Nature Genetics"
        ),
        Paper(
            paper_id="paper_002",
            title="Blackleg disease resistance mechanisms",
            abstract="Molecular mechanisms underlying blackleg resistance.",
            authors=["Smith, A.", "Jones, B."],
            year=2024,
            journal="Plant Disease"
        ),
        Paper(
            paper_id="paper_003",
            title="Marker-assisted selection in canola breeding",
            abstract="Application of molecular markers for canola improvement.",
            authors=["Wang, C."],
            year=2023,
            journal="Crop Science"
        )
    ]

    count = paper_manager.index_papers_bulk(papers)
    assert count == 3


def test_semantic_search(paper_manager):
    """Test semantic search on paper corpus."""
    # Index some papers first
    papers = [
        Paper(
            paper_id="p1",
            title="Blackleg resistance in canola",
            abstract="Study of blackleg resistance mechanisms in Brassica napus"
        ),
        Paper(
            paper_id="p2",
            title="Genomic selection for yield",
            abstract="Using genomic data to improve crop yield"
        ),
        Paper(
            paper_id="p3",
            title="Disease resistance breeding",
            abstract="Breeding strategies for disease resistance in crops"
        )
    ]
    paper_manager.index_papers_bulk(papers)

    # Search for blackleg-related papers
    results = paper_manager.semantic_search("blackleg resistance mechanisms", top_k=2)

    assert len(results) <= 2
    # The most relevant result should be about blackleg
    assert results[0].paper_id == "p1"
    assert results[0].score > 0


def test_get_paper(paper_manager):
    """Test retrieving a specific paper."""
    paper_manager.index_paper(
        paper_id="test_paper",
        title="Test Paper",
        abstract="This is a test abstract"
    )

    paper = paper_manager.get_paper("test_paper")

    assert paper is not None
    assert paper["paper_id"] == "test_paper"
    assert paper["metadata"]["title"] == "Test Paper"


def test_delete_paper(paper_manager):
    """Test deleting a paper."""
    paper_manager.index_paper(
        paper_id="delete_test",
        title="Paper to Delete",
        abstract="This paper will be deleted"
    )

    success = paper_manager.delete_paper("delete_test")
    assert success is True

    paper = paper_manager.get_paper("delete_test")
    assert paper is None


def test_get_collection_stats(paper_manager):
    """Test getting collection statistics."""
    # Index a few papers
    for i in range(5):
        paper_manager.index_paper(
            paper_id=f"stats_paper_{i}",
            title=f"Paper {i}",
            abstract=f"Abstract {i}"
        )

    stats = paper_manager.get_collection_stats()
    assert stats["count"] == 5
    assert stats["collection_name"] == "test_papers"


def test_get_references(paper_manager):
    """Test getting formatted references."""
    papers = [
        Paper(
            paper_id="ref1",
            title="First Reference",
            authors=["Author A"],
            year=2023,
            journal="Journal A",
            doi="10.1234/ref1"
        ),
        Paper(
            paper_id="ref2",
            title="Second Reference",
            authors=["Author B"],
            year=2024,
            journal="Journal B",
            doi="10.1234/ref2"
        )
    ]
    paper_manager.index_papers_bulk(papers)

    refs = paper_manager.get_references(["ref1", "ref2"])

    assert len(refs) == 2
    assert refs[0]["title"] == "First Reference"
    assert refs[1]["year"] == 2024


# ============================================================================
# Integration Tests
# ============================================================================

def test_full_workflow_integration(db_session, paper_manager):
    """Test a complete workflow integrating all modules."""
    # 1. Create lab members
    pi = LabMemberManager.create_member(
        db_session,
        LabMemberCreate(
            user_id="jbatley",
            name="Jacqui Batley",
            role="PI",
            permissions=["admin"]
        )
    )
    phd = LabMemberManager.create_member(
        db_session,
        LabMemberCreate(
            user_id="tstudent",
            name="Tom Student",
            role="PhD",
            permissions=["read_projects", "write_experiments"]
        )
    )

    # 2. Create a research project
    project = ProjectManager.create_project(
        db_session,
        ResearchProjectCreate(
            project_id="proj_integration",
            title="Integration Test Project",
            member_ids=[pi.user_id, phd.user_id]
        )
    )

    # 3. Index papers
    paper = Paper(
        paper_id="integration_paper",
        title="Integration Test Paper",
        abstract="Paper for integration testing",
        authors=["Batley, J."]
    )
    paper_manager.index_papers_bulk([paper])

    # 4. Attach paper to project
    ProjectManager.attach_paper(db_session, project.project_id, paper.paper_id)

    # 5. Create an experiment
    experiment = ExperimentManager.create_experiment(
        db_session,
        ExperimentCreate(
            experiment_id="exp_integration",
            project_id=project.project_id,
            title="Integration Test Experiment",
            protocol_reference="vstack://protocols/test_protocol"
        )
    )

    # 6. Attach experiment to project
    ProjectManager.attach_experiment(db_session, project.project_id, experiment.experiment_id)

    # 7. Verify everything is connected
    final_project = ProjectManager.get_project(db_session, project.project_id)
    assert len(final_project.member_ids) == 2
    assert paper.paper_id in final_project.paper_ids
    assert experiment.experiment_id in final_project.experiment_ids

    # 8. Search papers
    search_results = paper_manager.semantic_search("integration testing", top_k=1)
    assert len(search_results) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
