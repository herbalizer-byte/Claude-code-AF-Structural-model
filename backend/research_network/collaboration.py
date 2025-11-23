"""
Research Project Collaboration Module.

This module provides functionality for managing research projects,
including member assignments, paper attachments, and experiment tracking.
"""

from __future__ import annotations

from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy import Column, String, DateTime, JSON, Text
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from .database import Base


# SQLAlchemy Model
class ResearchProjectModel(Base):
    """Database model for research projects."""

    __tablename__ = "research_projects"

    project_id = Column(String, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    member_ids = Column(JSON, default=list)  # List of user IDs
    paper_ids = Column(JSON, default=list)  # List of paper IDs
    experiment_ids = Column(JSON, default=list)  # List of experiment IDs
    status = Column(String, default="active")  # active, completed, archived
    metadata = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# Pydantic Models for API
class ResearchProjectCreate(BaseModel):
    """Schema for creating a new research project."""

    project_id: str = Field(..., description="Unique project identifier")
    title: str = Field(..., description="Project title")
    description: Optional[str] = Field(None, description="Project description")
    member_ids: List[str] = Field(default_factory=list, description="List of member user IDs")
    status: str = Field(default="active", description="Project status")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    class Config:
        json_schema_extra = {
            "example": {
                "project_id": "proj_blackleg_2024",
                "title": "Canola Blackleg Resistance Genomics",
                "description": "Investigating genetic markers for blackleg resistance in Brassica napus",
                "member_ids": ["jbatley001", "tbatley001"],
                "status": "active",
                "metadata": {"funding": "ARC Grant", "start_date": "2024-01-01"}
            }
        }


class ResearchProjectUpdate(BaseModel):
    """Schema for updating a research project."""

    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class ResearchProject(BaseModel):
    """Schema for research project response."""

    project_id: str
    title: str
    description: Optional[str]
    member_ids: List[str]
    paper_ids: List[str]
    experiment_ids: List[str]
    status: str
    metadata: Dict[str, Any]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# CRUD Operations
class ProjectManager:
    """Manager class for research project operations."""

    @staticmethod
    def create_project(db: Session, project_data: ResearchProjectCreate) -> ResearchProjectModel:
        """
        Create a new research project.

        Args:
            db: Database session
            project_data: Project creation data

        Returns:
            Created research project model

        Raises:
            ValueError: If project_id already exists

        Example:
            >>> project_data = ResearchProjectCreate(
            ...     project_id="proj_blackleg_2024",
            ...     title="Canola Blackleg Resistance Genomics"
            ... )
            >>> project = ProjectManager.create_project(db, project_data)
        """
        # Check if project_id already exists
        existing = db.query(ResearchProjectModel).filter(
            ResearchProjectModel.project_id == project_data.project_id
        ).first()
        if existing:
            raise ValueError(f"Project ID {project_data.project_id} already exists")

        # Create new project
        db_project = ResearchProjectModel(
            project_id=project_data.project_id,
            title=project_data.title,
            description=project_data.description,
            member_ids=project_data.member_ids,
            paper_ids=[],
            experiment_ids=[],
            status=project_data.status,
            metadata=project_data.metadata,
        )
        db.add(db_project)
        db.commit()
        db.refresh(db_project)
        return db_project

    @staticmethod
    def get_project(db: Session, project_id: str) -> Optional[ResearchProjectModel]:
        """
        Get a research project by ID.

        Args:
            db: Database session
            project_id: Project identifier

        Returns:
            Research project model or None if not found

        Example:
            >>> project = ProjectManager.get_project(db, "proj_blackleg_2024")
        """
        return db.query(ResearchProjectModel).filter(
            ResearchProjectModel.project_id == project_id
        ).first()

    @staticmethod
    def update_project(
        db: Session,
        project_id: str,
        update_data: ResearchProjectUpdate
    ) -> Optional[ResearchProjectModel]:
        """
        Update a research project's information.

        Args:
            db: Database session
            project_id: Project identifier
            update_data: Fields to update

        Returns:
            Updated research project model or None if not found

        Example:
            >>> update_data = ResearchProjectUpdate(status="completed")
            >>> project = ProjectManager.update_project(db, "proj_blackleg_2024", update_data)
        """
        db_project = ProjectManager.get_project(db, project_id)
        if not db_project:
            return None

        # Update fields
        update_dict = update_data.model_dump(exclude_unset=True)
        for field, value in update_dict.items():
            setattr(db_project, field, value)

        db_project.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(db_project)
        return db_project

    @staticmethod
    def delete_project(db: Session, project_id: str) -> bool:
        """
        Delete a research project.

        Args:
            db: Database session
            project_id: Project identifier

        Returns:
            True if deleted, False if not found

        Example:
            >>> success = ProjectManager.delete_project(db, "proj_blackleg_2024")
        """
        db_project = ProjectManager.get_project(db, project_id)
        if not db_project:
            return False

        db.delete(db_project)
        db.commit()
        return True

    @staticmethod
    def list_projects(
        db: Session,
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[ResearchProjectModel]:
        """
        List research projects with optional filtering.

        Args:
            db: Database session
            status: Optional status filter (active, completed, archived)
            limit: Maximum number of results
            offset: Number of results to skip

        Returns:
            List of research project models

        Example:
            >>> active_projects = ProjectManager.list_projects(db, status="active")
            >>> all_projects = ProjectManager.list_projects(db)
        """
        query = db.query(ResearchProjectModel)

        if status:
            query = query.filter(ResearchProjectModel.status == status)

        return query.offset(offset).limit(limit).all()

    @staticmethod
    def list_projects_for_member(db: Session, user_id: str) -> List[ResearchProjectModel]:
        """
        List all projects for a specific lab member.

        Args:
            db: Database session
            user_id: User identifier

        Returns:
            List of research project models

        Example:
            >>> projects = ProjectManager.list_projects_for_member(db, "tbatley001")
        """
        # Query all projects and filter by member_ids containing user_id
        all_projects = db.query(ResearchProjectModel).all()
        return [p for p in all_projects if user_id in p.member_ids]

    @staticmethod
    def add_member(db: Session, project_id: str, user_id: str) -> bool:
        """
        Add a lab member to a project.

        Args:
            db: Database session
            project_id: Project identifier
            user_id: User identifier

        Returns:
            True if added, False if project not found

        Example:
            >>> success = ProjectManager.add_member(
            ...     db, "proj_blackleg_2024", "tbatley001"
            ... )
        """
        db_project = ProjectManager.get_project(db, project_id)
        if not db_project:
            return False

        # Add user_id if not already present
        if user_id not in db_project.member_ids:
            member_ids = db_project.member_ids.copy()
            member_ids.append(user_id)
            db_project.member_ids = member_ids
            db_project.updated_at = datetime.utcnow()
            db.commit()

        return True

    @staticmethod
    def remove_member(db: Session, project_id: str, user_id: str) -> bool:
        """
        Remove a lab member from a project.

        Args:
            db: Database session
            project_id: Project identifier
            user_id: User identifier

        Returns:
            True if removed, False if project not found

        Example:
            >>> success = ProjectManager.remove_member(
            ...     db, "proj_blackleg_2024", "tbatley001"
            ... )
        """
        db_project = ProjectManager.get_project(db, project_id)
        if not db_project:
            return False

        # Remove user_id if present
        if user_id in db_project.member_ids:
            member_ids = db_project.member_ids.copy()
            member_ids.remove(user_id)
            db_project.member_ids = member_ids
            db_project.updated_at = datetime.utcnow()
            db.commit()

        return True

    @staticmethod
    def attach_paper(db: Session, project_id: str, paper_id: str) -> bool:
        """
        Attach a paper to a project.

        Args:
            db: Database session
            project_id: Project identifier
            paper_id: Paper identifier

        Returns:
            True if attached, False if project not found

        Example:
            >>> success = ProjectManager.attach_paper(
            ...     db, "proj_blackleg_2024", "paper_001"
            ... )
        """
        db_project = ProjectManager.get_project(db, project_id)
        if not db_project:
            return False

        # Add paper_id if not already present
        if paper_id not in db_project.paper_ids:
            paper_ids = db_project.paper_ids.copy()
            paper_ids.append(paper_id)
            db_project.paper_ids = paper_ids
            db_project.updated_at = datetime.utcnow()
            db.commit()

        return True

    @staticmethod
    def detach_paper(db: Session, project_id: str, paper_id: str) -> bool:
        """
        Detach a paper from a project.

        Args:
            db: Database session
            project_id: Project identifier
            paper_id: Paper identifier

        Returns:
            True if detached, False if project not found

        Example:
            >>> success = ProjectManager.detach_paper(
            ...     db, "proj_blackleg_2024", "paper_001"
            ... )
        """
        db_project = ProjectManager.get_project(db, project_id)
        if not db_project:
            return False

        # Remove paper_id if present
        if paper_id in db_project.paper_ids:
            paper_ids = db_project.paper_ids.copy()
            paper_ids.remove(paper_id)
            db_project.paper_ids = paper_ids
            db_project.updated_at = datetime.utcnow()
            db.commit()

        return True

    @staticmethod
    def attach_experiment(db: Session, project_id: str, experiment_id: str) -> bool:
        """
        Attach an experiment to a project.

        Args:
            db: Database session
            project_id: Project identifier
            experiment_id: Experiment identifier

        Returns:
            True if attached, False if project not found

        Example:
            >>> success = ProjectManager.attach_experiment(
            ...     db, "proj_blackleg_2024", "exp_field_trial_001"
            ... )
        """
        db_project = ProjectManager.get_project(db, project_id)
        if not db_project:
            return False

        # Add experiment_id if not already present
        if experiment_id not in db_project.experiment_ids:
            experiment_ids = db_project.experiment_ids.copy()
            experiment_ids.append(experiment_id)
            db_project.experiment_ids = experiment_ids
            db_project.updated_at = datetime.utcnow()
            db.commit()

        return True

    @staticmethod
    def detach_experiment(db: Session, project_id: str, experiment_id: str) -> bool:
        """
        Detach an experiment from a project.

        Args:
            db: Database session
            project_id: Project identifier
            experiment_id: Experiment identifier

        Returns:
            True if detached, False if project not found

        Example:
            >>> success = ProjectManager.detach_experiment(
            ...     db, "proj_blackleg_2024", "exp_field_trial_001"
            ... )
        """
        db_project = ProjectManager.get_project(db, project_id)
        if not db_project:
            return False

        # Remove experiment_id if present
        if experiment_id in db_project.experiment_ids:
            experiment_ids = db_project.experiment_ids.copy()
            experiment_ids.remove(experiment_id)
            db_project.experiment_ids = experiment_ids
            db_project.updated_at = datetime.utcnow()
            db.commit()

        return True
