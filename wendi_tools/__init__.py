"""
WENDI Tools
===========

Utilities and tools for the WENDI platform.

This package contains:
- synthetic_user_generator: Generate realistic test users for WENDI platform testing
"""

from .synthetic_user_generator import (
    WENDISyntheticUserGenerator,
    SessionDataGenerator,
    SyntheticUser,
    ADHDProfile,
    ResearchProfile,
    UsagePattern,
    FinancialProfile,
    ADHDType,
    WorkPattern,
    CareerStage,
    FinancialStyle,
    export_to_json,
    export_to_csv,
    generate_sql_inserts,
)

__all__ = [
    "WENDISyntheticUserGenerator",
    "SessionDataGenerator",
    "SyntheticUser",
    "ADHDProfile",
    "ResearchProfile",
    "UsagePattern",
    "FinancialProfile",
    "ADHDType",
    "WorkPattern",
    "CareerStage",
    "FinancialStyle",
    "export_to_json",
    "export_to_csv",
    "generate_sql_inserts",
]
