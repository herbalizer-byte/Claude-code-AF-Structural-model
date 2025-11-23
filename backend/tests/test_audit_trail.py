"""Comprehensive tests for audit trail system."""

import pytest
import json
import hashlib
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from backend.blockchain.merkle_tree import MerkleTree, compute_content_hash
from backend.blockchain.audit_logger import AuditEvent, AuditLogger
from backend.blockchain.audit_verifier import AuditVerifier


class TestMerkleTree:
    """Test Merkle tree implementation."""

    def test_single_element_tree(self):
        """Test Merkle tree with a single element."""
        leaves = ['a' * 64]  # Single hash
        tree = MerkleTree(leaves)

        assert tree.get_root() == leaves[0]
        assert tree.get_leaf_count() == 1

    def test_two_element_tree(self):
        """Test Merkle tree with two elements."""
        leaves = ['a' * 64, 'b' * 64]
        tree = MerkleTree(leaves)

        # Root should be hash of concatenated leaves
        expected_root = hashlib.sha256((leaves[0] + leaves[1]).encode()).hexdigest()
        assert tree.get_root() == expected_root

    def test_odd_number_of_leaves(self):
        """Test Merkle tree with odd number of leaves."""
        leaves = ['a' * 64, 'b' * 64, 'c' * 64]
        tree = MerkleTree(leaves)

        # Should handle odd number by duplicating last element
        assert tree.get_root() is not None
        assert tree.get_leaf_count() == 3

    def test_proof_generation_and_verification(self):
        """Test generating and verifying Merkle proofs."""
        leaves = ['a' * 64, 'b' * 64, 'c' * 64, 'd' * 64]
        tree = MerkleTree(leaves)
        root = tree.get_root()

        # Test proof for each leaf
        for leaf in leaves:
            proof = tree.get_proof(leaf)
            assert proof is not None
            assert isinstance(proof, list)

            # Verify the proof
            is_valid = MerkleTree.verify_proof(leaf, proof, root)
            assert is_valid, f"Proof verification failed for leaf {leaf}"

    def test_proof_for_nonexistent_leaf(self):
        """Test that proof generation returns None for nonexistent leaf."""
        leaves = ['a' * 64, 'b' * 64, 'c' * 64]
        tree = MerkleTree(leaves)

        proof = tree.get_proof('z' * 64)
        assert proof is None

    def test_invalid_proof_detection(self):
        """Test that invalid proofs are detected."""
        leaves = ['a' * 64, 'b' * 64, 'c' * 64, 'd' * 64]
        tree = MerkleTree(leaves)
        root = tree.get_root()

        # Get valid proof for first leaf
        proof = tree.get_proof(leaves[0])

        # Tamper with the proof
        tampered_proof = proof.copy()
        tampered_proof[0]['hash'] = 'z' * 64

        # Verification should fail
        is_valid = MerkleTree.verify_proof(leaves[0], tampered_proof, root)
        assert not is_valid

    def test_wrong_root_detection(self):
        """Test that verification fails with wrong root."""
        leaves = ['a' * 64, 'b' * 64, 'c' * 64]
        tree = MerkleTree(leaves)

        proof = tree.get_proof(leaves[0])
        wrong_root = 'z' * 64

        is_valid = MerkleTree.verify_proof(leaves[0], proof, wrong_root)
        assert not is_valid

    def test_large_tree(self):
        """Test Merkle tree with many elements."""
        # Create 100 different hashes
        leaves = [hashlib.sha256(str(i).encode()).hexdigest() for i in range(100)]
        tree = MerkleTree(leaves)

        root = tree.get_root()
        assert root is not None

        # Verify random samples
        for i in [0, 25, 50, 75, 99]:
            proof = tree.get_proof(leaves[i])
            assert proof is not None
            assert MerkleTree.verify_proof(leaves[i], proof, root)

    def test_empty_leaves_raises_error(self):
        """Test that empty leaves list raises ValueError."""
        with pytest.raises(ValueError, match="empty"):
            MerkleTree([])

    def test_compute_content_hash(self):
        """Test content hash computation."""
        data = "test data"
        hash1 = compute_content_hash(data)
        hash2 = compute_content_hash(data)

        # Same data should produce same hash
        assert hash1 == hash2

        # Different data should produce different hash
        hash3 = compute_content_hash("different data")
        assert hash1 != hash3

        # Should be valid hex string of correct length (SHA-256 = 64 chars)
        assert len(hash1) == 64
        assert all(c in '0123456789abcdef' for c in hash1)


