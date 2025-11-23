# WENDI Blockchain Audit System

Enhanced audit logging system with full provenance tracking and blockchain verification for the WENDI platform.

## Features

- **Comprehensive Audit Logging**: Record critical system events with rich metadata
- **Merkle Tree Proofs**: Batch events into cryptographic Merkle trees for efficient verification
- **Blockchain Anchoring**: Anchor Merkle roots on Base Sepolia testnet for tamper-proof records
- **Cryptographic Verification**: Verify individual events or entire batches with inclusion proofs
- **Offline Support**: Queue events when blockchain is unavailable
- **Non-blocking**: Fast logging that doesn't block main request path

## Architecture

### Components

1. **audit_logger.py**: Main logging API with batching and anchoring
2. **merkle_tree.py**: Merkle tree implementation with proof generation and verification
3. **audit_verifier.py**: Verification utilities for audit records
4. **blockchain_connector.py**: Web3 integration for Base Sepolia
5. **db_utils.py**: PostgreSQL database utilities

### Database Schema

- `audit_events`: Stores individual audit events with metadata and hashes
- `merkle_roots`: Stores Merkle roots with blockchain transaction references
- `audit_queue`: Queues events for batching

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

Set the following environment variables:

```bash
# Database
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=wendi
export DB_USER=postgres
export DB_PASSWORD=your_password

# Blockchain
export BASE_SEPOLIA_RPC_URL=https://sepolia.base.org
export BLOCKCHAIN_PRIVATE_KEY=0x...
export AUDIT_CONTRACT_ADDRESS=0x...
```

## Usage

### Logging Audit Events

```python
from backend.blockchain import audit_logger

# Log a human task approval
event_id = audit_logger.log_human_task_approval(
    task_id='task_123',
    user_id='user_456',
    decision='approved',
    metadata={'comment': 'Looks good to me'}
)

# Log an AI routing decision
event_id = audit_logger.log_ai_routing(
    request_id='req_789',
    model='claude',
    reason='complex_reasoning_required',
    metadata={'complexity_score': 0.85}
)

# Log a version stack operation
event_id = audit_logger.log_version_stack_operation(
    operation='commit',
    version_id='v1.2.3',
    user_id='user_456',
    metadata={'changes': ['file1.py', 'file2.py']}
)

# Log any custom event
event_id = audit_logger.log_event(
    event_type='custom_event',
    actor='system',
    payload={'key': 'value'}
)
```

### Batching Events

Events are automatically batched when the queue reaches the configured size (default: 100 events) or interval (default: 300 seconds).

```python
# Manually trigger a batch
batch_result = audit_logger.process_batch()

# Result contains:
# {
#     'merkle_root': '0x...',
#     'event_count': 100,
#     'transaction_hash': '0x...',
#     'block_number': 12345
# }

# Start background worker for automatic batching
audit_logger.start_background_worker()
```

### Verifying Audit Records

```python
from backend.blockchain import audit_verifier

# Verify a single event
is_valid = audit_verifier.verify_audit_record(event_id)

# Get detailed verification report
report = audit_verifier.get_verification_report(event_id)

# Report contains:
# {
#     'record_id': 123,
#     'event_type': 'human_task_approval',
#     'content_hash': '0x...',
#     'merkle_root': '0x...',
#     'merkle_proof_valid': True,
#     'blockchain_verified': True,
#     'transaction_hash': '0x...',
#     'block_number': 12345,
#     'verified': True,
#     'verification_time': '2025-01-15T10:30:00',
#     'errors': []
# }

# Verify entire batch
batch_report = audit_verifier.verify_batch(merkle_root_id=1)

# Get complete audit trail
trail = audit_verifier.get_audit_trail(event_id)
```

### Merkle Tree Operations

```python
from backend.blockchain import MerkleTree, compute_content_hash

# Create Merkle tree from hashes
content_hashes = ['hash1', 'hash2', 'hash3', 'hash4']
tree = MerkleTree(content_hashes)

# Get root
root = tree.get_root()

# Generate proof for a hash
proof = tree.get_proof('hash2')

# Verify proof
is_valid = MerkleTree.verify_proof('hash2', proof, root)

# Compute content hash
hash_value = compute_content_hash('some data')
```

## Event Types

The system supports logging the following event types:

- `human_task_approval`: User approvals/denials of tasks
- `ai_routing`: AI model routing decisions (Claude vs GPT-5)
- `version_stack_operation`: Version control operations
- Custom event types as needed

## Testing

Run the comprehensive test suite:

```bash
python -m pytest backend/tests/test_audit_trail.py -v
```

Tests cover:
- Merkle tree construction and proof verification
- Audit event creation and hashing
- Batching and anchoring (with mocked blockchain)
- Verification workflows
- Edge cases (single element trees, odd number of leaves, etc.)

## Performance

- **Logging latency**: < 100ms average (non-blocking)
- **Batch size**: Configurable (default: 100 events)
- **Batch interval**: Configurable (default: 5 minutes)
- **Offline mode**: Events queued when blockchain unavailable

## Security Considerations

- **No secrets in logs**: Only hash payloads; never log raw secrets or sensitive data
- **Content integrity**: SHA-256 hashes ensure data hasn't been tampered with
- **Blockchain immutability**: Merkle roots on-chain provide permanent proof
- **Minimal on-chain data**: Only Merkle roots are stored on-chain, not full events
- **Environment variables**: All sensitive config via environment variables

## License

Proprietary - WENDI Platform
