"""Audit logging system with blockchain anchoring."""

import json
import hashlib
from datetime import datetime
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
import threading
import time

from backend.database.db_utils import db
from backend.blockchain.merkle_tree import MerkleTree, compute_content_hash
from backend.blockchain.blockchain_connector import blockchain


@dataclass
class AuditEvent:
    """
    Standard audit event structure.

    Attributes:
        event_type: Type of event (e.g., 'human_task_approval', 'ai_routing')
        timestamp: ISO format timestamp
        actor: User ID or system ID that triggered the event
        payload: Dictionary containing event-specific data
        content_hash: SHA-256 hash of the payload
    """
    event_type: str
    timestamp: str
    actor: str
    payload: Dict[str, Any]
    content_hash: str
    id: Optional[int] = None

    @classmethod
    def create(cls, event_type: str, actor: str, payload: Dict[str, Any]) -> 'AuditEvent':
        """
        Create a new audit event.

        Args:
            event_type: Type of event
            actor: User or system identifier
            payload: Event data (will be converted to JSON for hashing)

        Returns:
            New AuditEvent instance
        """
        timestamp = datetime.utcnow().isoformat()

        # Compute content hash from payload
        payload_json = json.dumps(payload, sort_keys=True, ensure_ascii=False)
        content_hash = compute_content_hash(payload_json)

        return cls(
            event_type=event_type,
            timestamp=timestamp,
            actor=actor,
            payload=payload,
            content_hash=content_hash
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


class AuditLogger:
    """
    Main audit logging system.

    Provides:
    - Simple API for logging audit events
    - Automatic batching of events
    - Background anchoring to blockchain
    - Local storage in PostgreSQL
    """

    def __init__(self, batch_size: int = 100, batch_interval: int = 300):
        """
        Initialize audit logger.

        Args:
            batch_size: Number of events before triggering a batch
            batch_interval: Seconds between automatic batches
        """
        self.batch_size = batch_size
        self.batch_interval = batch_interval
        self.offline_mode = False

        # Initialize database tables
        try:
            db.init_audit_tables()
        except Exception as e:
            print(f"Warning: Could not initialize audit tables: {e}")

        # Background worker state
        self._worker_thread = None
        self._worker_running = False
        self._lock = threading.Lock()

    def log_event(
        self,
        event_type: str,
        actor: str,
        payload: Dict[str, Any]
    ) -> Optional[int]:
        """
        Log an audit event.

        This is the main API that other modules should use.
        It's designed to be fast and non-blocking.

        Args:
            event_type: Type of event (e.g., 'human_task_approval')
            actor: User ID or system ID
            payload: Event-specific data (do NOT include secrets)

        Returns:
            Event ID from database, or None if failed
        """
        # Create event
        event = AuditEvent.create(event_type, actor, payload)

        try:
            # Store in database
            query = """
                INSERT INTO audit_events (event_type, timestamp, actor, payload, content_hash)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
            """
            params = (
                event.event_type,
                event.timestamp,
                event.actor,
                json.dumps(event.payload),
                event.content_hash
            )

            result = db.execute_query(query, params, fetch=True)

            if result:
                event_id = result[0]['id']

                # Add to queue for batching
                queue_query = """
                    INSERT INTO audit_queue (event_id, status)
                    VALUES (%s, 'pending')
                """
                db.execute_query(queue_query, (event_id,), fetch=False)

                # Check if we should trigger a batch
                self._check_batch_trigger()

                return event_id

        except Exception as e:
            print(f"Error logging audit event: {e}")
            return None

    def log_human_task_approval(self, task_id: str, user_id: str, decision: str, metadata: Dict[str, Any] = None) -> Optional[int]:
        """Log a human task approval or denial."""
        payload = {
            'task_id': task_id,
            'decision': decision,
            'metadata': metadata or {}
        }
        return self.log_event('human_task_approval', user_id, payload)

    def log_ai_routing(self, request_id: str, model: str, reason: str, metadata: Dict[str, Any] = None) -> Optional[int]:
        """Log an AI routing decision."""
        payload = {
            'request_id': request_id,
            'model': model,
            'reason': reason,
            'metadata': metadata or {}
        }
        return self.log_event('ai_routing', 'system', payload)

    def log_version_stack_operation(self, operation: str, version_id: str, user_id: str, metadata: Dict[str, Any] = None) -> Optional[int]:
        """Log a version stack operation."""
        payload = {
            'operation': operation,
            'version_id': version_id,
            'metadata': metadata or {}
        }
        return self.log_event('version_stack_operation', user_id, payload)

    def _check_batch_trigger(self):
        """Check if we should trigger a batch based on queue size."""
        try:
            query = "SELECT COUNT(*) as count FROM audit_queue WHERE status = 'pending'"
            result = db.execute_query(query, fetch=True)

            if result and result[0]['count'] >= self.batch_size:
                self.process_batch()

        except Exception as e:
            print(f"Error checking batch trigger: {e}")

    def process_batch(self, max_events: Optional[int] = None) -> Optional[Dict[str, Any]]:
        """
        Process a batch of events: create Merkle tree and anchor on-chain.

        Args:
            max_events: Maximum number of events to include (defaults to batch_size)

        Returns:
            Dictionary with batch details or None if no events to process:
            {
                'merkle_root': '0x...',
                'event_count': 100,
                'transaction_hash': '0x...',
                'block_number': 12345
            }
        """
        with self._lock:
            try:
                if max_events is None:
                    max_events = self.batch_size

                # Get pending events from queue
                query = """
                    SELECT aq.id as queue_id, ae.id as event_id, ae.content_hash
                    FROM audit_queue aq
                    JOIN audit_events ae ON aq.event_id = ae.id
                    WHERE aq.status = 'pending'
                    ORDER BY aq.queued_at ASC
                    LIMIT %s
                """
                events = db.execute_query(query, (max_events,), fetch=True)

                if not events:
                    return None

                # Extract content hashes
                content_hashes = [event['content_hash'] for event in events]
                event_ids = [event['event_id'] for event in events]
                queue_ids = [event['queue_id'] for event in events]

                # Build Merkle tree
                merkle_tree = MerkleTree(content_hashes)
                merkle_root = merkle_tree.get_root()

                # Anchor on blockchain (if not in offline mode)
                tx_result = None
                if not self.offline_mode and blockchain.is_connected():
                    tx_result = blockchain.anchor_merkle_root(
                        merkle_root,
                        len(content_hashes)
                    )

                # Store Merkle root
                root_query = """
                    INSERT INTO merkle_roots (merkle_root, event_count, block_number, transaction_hash, anchored_at)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING id
                """
                root_params = (
                    merkle_root,
                    len(content_hashes),
                    tx_result['block_number'] if tx_result else None,
                    tx_result['transaction_hash'] if tx_result else None,
                    datetime.utcnow() if tx_result else None
                )
                root_result = db.execute_query(root_query, root_params, fetch=True)
                merkle_root_id = root_result[0]['id']

                # Update events with Merkle proofs
                for i, event_id in enumerate(event_ids):
                    content_hash = content_hashes[i]
                    proof = merkle_tree.get_proof(content_hash)

                    update_query = """
                        UPDATE audit_events
                        SET merkle_root_id = %s, merkle_proof = %s
                        WHERE id = %s
                    """
                    db.execute_query(
                        update_query,
                        (merkle_root_id, json.dumps(proof), event_id),
                        fetch=False
                    )

                # Mark queue items as processed
                for queue_id in queue_ids:
                    queue_update = """
                        UPDATE audit_queue
                        SET status = 'processed', processed_at = %s
                        WHERE id = %s
                    """
                    db.execute_query(
                        queue_update,
                        (datetime.utcnow(), queue_id),
                        fetch=False
                    )

                return {
                    'merkle_root': merkle_root,
                    'merkle_root_id': merkle_root_id,
                    'event_count': len(content_hashes),
                    'transaction_hash': tx_result['transaction_hash'] if tx_result else None,
                    'block_number': tx_result['block_number'] if tx_result else None
                }

            except Exception as e:
                print(f"Error processing batch: {e}")
                return None

    def start_background_worker(self):
        """Start background worker for periodic batch processing."""
        if self._worker_running:
            return

        self._worker_running = True
        self._worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker_thread.start()

    def stop_background_worker(self):
        """Stop background worker."""
        self._worker_running = False
        if self._worker_thread:
            self._worker_thread.join(timeout=5)

    def _worker_loop(self):
        """Background worker loop for periodic batching."""
        while self._worker_running:
            time.sleep(self.batch_interval)

            if self._worker_running:
                try:
                    self.process_batch()
                except Exception as e:
                    print(f"Error in worker loop: {e}")

    def get_event_by_id(self, event_id: int) -> Optional[AuditEvent]:
        """
        Retrieve an audit event by ID.

        Args:
            event_id: Event ID

        Returns:
            AuditEvent or None
        """
        try:
            query = """
                SELECT id, event_type, timestamp, actor, payload, content_hash
                FROM audit_events
                WHERE id = %s
            """
            result = db.execute_query(query, (event_id,), fetch=True)

            if result:
                row = result[0]
                return AuditEvent(
                    id=row['id'],
                    event_type=row['event_type'],
                    timestamp=row['timestamp'],
                    actor=row['actor'],
                    payload=row['payload'],
                    content_hash=row['content_hash']
                )

        except Exception as e:
            print(f"Error retrieving event: {e}")
            return None

    def get_events_by_type(self, event_type: str, limit: int = 100) -> List[AuditEvent]:
        """
        Get events by type.

        Args:
            event_type: Event type to filter by
            limit: Maximum number of events to return

        Returns:
            List of AuditEvent objects
        """
        try:
            query = """
                SELECT id, event_type, timestamp, actor, payload, content_hash
                FROM audit_events
                WHERE event_type = %s
                ORDER BY timestamp DESC
                LIMIT %s
            """
            results = db.execute_query(query, (event_type, limit), fetch=True)

            return [
                AuditEvent(
                    id=row['id'],
                    event_type=row['event_type'],
                    timestamp=row['timestamp'],
                    actor=row['actor'],
                    payload=row['payload'],
                    content_hash=row['content_hash']
                )
                for row in results
            ]

        except Exception as e:
            print(f"Error retrieving events: {e}")
            return []


# Global audit logger instance
audit_logger = AuditLogger()
