"""
Experiment Tracking Module.

This module provides functionality for tracking research experiments,
including protocols, data references, and integration with Version Stack.
"""

from __future__ import annotations

from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy import Column, String, DateTime, JSON, Text
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from .database import Base


# SQLAlchemy Model
class ExperimentModel(Base):
    """Database model for experiments."""

    __tablename__ = "experiments"

    experiment_id = Column(String, primary_key=True, index=True)
    project_id = Column(String, nullable=False, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    protocol_reference = Column(String, nullable=True)  # Can point to Version Stack entry
    data_reference = Column(String, nullable=True)  # Can point to Version Stack entry
    status = Column(String, default="planned")  # planned, running, completed, failed
    metadata = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# Pydantic Models for API
class ExperimentCreate(BaseModel):
    """Schema for creating a new experiment."""

    experiment_id: str = Field(..., description="Unique experiment identifier")
    project_id: str = Field(..., description="Associated project ID")
    title: str = Field(..., description="Experiment title")
    description: Optional[str] = Field(None, description="Experiment description")
    protocol_reference: Optional[str] = Field(
        None,
        description="Reference to protocol (can be Version Stack entry)"
    )
    data_reference: Optional[str] = Field(
        None,
        description="Reference to data (can be Version Stack entry)"
    )
    status: str = Field(default="planned", description="Experiment status")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    class Config:
        json_schema_extra = {
            "example": {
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
            }
        }


class ExperimentUpdate(BaseModel):
    """Schema for updating an experiment."""

    title: Optional[str] = None
    description: Optional[str] = None
    protocol_reference: Optional[str] = None
    data_reference: Optional[str] = None
    status: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class Experiment(BaseModel):
    """Schema for experiment response."""

    experiment_id: str
    project_id: str
    title: str
    description: Optional[str]
    protocol_reference: Optional[str]
    data_reference: Optional[str]
    status: str
    metadata: Dict[str, Any]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# CRUD Operations
class ExperimentManager:
    """Manager class for experiment tracking operations."""

    @staticmethod
    def create_experiment(db: Session, experiment_data: ExperimentCreate) -> ExperimentModel:
        """
        Create a new experiment.

        Args:
            db: Database session
            experiment_data: Experiment creation data

        Returns:
            Created experiment model

        Raises:
            ValueError: If experiment_id already exists

        Example:
            >>> experiment_data = ExperimentCreate(
            ...     experiment_id="exp_field_trial_001",
            ...     project_id="proj_blackleg_2024",
            ...     title="Field Trial - Blackleg Resistance"
            ... )
            >>> experiment = ExperimentManager.create_experiment(db, experiment_data)
        """
        # Check if experiment_id already exists
        existing = db.query(ExperimentModel).filter(
            ExperimentModel.experiment_id == experiment_data.experiment_id
        ).first()
        if existing:
            raise ValueError(f"Experiment ID {experiment_data.experiment_id} already exists")

        # Create new experiment
        db_experiment = ExperimentModel(
            experiment_id=experiment_data.experiment_id,
            project_id=experiment_data.project_id,
            title=experiment_data.title,
            description=experiment_data.description,
            protocol_reference=experiment_data.protocol_reference,
            data_reference=experiment_data.data_reference,
            status=experiment_data.status,
            metadata=experiment_data.metadata,
        )
        db.add(db_experiment)
        db.commit()
        db.refresh(db_experiment)
        return db_experiment

    @staticmethod
    def get_experiment(db: Session, experiment_id: str) -> Optional[ExperimentModel]:
        """
        Get an experiment by ID.

        Args:
            db: Database session
            experiment_id: Experiment identifier

        Returns:
            Experiment model or None if not found

        Example:
            >>> experiment = ExperimentManager.get_experiment(db, "exp_field_trial_001")
        """
        return db.query(ExperimentModel).filter(
            ExperimentModel.experiment_id == experiment_id
        ).first()

    @staticmethod
    def update_experiment(
        db: Session,
        experiment_id: str,
        update_data: ExperimentUpdate
    ) -> Optional[ExperimentModel]:
        """
        Update an experiment's information.

        Args:
            db: Database session
            experiment_id: Experiment identifier
            update_data: Fields to update

        Returns:
            Updated experiment model or None if not found

        Example:
            >>> update_data = ExperimentUpdate(status="completed")
            >>> experiment = ExperimentManager.update_experiment(
            ...     db, "exp_field_trial_001", update_data
            ... )
        """
        db_experiment = ExperimentManager.get_experiment(db, experiment_id)
        if not db_experiment:
            return None

        # Update fields
        update_dict = update_data.model_dump(exclude_unset=True)
        for field, value in update_dict.items():
            setattr(db_experiment, field, value)

        db_experiment.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(db_experiment)
        return db_experiment

    @staticmethod
    def delete_experiment(db: Session, experiment_id: str) -> bool:
        """
        Delete an experiment.

        Args:
            db: Database session
            experiment_id: Experiment identifier

        Returns:
            True if deleted, False if not found

        Example:
            >>> success = ExperimentManager.delete_experiment(db, "exp_field_trial_001")
        """
        db_experiment = ExperimentManager.get_experiment(db, experiment_id)
        if not db_experiment:
            return False

        db.delete(db_experiment)
        db.commit()
        return True

    @staticmethod
    def list_experiments(
        db: Session,
        project_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[ExperimentModel]:
        """
        List experiments with optional filtering.

        Args:
            db: Database session
            project_id: Optional project filter
            status: Optional status filter (planned, running, completed, failed)
            limit: Maximum number of results
            offset: Number of results to skip

        Returns:
            List of experiment models

        Example:
            >>> # Get all running experiments
            >>> running = ExperimentManager.list_experiments(db, status="running")
            >>> # Get experiments for a specific project
            >>> project_exps = ExperimentManager.list_experiments(
            ...     db, project_id="proj_blackleg_2024"
            ... )
        """
        query = db.query(ExperimentModel)

        if project_id:
            query = query.filter(ExperimentModel.project_id == project_id)

        if status:
            query = query.filter(ExperimentModel.status == status)

        return query.offset(offset).limit(limit).all()

    @staticmethod
    def link_to_version_stack(
        db: Session,
        experiment_id: str,
        reference_type: str,
        vstack_uri: str
    ) -> bool:
        """
        Link an experiment to a Version Stack entry.

        Args:
            db: Database session
            experiment_id: Experiment identifier
            reference_type: Type of reference ("protocol" or "data")
            vstack_uri: Version Stack URI (e.g., "vstack://protocols/field_trial_v2")

        Returns:
            True if linked successfully, False if experiment not found

        Example:
            >>> success = ExperimentManager.link_to_version_stack(
            ...     db,
            ...     "exp_field_trial_001",
            ...     "protocol",
            ...     "vstack://protocols/field_trial_v2"
            ... )
        """
        db_experiment = ExperimentManager.get_experiment(db, experiment_id)
        if not db_experiment:
            return False

        if reference_type == "protocol":
            db_experiment.protocol_reference = vstack_uri
        elif reference_type == "data":
            db_experiment.data_reference = vstack_uri
        else:
            raise ValueError(f"Invalid reference_type: {reference_type}")

        db_experiment.updated_at = datetime.utcnow()
        db.commit()
        return True

    @staticmethod
    def get_experiment_timeline(
        db: Session,
        project_id: str
    ) -> List[Dict[str, Any]]:
        """
        Get a timeline of experiments for a project.

        Args:
            db: Database session
            project_id: Project identifier

        Returns:
            List of experiments sorted by creation date

        Example:
            >>> timeline = ExperimentManager.get_experiment_timeline(
            ...     db, "proj_blackleg_2024"
            ... )
            >>> for exp in timeline:
            ...     print(f"{exp['created_at']}: {exp['title']} ({exp['status']})")
        """
        experiments = db.query(ExperimentModel).filter(
            ExperimentModel.project_id == project_id
        ).order_by(ExperimentModel.created_at).all()

        timeline = []
        for exp in experiments:
            timeline.append({
                "experiment_id": exp.experiment_id,
                "title": exp.title,
                "status": exp.status,
                "created_at": exp.created_at,
                "updated_at": exp.updated_at,
                "metadata": exp.metadata
            })

        return timeline

    @staticmethod
    def get_statistics(db: Session, project_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Get statistics about experiments.

        Args:
            db: Database session
            project_id: Optional project filter

        Returns:
            Dictionary with experiment statistics

        Example:
            >>> stats = ExperimentManager.get_statistics(db)
            >>> print(f"Total: {stats['total']}, Running: {stats['by_status']['running']}")
        """
        query = db.query(ExperimentModel)

        if project_id:
            query = query.filter(ExperimentModel.project_id == project_id)

        all_experiments = query.all()

        # Count by status
        status_counts = {}
        for exp in all_experiments:
            status = exp.status
            status_counts[status] = status_counts.get(status, 0) + 1

        return {
            "total": len(all_experiments),
            "by_status": status_counts,
            "project_id": project_id
        }
