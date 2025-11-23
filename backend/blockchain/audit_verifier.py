"""Audit record verification using Merkle proofs and blockchain."""

import json
from typing import Dict, Any, Optional
from datetime import datetime

from backend.database.db_utils import db
from backend.blockchain.merkle_tree import MerkleTree
from backend.blockchain.blockchain_connector import blockchain


class AuditVerifier:
    """
    Verifies audit records using Merkle proofs and blockchain anchoring.

    Provides:
    - Verification of individual audit events
    - Cross-checking Merkle roots with blockchain
    - Detailed verification reports
    """

    def verify_audit_record(self, record_id: int) -> bool:
        """
        Verify an audit record by ID.

        Args:
            record_id: Audit event ID

        Returns:
            True if verification passes, False otherwise
        """
        report = self.get_verification_report(record_id)
        return report is not None and report['verified']

    def get_verification_report(self, record_id: int) -> Optional[Dict[str, Any]]:
        """
        Get a detailed verification report for an audit record.

        Args:
            record_id: Audit event ID

        Returns:
            Dictionary with verification details:
            {
                'record_id': 123,
                'event_type': 'human_task_approval',
                'content_hash': '0x...',
                'merkle_root': '0x...',
                'merkle_proof_valid': True,
                'blockchain_verified': True,
                'transaction_hash': '0x...',
                'block_number': 12345,
                'verified': True,
                'verification_time': '2025-01-15T10:30:00',
                'errors': []
            }
            Returns None if record not found
        """
        errors = []
        merkle_proof_valid = False
        blockchain_verified = False

        try:
            # Get audit event with Merkle proof
            query = """
                SELECT
                    ae.id,
                    ae.event_type,
                    ae.timestamp,
                    ae.actor,
                    ae.payload,
                    ae.content_hash,
                    ae.merkle_proof,
                    ae.merkle_root_id,
                    mr.merkle_root,
                    mr.transaction_hash,
                    mr.block_number,
                    mr.anchored_at
                FROM audit_events ae
                LEFT JOIN merkle_roots mr ON ae.merkle_root_id = mr.id
                WHERE ae.id = %s
            """

            result = db.execute_query(query, (record_id,), fetch=True)

            if not result:
                return None

            record = result[0]

            # Check if event has been batched yet
            if not record['merkle_root_id']:
                return {
                    'record_id': record_id,
                    'event_type': record['event_type'],
                    'content_hash': record['content_hash'],
                    'merkle_root': None,
                    'merkle_proof_valid': None,
                    'blockchain_verified': None,
                    'transaction_hash': None,
                    'block_number': None,
                    'verified': False,
                    'verification_time': datetime.utcnow().isoformat(),
                    'errors': ['Event not yet batched and anchored']
                }

            # Verify Merkle proof
            try:
                merkle_proof = record['merkle_proof']
                if isinstance(merkle_proof, str):
                    merkle_proof = json.loads(merkle_proof)

                merkle_proof_valid = MerkleTree.verify_proof(
                    leaf_hash=record['content_hash'],
                    proof=merkle_proof,
                    root=record['merkle_root']
                )

                if not merkle_proof_valid:
                    errors.append('Merkle proof verification failed')

            except Exception as e:
                errors.append(f'Error verifying Merkle proof: {str(e)}')
                merkle_proof_valid = False

            # Verify on blockchain (if transaction hash available)
            if record['transaction_hash']:
                try:
                    if blockchain.is_connected():
                        blockchain_verified = blockchain.verify_merkle_root_on_chain(
                            merkle_root=record['merkle_root'],
                            transaction_hash=record['transaction_hash']
                        )

                        if not blockchain_verified:
                            errors.append('Merkle root not found on blockchain')
                    else:
                        errors.append('Blockchain not connected - cannot verify on-chain')
                        blockchain_verified = None

                except Exception as e:
                    errors.append(f'Error verifying on blockchain: {str(e)}')
                    blockchain_verified = False
            else:
                errors.append('No transaction hash - event not anchored on-chain')
                blockchain_verified = None

            # Overall verification status
            verified = (
                merkle_proof_valid and
                (blockchain_verified is True or blockchain_verified is None)
            )

            return {
                'record_id': record_id,
                'event_type': record['event_type'],
                'timestamp': record['timestamp'],
                'actor': record['actor'],
                'content_hash': record['content_hash'],
                'merkle_root': record['merkle_root'],
                'merkle_proof_valid': merkle_proof_valid,
                'blockchain_verified': blockchain_verified,
                'transaction_hash': record['transaction_hash'],
                'block_number': record['block_number'],
                'anchored_at': record['anchored_at'],
                'verified': verified,
                'verification_time': datetime.utcnow().isoformat(),
                'errors': errors
            }

        except Exception as e:
            return {
                'record_id': record_id,
                'verified': False,
                'verification_time': datetime.utcnow().isoformat(),
                'errors': [f'Verification error: {str(e)}']
            }

    def verify_batch(self, merkle_root_id: int) -> Dict[str, Any]:
        """
        Verify all events in a batch.

        Args:
            merkle_root_id: Merkle root ID

        Returns:
            Dictionary with batch verification details:
            {
                'merkle_root_id': 1,
                'merkle_root': '0x...',
                'event_count': 100,
                'verified_count': 100,
                'failed_count': 0,
                'blockchain_verified': True,
                'transaction_hash': '0x...',
                'block_number': 12345
            }
        """
        try:
            # Get batch details
            root_query = """
                SELECT merkle_root, transaction_hash, block_number, event_count
                FROM merkle_roots
                WHERE id = %s
            """
            root_result = db.execute_query(root_query, (merkle_root_id,), fetch=True)

            if not root_result:
                return {
                    'merkle_root_id': merkle_root_id,
                    'error': 'Merkle root not found'
                }

            root_info = root_result[0]

            # Get all events in this batch
            events_query = """
                SELECT id, content_hash, merkle_proof
                FROM audit_events
                WHERE merkle_root_id = %s
            """
            events = db.execute_query(events_query, (merkle_root_id,), fetch=True)

            verified_count = 0
            failed_count = 0

            for event in events:
                try:
                    merkle_proof = event['merkle_proof']
                    if isinstance(merkle_proof, str):
                        merkle_proof = json.loads(merkle_proof)

                    is_valid = MerkleTree.verify_proof(
                        leaf_hash=event['content_hash'],
                        proof=merkle_proof,
                        root=root_info['merkle_root']
                    )

                    if is_valid:
                        verified_count += 1
                    else:
                        failed_count += 1

                except Exception:
                    failed_count += 1

            # Verify on blockchain
            blockchain_verified = False
            if root_info['transaction_hash'] and blockchain.is_connected():
                blockchain_verified = blockchain.verify_merkle_root_on_chain(
                    merkle_root=root_info['merkle_root'],
                    transaction_hash=root_info['transaction_hash']
                )

            return {
                'merkle_root_id': merkle_root_id,
                'merkle_root': root_info['merkle_root'],
                'event_count': len(events),
                'verified_count': verified_count,
                'failed_count': failed_count,
                'blockchain_verified': blockchain_verified,
                'transaction_hash': root_info['transaction_hash'],
                'block_number': root_info['block_number']
            }

        except Exception as e:
            return {
                'merkle_root_id': merkle_root_id,
                'error': str(e)
            }

    def get_audit_trail(self, event_id: int) -> Dict[str, Any]:
        """
        Get complete audit trail for an event.

        Args:
            event_id: Event ID

        Returns:
            Complete audit information including event details and verification
        """
        verification = self.get_verification_report(event_id)

        if not verification:
            return {'error': 'Event not found'}

        # Get event details
        event_query = """
            SELECT event_type, timestamp, actor, payload, content_hash
            FROM audit_events
            WHERE id = %s
        """
        event_result = db.execute_query(event_query, (event_id,), fetch=True)

        if event_result:
            event = event_result[0]
            return {
                'event': {
                    'id': event_id,
                    'type': event['event_type'],
                    'timestamp': event['timestamp'],
                    'actor': event['actor'],
                    'payload': event['payload'],
                    'content_hash': event['content_hash']
                },
                'verification': verification
            }

        return verification


# Global verifier instance
audit_verifier = AuditVerifier()