class TestAuditEvent:
    """Test audit event creation and structure."""

    def test_create_audit_event(self):
        """Test creating an audit event."""
        event = AuditEvent.create(
            event_type='test_event',
            actor='user123',
            payload={'key': 'value', 'number': 42}
        )

        assert event.event_type == 'test_event'
        assert event.actor == 'user123'
        assert event.payload == {'key': 'value', 'number': 42}
        assert event.timestamp is not None
        assert event.content_hash is not None
        assert len(event.content_hash) == 64

    def test_event_hash_consistency(self):
        """Test that same payload produces same hash."""
        payload = {'key': 'value', 'number': 42}

        event1 = AuditEvent.create('test', 'user1', payload)
        event2 = AuditEvent.create('test', 'user2', payload.copy())

        # Same payload should produce same hash
        assert event1.content_hash == event2.content_hash

    def test_event_hash_uniqueness(self):
        """Test that different payloads produce different hashes."""
        event1 = AuditEvent.create('test', 'user1', {'key': 'value1'})
        event2 = AuditEvent.create('test', 'user1', {'key': 'value2'})

        assert event1.content_hash != event2.content_hash

    def test_event_to_dict(self):
        """Test converting event to dictionary."""
        event = AuditEvent.create(
            event_type='test_event',
            actor='user123',
            payload={'key': 'value'}
        )

        event_dict = event.to_dict()

        assert isinstance(event_dict, dict)
        assert event_dict['event_type'] == 'test_event'
        assert event_dict['actor'] == 'user123'
        assert event_dict['payload'] == {'key': 'value'}
        assert 'content_hash' in event_dict
        assert 'timestamp' in event_dict


class TestAuditLogger:
    """Test audit logger with mocked database."""

    @patch('backend.blockchain.audit_logger.db')
    def test_log_event(self, mock_db):
        """Test logging an audit event."""
        # Mock database responses
        mock_db.execute_query.side_effect = [
            [{'id': 1}],  # INSERT INTO audit_events
            None,  # INSERT INTO audit_queue
        ]

        logger = AuditLogger()
        event_id = logger.log_event(
            event_type='test_event',
            actor='user123',
            payload={'test': 'data'}
        )

        assert event_id == 1
        assert mock_db.execute_query.call_count >= 2

    @patch('backend.blockchain.audit_logger.db')
    def test_log_human_task_approval(self, mock_db):
        """Test logging a human task approval."""
        mock_db.execute_query.side_effect = [
            [{'id': 1}],
            None,
        ]

        logger = AuditLogger()
        event_id = logger.log_human_task_approval(
            task_id='task123',
            user_id='user456',
            decision='approved',
            metadata={'comment': 'Looks good'}
        )

        assert event_id == 1

    @patch('backend.blockchain.audit_logger.db')
    def test_log_ai_routing(self, mock_db):
        """Test logging an AI routing decision."""
        mock_db.execute_query.side_effect = [
            [{'id': 2}],
            None,
        ]

        logger = AuditLogger()
        event_id = logger.log_ai_routing(
            request_id='req789',
            model='claude',
            reason='complex_reasoning_required'
        )

        assert event_id == 2

    @patch('backend.blockchain.audit_logger.db')
    @patch('backend.blockchain.audit_logger.blockchain')
    def test_process_batch(self, mock_blockchain, mock_db):
        """Test batch processing with mocked blockchain."""
        # Mock pending events
        mock_db.execute_query.side_effect = [
            # Get pending events
            [
                {'queue_id': 1, 'event_id': 1, 'content_hash': 'a' * 64},
                {'queue_id': 2, 'event_id': 2, 'content_hash': 'b' * 64},
                {'queue_id': 3, 'event_id': 3, 'content_hash': 'c' * 64},
            ],
            # Insert merkle root
            [{'id': 1}],
            # Update events (called 3 times)
            None, None, None,
            # Update queue (called 3 times)
            None, None, None,
        ]

        # Mock blockchain anchoring
        mock_blockchain.is_connected.return_value = True
        mock_blockchain.anchor_merkle_root.return_value = {
            'transaction_hash': '0x123abc',
            'block_number': 12345,
            'status': 1,
            'gas_used': 50000
        }

        logger = AuditLogger()
        result = logger.process_batch(max_events=3)

        assert result is not None
        assert 'merkle_root' in result
        assert result['event_count'] == 3
        assert result['transaction_hash'] == '0x123abc'
        assert result['block_number'] == 12345

        # Verify blockchain was called
        mock_blockchain.anchor_merkle_root.assert_called_once()

    @patch('backend.blockchain.audit_logger.db')
    @patch('backend.blockchain.audit_logger.blockchain')
    def test_process_batch_offline_mode(self, mock_blockchain, mock_db):
        """Test batch processing in offline mode."""
        mock_db.execute_query.side_effect = [
            [{'queue_id': 1, 'event_id': 1, 'content_hash': 'a' * 64}],
            [{'id': 1}],
            None, None,
        ]

        logger = AuditLogger()
        logger.offline_mode = True

        result = logger.process_batch(max_events=1)

        assert result is not None
        assert result['transaction_hash'] is None
        assert result['block_number'] is None

        # Blockchain should not be called in offline mode
        mock_blockchain.anchor_merkle_root.assert_not_called()


