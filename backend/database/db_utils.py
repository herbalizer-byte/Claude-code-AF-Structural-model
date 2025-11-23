"""Database utilities for WENDI backend."""

import os
import psycopg2
from psycopg2.extras import RealDictCursor
from contextlib import contextmanager
from typing import Optional, Dict, Any, List


class DatabaseConnection:
    """Manages PostgreSQL database connections."""

    def __init__(self):
        self.connection_params = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': os.getenv('DB_PORT', '5432'),
            'database': os.getenv('DB_NAME', 'wendi'),
            'user': os.getenv('DB_USER', 'postgres'),
            'password': os.getenv('DB_PASSWORD', ''),
        }

    @contextmanager
    def get_connection(self):
        """Context manager for database connections."""
        conn = None
        try:
            conn = psycopg2.connect(**self.connection_params)
            yield conn
            conn.commit()
        except Exception as e:
            if conn:
                conn.rollback()
            raise e
        finally:
            if conn:
                conn.close()

    def execute_query(self, query: str, params: Optional[tuple] = None, fetch: bool = True) -> Optional[List[Dict[str, Any]]]:
        """Execute a query and optionally fetch results."""
        with self.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(query, params)
                if fetch:
                    return [dict(row) for row in cursor.fetchall()]
                return None

    def execute_many(self, query: str, params_list: List[tuple]) -> None:
        """Execute a query multiple times with different parameters."""
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.executemany(query, params_list)

    def init_audit_tables(self):
        """Initialize audit-related database tables."""
        schema = """
        CREATE TABLE IF NOT EXISTS audit_events (
            id SERIAL PRIMARY KEY,
            event_type VARCHAR(255) NOT NULL,
            timestamp TIMESTAMP NOT NULL DEFAULT NOW(),
            actor VARCHAR(255) NOT NULL,
            payload JSONB NOT NULL,
            content_hash VARCHAR(64) NOT NULL UNIQUE,
            merkle_root_id INTEGER,
            merkle_proof JSONB,
            created_at TIMESTAMP DEFAULT NOW()
        );

        CREATE INDEX IF NOT EXISTS idx_audit_events_content_hash ON audit_events(content_hash);
        CREATE INDEX IF NOT EXISTS idx_audit_events_event_type ON audit_events(event_type);
        CREATE INDEX IF NOT EXISTS idx_audit_events_timestamp ON audit_events(timestamp);

        CREATE TABLE IF NOT EXISTS merkle_roots (
            id SERIAL PRIMARY KEY,
            merkle_root VARCHAR(64) NOT NULL UNIQUE,
            block_number BIGINT,
            transaction_hash VARCHAR(66),
            event_count INTEGER NOT NULL,
            anchored_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT NOW()
        );

        CREATE INDEX IF NOT EXISTS idx_merkle_roots_merkle_root ON merkle_roots(merkle_root);
        CREATE INDEX IF NOT EXISTS idx_merkle_roots_transaction_hash ON merkle_roots(transaction_hash);

        CREATE TABLE IF NOT EXISTS audit_queue (
            id SERIAL PRIMARY KEY,
            event_id INTEGER NOT NULL REFERENCES audit_events(id),
            queued_at TIMESTAMP DEFAULT NOW(),
            processed_at TIMESTAMP,
            status VARCHAR(50) DEFAULT 'pending'
        );

        CREATE INDEX IF NOT EXISTS idx_audit_queue_status ON audit_queue(status);
        """

        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(schema)


# Global database instance
db = DatabaseConnection()
