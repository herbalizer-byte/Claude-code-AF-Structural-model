"""
Usage example for WENDI audit logging system.

This demonstrates how other modules should integrate with the audit system.
"""

from backend.blockchain import audit_logger, audit_verifier


def example_human_task_workflow():
    """Example: Logging human task approvals."""
    print("=" * 60)
    print("Example 1: Human Task Approval Workflow")
    print("=" * 60)

    # User approves a task
    event_id = audit_logger.log_human_task_approval(
        task_id='TASK-12345',
        user_id='user@example.com',
        decision='approved',
        metadata={
            'comment': 'This looks good, approved for production',
            'task_priority': 'high',
            'reviewed_at': '2025-01-15T10:30:00Z'
        }
    )

    print(f"✓ Logged human task approval with event ID: {event_id}")
    print(f"  - Task: TASK-12345")
    print(f"  - Decision: approved")
    print(f"  - User: user@example.com")
    print()


def example_ai_routing():
    """Example: Logging AI routing decisions."""
    print("=" * 60)
    print("Example 2: AI Routing Decision")
    print("=" * 60)

    # System routes a request to Claude
    event_id = audit_logger.log_ai_routing(
        request_id='REQ-67890',
        model='claude-sonnet-4.5',
        reason='complex_reasoning_required',
        metadata={
            'complexity_score': 0.87,
            'input_tokens': 1500,
            'requires_long_context': True,
            'routing_confidence': 0.95
        }
    )

    print(f"✓ Logged AI routing decision with event ID: {event_id}")
    print(f"  - Request: REQ-67890")
    print(f"  - Model: claude-sonnet-4.5")
    print(f"  - Reason: complex_reasoning_required")
    print()


def example_version_stack():
    """Example: Logging version stack operations."""
    print("=" * 60)
    print("Example 3: Version Stack Operation")
    print("=" * 60)

    # User commits a new version
    event_id = audit_logger.log_version_stack_operation(
        operation='commit',
        version_id='v1.2.3',
        user_id='developer@example.com',
        metadata={
            'changes': ['backend/api.py', 'frontend/App.tsx'],
            'commit_message': 'Add new user authentication flow',
            'branch': 'feature/auth',
            'files_changed': 2,
            'lines_added': 145,
            'lines_removed': 23
        }
    )

    print(f"✓ Logged version stack operation with event ID: {event_id}")
    print(f"  - Operation: commit")
    print(f"  - Version: v1.2.3")
    print(f"  - User: developer@example.com")
    print()


def example_custom_event():
    """Example: Logging custom events."""
    print("=" * 60)
    print("Example 4: Custom Event")
    print("=" * 60)

    # Log a custom business event
    event_id = audit_logger.log_event(
        event_type='flow_points_awarded',
        actor='system',
        payload={
            'user_id': 'user123',
            'points_awarded': 100,
            'reason': 'completed_onboarding',
            'transaction_id': 'TXN-99999',
            'timestamp': '2025-01-15T11:00:00Z'
        }
    )

    print(f"✓ Logged custom event with event ID: {event_id}")
    print(f"  - Type: flow_points_awarded")
    print(f"  - Actor: system")
    print(f"  - Points: 100")
    print()


def example_batching():
    """Example: Manual batch processing."""
    print("=" * 60)
    print("Example 5: Batch Processing")
    print("=" * 60)

    # Log multiple events
    print("Logging 5 events...")
    for i in range(5):
        audit_logger.log_event(
            event_type='test_event',
            actor=f'user_{i}',
            payload={'iteration': i, 'test_data': f'data_{i}'}
        )

    print("✓ Logged 5 events")
    print()

    # Manually process batch
    print("Processing batch...")
    batch_result = audit_logger.process_batch(max_events=5)

    if batch_result:
        print(f"✓ Batch processed successfully:")
        print(f"  - Merkle Root: {batch_result['merkle_root'][:32]}...")
        print(f"  - Event Count: {batch_result['event_count']}")
        print(f"  - Transaction Hash: {batch_result.get('transaction_hash', 'N/A (offline mode)')}")
        print(f"  - Block Number: {batch_result.get('block_number', 'N/A (offline mode)')}")
    else:
        print("✗ No events to batch")

    print()


def example_verification():
    """Example: Verifying audit records."""
    print("=" * 60)
    print("Example 6: Verification Workflow")
    print("=" * 60)

    # Log an event
    event_id = audit_logger.log_event(
        event_type='verification_test',
        actor='test_user',
        payload={'test': 'verification'}
    )

    print(f"✓ Logged event with ID: {event_id}")
    print()

    # Process batch to anchor the event
    print("Processing batch to anchor event...")
    batch_result = audit_logger.process_batch(max_events=10)

    if batch_result:
        print(f"✓ Event anchored in batch")
        print()

        # Verify the event
        print("Verifying event...")
        report = audit_verifier.get_verification_report(event_id)

        if report:
            print(f"✓ Verification Report:")
            print(f"  - Record ID: {report['record_id']}")
            print(f"  - Event Type: {report['event_type']}")
            print(f"  - Merkle Proof Valid: {report['merkle_proof_valid']}")
            print(f"  - Blockchain Verified: {report.get('blockchain_verified', 'N/A')}")
            print(f"  - Overall Verified: {report['verified']}")

            if report['errors']:
                print(f"  - Errors: {', '.join(report['errors'])}")
        else:
            print("✗ Could not generate verification report")
    else:
        print("✗ No events to batch")

    print()


def example_background_worker():
    """Example: Using background worker for automatic batching."""
    print("=" * 60)
    print("Example 7: Background Worker")
    print("=" * 60)

    # Start background worker (in production, do this at startup)
    print("Starting background worker...")
    audit_logger.start_background_worker()
    print("✓ Background worker started")
    print(f"  - Batch size: {audit_logger.batch_size} events")
    print(f"  - Batch interval: {audit_logger.batch_interval} seconds")
    print()

    print("Now events will be automatically batched every 5 minutes")
    print("or when 100 events accumulate (whichever comes first)")
    print()

    # In production, let it run. For demo, stop it
    print("Stopping background worker...")
    audit_logger.stop_background_worker()
    print("✓ Background worker stopped")
    print()


def main():
    """Run all examples."""
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 10 + "WENDI AUDIT LOGGING USAGE EXAMPLES" + " " * 14 + "║")
    print("╚" + "=" * 58 + "╝")
    print()

    # Note: These examples assume database is initialized and configured
    print("Note: These examples demonstrate the API. In production:")
    print("  1. Initialize database: db.init_audit_tables()")
    print("  2. Configure environment variables (see README.md)")
    print("  3. Start background worker at application startup")
    print()

    try:
        # Run examples (with mocked database in test environment)
        example_human_task_workflow()
        example_ai_routing()
        example_version_stack()
        example_custom_event()
        example_batching()
        example_verification()
        example_background_worker()

        print("=" * 60)
        print("All examples completed!")
        print("=" * 60)
        print()
        print("Integration Checklist:")
        print("  ✓ Import: from backend.blockchain import audit_logger")
        print("  ✓ Log events: audit_logger.log_event(...)")
        print("  ✓ Non-blocking: < 100ms latency")
        print("  ✓ Background batching: automatic anchoring")
        print("  ✓ Verification: audit_verifier.verify_audit_record(...)")
        print()

    except Exception as e:
        print(f"\n✗ Error running examples: {e}")
        print("Make sure database is configured and accessible")


if __name__ == '__main__':
    main()
