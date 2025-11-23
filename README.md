# WENDI - LangChain Multi AI Router (Phase 7.2)

## Overview

This implementation provides a sophisticated routing layer for WENDI's AI orchestration system, intelligently directing queries to either Claude (strategic reasoning) or GPT-5 (tactical implementation) based on query analysis and sensitivity detection.

## Components

### 1. Query Analyzer (`backend/ai_orchestration/query_analyzer.py`)

**Purpose**: Analyzes user queries to determine:
- Which AI model is most appropriate (Claude, GPT-5, or both)
- Whether the query involves sensitive operations requiring HumanTask approval
- Risk level assessment (low, medium, high)
- Confidence in the routing decision

**Key Features**:
- Pattern-based classification using regex
- Strategic patterns → Claude (architecture, security, governance, analysis)
- Tactical patterns → GPT-5 (implementation, debugging, code generation, DevOps)
- Sensitive category detection:
  - Financial operations
  - Credential access
  - Intellectual property
  - Research data
  - External communications
  - Calendar operations
  - Critical document operations

**Usage Example**:
```python
from backend.ai_orchestration.query_analyzer import QueryAnalyzer

analyzer = QueryAnalyzer()
result = analyzer.analyze("Design a secure authentication system")

print(f"Primary model: {result.primary_model}")  # ModelChoice.CLAUDE
print(f"Risk level: {result.risk_level}")        # RiskLevel.LOW
print(f"Requires approval: {result.requires_human_approval}")  # False
print(f"Reasons: {result.reasons}")
```

### 2. LangChain Router (`backend/ai_orchestration/langchain_router.py`)

**Purpose**: Routes queries to appropriate AI models with safety gates and audit logging.

**Key Features**:
- Uses QueryAnalyzer for decision-making
- Round-robin load balancing when both models are suitable
- Fallback logic when primary model fails
- HumanTask integration for sensitive operations
- AuditLogger integration for compliance
- SHA-256 query hashing for provenance (never logs raw queries)

**Usage Example**:
```python
from backend.ai_orchestration.langchain_router import LangChainRouter

# Basic usage
router = LangChainRouter()
decision = router.route("Implement user authentication")

print(f"Route to: {decision.model}")           # "gpt5"
print(f"Query hash: {decision.query_hash}")    # SHA-256 hash
print(f"Approved: {decision.approved}")        # True

# With HumanTask handler and AuditLogger
router = LangChainRouter(
    human_task_handler=my_human_task_handler,
    audit_logger=my_audit_logger
)

# Handle fallback scenario
try:
    decision = router.route(query)
    # Try to use decision.model
except ModelFailureException:
    # Fallback to alternate model
    fallback_decision = router.route(query, fallback_from=decision.model)
```

**Fallback Handling**:
```python
# Get fallback model programmatically
fallback_model = router.get_fallback_model("claude")  # Returns "gpt5"
fallback_model = router.get_fallback_model("gpt5")    # Returns "claude"
```

### 3. FastAPI Routes (`backend/api/routes.py`)

**Purpose**: Exposes routing decisions via REST API.

**Endpoints**:

#### POST `/api/query/route`
Route a query to the appropriate AI model.

**Request**:
```json
{
  "query": "Design a secure authentication system",
  "fallback_from": null  // Optional: "claude" or "gpt5"
}
```

**Response**:
```json
{
  "model": "claude",
  "query_hash": "a3f5e...",
  "analysis": {
    "primary_model": "claude",
    "secondary_model": "gpt5",
    "categories": [],
    "risk_level": "low",
    "requires_human_approval": false,
    "reasons": ["Query matches 2 strategic pattern(s): routing to Claude..."],
    "confidence": 0.8
  },
  "approved": true,
  "fallback_used": false,
  "timestamp": 1700000000.0,
  "load_balance_choice": null
}
```

**Error Responses**:
- `400 Bad Request`: Invalid or empty query
- `403 Forbidden`: Human approval required but denied
- `500 Internal Server Error`: Unexpected error

#### GET `/api/query/health`
Health check endpoint.

**Response**:
```json
{
  "status": "healthy",
  "service": "query-routing",
  "version": "1.0.0"
}
```

## Integration Protocols

### HumanTask Handler Protocol

Implement this protocol to integrate with WENDI's HumanTask system:

```python
from typing import Protocol

class HumanTaskHandler(Protocol):
    def request_approval(
        self,
        query_hash: str,
        categories: set,
        risk_level: str,
        reasons: list,
    ) -> bool:
        """
        Request human approval for a sensitive query.

        Returns:
            True if approved, False if rejected
        """
        ...
```

### AuditLogger Protocol

Implement this protocol for audit logging:

```python
from typing import Protocol, Dict, Any

class AuditLogger(Protocol):
    def log_routing_decision(
        self,
        query_hash: str,
        routing_decision: Dict[str, Any],
        timestamp: float,
    ) -> None:
        """Log a routing decision for audit trail."""
        ...
```

## Testing

### Run Tests

```bash
# Run all tests
python -m pytest backend/tests/test_langchain_router.py -v

# Run specific test class
python -m pytest backend/tests/test_langchain_router.py::TestQueryAnalyzer -v

# Run with coverage
python -m pytest backend/tests/test_langchain_router.py --cov=backend/ai_orchestration -v
```

### Test Coverage

The test suite includes 27 tests covering:
- ✅ Strategic query routing to Claude
- ✅ Tactical query routing to GPT-5
- ✅ General query routing to both models
- ✅ Sensitive category detection (all 7 categories)
- ✅ Risk level assessment
- ✅ Confidence scoring
- ✅ Load balancing between models
- ✅ Fallback logic
- ✅ HumanTask integration
- ✅ Audit logging
- ✅ Error handling

All 27 tests pass successfully.

## Architecture Decisions

### Why Pattern-Based Routing?

1. **Deterministic**: Same query always routes the same way
2. **Fast**: No ML model inference required
3. **Transparent**: Clear, auditable routing reasons
4. **Extensible**: Easy to add new patterns
5. **Testable**: Comprehensive test coverage possible

### Why SHA-256 Query Hashing?

1. **Privacy**: Never log raw query content
2. **Provenance**: Trace routing decisions back to queries
3. **Audit**: Comply with security requirements
4. **Consistency**: Same query = same hash

### Why Protocols over Abstract Classes?

1. **Duck typing**: More Pythonic
2. **Flexibility**: No inheritance required
3. **Testing**: Easier to mock
4. **Compatibility**: Works with existing code

## Security Considerations

### HumanTask Safety Gates

- **Never bypassed**: All sensitive operations require approval
- **Fail closed**: Missing handler denies by default
- **Defense in depth**: Multiple detection patterns per category
- **High risk auto-detect**: Destructive operations flagged automatically

### Query Privacy

- **No raw logging**: Only SHA-256 hashes logged
- **Minimal metadata**: Only routing decision metadata stored
- **Audit trail**: Full provenance tracking
- **Compliance ready**: GDPR, HIPAA compatible design

### Sensitive Categories

Automatically detected and flagged:
1. **Financial**: Payments, invoices, billing
2. **Credentials**: Passwords, API keys, tokens
3. **Intellectual Property**: Patents, trade secrets
4. **Research Data**: PII, PHI, study data
5. **External Communications**: Emails, messages to external parties
6. **Calendar**: Scheduling, meetings, appointments
7. **Critical Documents**: Deletion, confidential files

## File Structure

```
backend/
├── ai_orchestration/
│   ├── __init__.py
│   ├── query_analyzer.py       # Query analysis and classification
│   └── langchain_router.py     # Main routing logic
├── api/
│   ├── __init__.py
│   └── routes.py               # FastAPI endpoints
└── tests/
    ├── __init__.py
    └── test_langchain_router.py  # Comprehensive test suite
```

## Future Enhancements

### Phase 7.3 (Suggested)
- ML-based query classification
- Real-time model performance tracking
- Dynamic pattern learning
- Multi-language support

### Phase 7.4 (Suggested)
- Model ensemble routing (use both Claude and GPT-5)
- Streaming response support
- Cost optimization routing
- A/B testing framework

## Dependencies

See `requirements.txt`:
- Python 3.11+
- FastAPI 0.104+
- Pydantic 2.5+
- pytest 7.4+

## Support

For questions or issues:
1. Check test suite for usage examples
2. Review docstrings in source files
3. Contact WENDI backend team

## License

Proprietary - WENDI Project
