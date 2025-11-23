#!/usr/bin/env python3
"""
Quick start script for Research Network API.

This script initializes the database and starts the FastAPI server.
"""

import sys
import os

# Add backend directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from research_network.database import init_db
from research_network.api import app
import uvicorn


def main():
    """Initialize database and start API server."""
    print("Initializing Research Network database...")
    init_db()
    print("Database initialized successfully!")

    print("\nStarting Research Network API server...")
    print("API Documentation will be available at:")
    print("  - Swagger UI: http://localhost:8000/docs")
    print("  - ReDoc: http://localhost:8000/redoc")
    print("\nPress Ctrl+C to stop the server\n")

    uvicorn.run(app, host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()
