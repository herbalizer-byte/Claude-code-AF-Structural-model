"""
Lab Member Management Module.

This module provides functionality for managing lab members,
their roles, permissions, and project associations.
"""

from __future__ import annotations

from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, JSON
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from .database import Base


# SQLAlchemy Model
class LabMemberModel(Base):
    """Database model for lab members."""

    __tablename__ = "lab_members"

    user_id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    role = Column(String, nullable=False)  # PI, postdoc, PhD, honours, other
    permissions = Column(JSON, default=list)  # List of permission strings
    project_ids = Column(JSON, default=list)  # List of associated project IDs
    email = Column(String, nullable=True)
    metadata = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# Pydantic Models for API
class LabMemberCreate(BaseModel):
    """Schema for creating a new lab member."""

    user_id: str = Field(..., description="Unique user identifier")
    name: str = Field(..., description="Full name of the lab member")
    role: str = Field(..., description="Role: PI, postdoc, PhD, honours, or other")
    permissions: List[str] = Field(default_factory=list, description="List of permissions")
    email: Optional[str] = Field(None, description="Email address")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "tbatley001",
                "name": "Tom Batley",
                "role": "PhD",
                "permissions": ["read_projects", "write_experiments"],
                "email": "tom@batleylab.org",
                "metadata": {"start_date": "2023-01-15"}
            }
        }


class LabMemberUpdate(BaseModel):
    """Schema for updating a lab member."""

    name: Optional[str] = None
    role: Optional[str] = None
    permissions: Optional[List[str]] = None
    email: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class LabMember(BaseModel):
    """Schema for lab member response."""

    user_id: str
    name: str
    role: str
    permissions: List[str]
    project_ids: List[str]
    email: Optional[str]
    metadata: Dict[str, Any]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# CRUD Operations
class LabMemberManager:
    """Manager class for lab member operations."""

    @staticmethod
    def create_member(db: Session, member_data: LabMemberCreate) -> LabMemberModel:
        """
        Create a new lab member.

        Args:
            db: Database session
            member_data: Lab member creation data

        Returns:
            Created lab member model

        Raises:
            ValueError: If user_id already exists

        Example:
            >>> member_data = LabMemberCreate(
            ...     user_id="tbatley001",
            ...     name="Tom Batley",
            ...     role="PhD"
            ... )
            >>> member = LabMemberManager.create_member(db, member_data)
        """
        # Check if user_id already exists
        existing = db.query(LabMemberModel).filter(
            LabMemberModel.user_id == member_data.user_id
        ).first()
        if existing:
            raise ValueError(f"User ID {member_data.user_id} already exists")

        # Create new member
        db_member = LabMemberModel(
            user_id=member_data.user_id,
            name=member_data.name,
            role=member_data.role,
            permissions=member_data.permissions,
            project_ids=[],
            email=member_data.email,
            metadata=member_data.metadata,
        )
        db.add(db_member)
        db.commit()
        db.refresh(db_member)
        return db_member

    @staticmethod
    def get_member(db: Session, user_id: str) -> Optional[LabMemberModel]:
        """
        Get a lab member by user ID.

        Args:
            db: Database session
            user_id: User identifier

        Returns:
            Lab member model or None if not found

        Example:
            >>> member = LabMemberManager.get_member(db, "tbatley001")
        """
        return db.query(LabMemberModel).filter(
            LabMemberModel.user_id == user_id
        ).first()

    @staticmethod
    def update_member(
        db: Session,
        user_id: str,
        update_data: LabMemberUpdate
    ) -> Optional[LabMemberModel]:
        """
        Update a lab member's information.

        Args:
            db: Database session
            user_id: User identifier
            update_data: Fields to update

        Returns:
            Updated lab member model or None if not found

        Example:
            >>> update_data = LabMemberUpdate(role="postdoc")
            >>> member = LabMemberManager.update_member(db, "tbatley001", update_data)
        """
        db_member = LabMemberManager.get_member(db, user_id)
        if not db_member:
            return None

        # Update fields
        update_dict = update_data.model_dump(exclude_unset=True)
        for field, value in update_dict.items():
            setattr(db_member, field, value)

        db_member.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(db_member)
        return db_member

    @staticmethod
    def delete_member(db: Session, user_id: str) -> bool:
        """
        Delete a lab member.

        Args:
            db: Database session
            user_id: User identifier

        Returns:
            True if deleted, False if not found

        Example:
            >>> success = LabMemberManager.delete_member(db, "tbatley001")
        """
        db_member = LabMemberManager.get_member(db, user_id)
        if not db_member:
            return False

        db.delete(db_member)
        db.commit()
        return True

    @staticmethod
    def list_members(
        db: Session,
        role: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[LabMemberModel]:
        """
        List lab members with optional filtering.

        Args:
            db: Database session
            role: Optional role filter (PI, postdoc, PhD, honours, other)
            limit: Maximum number of results
            offset: Number of results to skip

        Returns:
            List of lab member models

        Example:
            >>> phd_students = LabMemberManager.list_members(db, role="PhD")
            >>> all_members = LabMemberManager.list_members(db)
        """
        query = db.query(LabMemberModel)

        if role:
            query = query.filter(LabMemberModel.role == role)

        return query.offset(offset).limit(limit).all()

    @staticmethod
    def assign_to_project(db: Session, user_id: str, project_id: str) -> bool:
        """
        Assign a lab member to a project.

        Args:
            db: Database session
            user_id: User identifier
            project_id: Project identifier

        Returns:
            True if assigned, False if member not found

        Example:
            >>> success = LabMemberManager.assign_to_project(
            ...     db, "tbatley001", "proj_blackleg_2024"
            ... )
        """
        db_member = LabMemberManager.get_member(db, user_id)
        if not db_member:
            return False

        # Add project_id if not already present
        if project_id not in db_member.project_ids:
            project_ids = db_member.project_ids.copy()
            project_ids.append(project_id)
            db_member.project_ids = project_ids
            db_member.updated_at = datetime.utcnow()
            db.commit()

        return True

    @staticmethod
    def remove_from_project(db: Session, user_id: str, project_id: str) -> bool:
        """
        Remove a lab member from a project.

        Args:
            db: Database session
            user_id: User identifier
            project_id: Project identifier

        Returns:
            True if removed, False if member not found

        Example:
            >>> success = LabMemberManager.remove_from_project(
            ...     db, "tbatley001", "proj_blackleg_2024"
            ... )
        """
        db_member = LabMemberManager.get_member(db, user_id)
        if not db_member:
            return False

        # Remove project_id if present
        if project_id in db_member.project_ids:
            project_ids = db_member.project_ids.copy()
            project_ids.remove(project_id)
            db_member.project_ids = project_ids
            db_member.updated_at = datetime.utcnow()
            db.commit()

        return True

    @staticmethod
    def check_permission(db: Session, user_id: str, permission: str) -> bool:
        """
        Check if a lab member has a specific permission.

        Args:
            db: Database session
            user_id: User identifier
            permission: Permission string to check

        Returns:
            True if member has permission, False otherwise

        Example:
            >>> can_write = LabMemberManager.check_permission(
            ...     db, "tbatley001", "write_experiments"
            ... )
        """
        db_member = LabMemberManager.get_member(db, user_id)
        if not db_member:
            return False

        return permission in db_member.permissions