class TestAuditVerifier:
    """Test audit verification."""

    @patch('backend.blockchain.audit_verifier.db')
    def test_verify_unanchored_event(self, mock_db):
        """Test verification of event not yet anchored."""
        mock_db.execute_query.return_value = [{
            'id': 1,
            'event_type': 'test_event',
            'timestamp': datetime.utcnow().isoformat(),
            'actor': 'user123',
            'payload': {},
            'content_hash': 'a' * 64,
            'merkle_proof': None,
            'merkle_root_id': None,
            'merkle_root': None,
            'transaction_hash': None,
            'block_number': None,
            'anchored_at': None
        }]

        verifier = AuditVerifier()
        report = verifier.get_verification_report(1)

        assert report is not None
        assert not report['verified']
        assert 'not yet batched' in report['errors'][0].lower()

    @patch('backend.blockchain.audit_verifier.db')
    def test_verify_anchored_event(self, mock_db):
        """Test verification of anchored event."""
        # Create a simple Merkle tree for testing
        leaves = ['a' * 64, 'b' * 64, 'c' * 64]
        tree = MerkleTree(leaves)
        proof = tree.get_proof(leaves[0])

        mock_db.execute_query.return_value = [{
            'id': 1,
            'event_type': 'test_event',
            'timestamp': datetime.utcnow().isoformat(),
            'actor': 'user123',
            'payload': {},
            'content_hash': leaves[0],
            'merkle_proof': json.dumps(proof),
            'merkle_root_id': 1,
            'merkle_root': tree.get_root(),
            'transaction_hash': None,
            'block_number': None,
            'anchored_at': None
        }]

        verifier = AuditVerifier()
        report = verifier.get_verification_report(1)

        assert report is not None
        assert report['merkle_proof_valid'] is True

    @patch('backend.blockchain.audit_verifier.db')
    @patch('backend.blockchain.audit_verifier.blockchain')
    def test_verify_with_blockchain(self, mock_blockchain, mock_db):
        """Test verification including blockchain check."""
        leaves = ['a' * 64, 'b' * 64]
        tree = MerkleTree(leaves)
        proof = tree.get_proof(leaves[0])

        mock_db.execute_query.return_value = [{
            'id': 1,
            'event_type': 'test_event',
            'timestamp': datetime.utcnow().isoformat(),
            'actor': 'user123',
            'payload': {},
            'content_hash': leaves[0],
            'merkle_proof': json.dumps(proof),
            'merkle_root_id': 1,
            'merkle_root': tree.get_root(),
            'transaction_hash': '0x123abc',
            'block_number': 12345,
            'anchored_at': datetime.utcnow().isoformat()
        }]

        mock_blockchain.is_connected.return_value = True
        mock_blockchain.verify_merkle_root_on_chain.return_value = True

        verifier = AuditVerifier()
        report = verifier.get_verification_report(1)

        assert report is not None
        assert report['merkle_proof_valid'] is True
        assert report['blockchain_verified'] is True
        assert report['verified'] is True

    @patch('backend.blockchain.audit_verifier.db')
    def test_verify_batch(self, mock_db):
        """Test batch verification."""
        leaves = ['a' * 64, 'b' * 64, 'c' * 64]
        tree = MerkleTree(leaves)

        # Mock batch info
        mock_db.execute_query.side_effect = [
            [{
                'merkle_root': tree.get_root(),
                'transaction_hash': '0x123',
                'block_number': 12345,
                'event_count': 3
            }],
            [
                {
                    'id': 1,
                    'content_hash': leaves[0],
                    'merkle_proof': json.dumps(tree.get_proof(leaves[0]))
                },
                {
                    'id': 2,
                    'content_hash': leaves[1],
                    'merkle_proof': json.dumps(tree.get_proof(leaves[1]))
                },
                {
                    'id': 3,
                    'content_hash': leaves[2],
                    'merkle_proof': json.dumps(tree.get_proof(leaves[2]))
                }
            ]
        ]

        verifier = AuditVerifier()
        result = verifier.verify_batch(1)

        assert result['merkle_root_id'] == 1
        assert result['event_count'] == 3
        assert result['verified_count'] == 3
        assert result['failed_count'] == 0


class TestIntegration:
    """Integration tests for the complete audit system."""

    @patch('backend.blockchain.audit_logger.db')
    @patch('backend.blockchain.audit_logger.blockchain')
    def test_complete_audit_flow(self, mock_blockchain, mock_db):
        """Test complete flow: log events -> batch -> verify."""
        # Setup mocks
        event_counter = [0]

        def mock_execute_query(query, params=None, fetch=True):
            if 'INSERT INTO audit_events' in query:
                event_counter[0] += 1
                return [{'id': event_counter[0]}]
            elif 'INSERT INTO audit_queue' in query:
                return None
            elif 'SELECT aq.id as queue_id' in query:
                # Return pending events
                return [
                    {'queue_id': i, 'event_id': i, 'content_hash': hashlib.sha256(str(i).encode()).hexdigest()}
                    for i in range(1, 4)
                ]
            elif 'INSERT INTO merkle_roots' in query:
                return [{'id': 1}]
            elif 'UPDATE' in query:
                return None
            return []

        mock_db.execute_query.side_effect = mock_execute_query
        mock_blockchain.is_connected.return_value = True
        mock_blockchain.anchor_merkle_root.return_value = {
            'transaction_hash': '0xabc123',
            'block_number': 12345,
            'status': 1,
            'gas_used': 50000
        }

        # Log some events
        logger = AuditLogger()

        event_id1 = logger.log_event('event1', 'user1', {'data': 'test1'})
        event_id2 = logger.log_event('event2', 'user2', {'data': 'test2'})
        event_id3 = logger.log_event('event3', 'user3', {'data': 'test3'})

        assert event_id1 == 1
        assert event_id2 == 2
        assert event_id3 == 3

        # Process batch
        batch_result = logger.process_batch(max_events=3)

        assert batch_result is not None
        assert batch_result['event_count'] == 3
        assert batch_result['transaction_hash'] == '0xabc123'

        # Verify the batch was anchored
        mock_blockchain.anchor_merkle_root.assert_called_once()


def test_module_imports():
    """Test that all modules can be imported."""
    from backend.blockchain import merkle_tree
    from backend.blockchain import audit_logger
    from backend.blockchain import audit_verifier
    from backend.blockchain import blockchain_connector

    assert merkle_tree is not None
    assert audit_logger is not None
    assert audit_verifier is not None
    assert blockchain_connector is not None


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
