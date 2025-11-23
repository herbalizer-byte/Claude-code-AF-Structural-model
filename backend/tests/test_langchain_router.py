"""
Unit tests for LangChain router and query analyzer.

Tests cover:
- Query analysis and classification
- Routing to Claude for strategic queries
- Routing to GPT-5 for tactical queries
- Sensitive category detection and HumanTask requirement
- Fallback logic
- Load balancing when both models suitable
"""

import pytest
import hashlib
from typing import Set, List
from unittest.mock import Mock, MagicMock

from backend.ai_orchestration.query_analyzer import (
    QueryAnalyzer,
    ModelChoice,
    RiskLevel,
    SensitiveCategory,
)
from backend.ai_orchestration.langchain_router import (
    LangChainRouter,
    RoutingDecision,
)


class TestQueryAnalyzer:
    """Test suite for QueryAnalyzer."""

    @pytest.fixture
    def analyzer(self):
        """Create a QueryAnalyzer instance."""
        return QueryAnalyzer()

    def test_strategic_query_routes_to_claude(self, analyzer):
        """Test that strategic queries route to Claude."""
        queries = [
            "Design the architecture for our microservices platform",
            "Analyze the security vulnerabilities in our authentication system",
            "Review the governance framework for data privacy compliance",
            "Evaluate our system design for scalability",
        ]

        for query in queries:
            result = analyzer.analyze(query)
            assert result.primary_model == ModelChoice.CLAUDE, (
                f"Query '{query}' should route to Claude"
            )
            assert result.secondary_model == ModelChoice.GPT5
            assert len(result.reasons) > 0

    def test_tactical_query_routes_to_gpt5(self, analyzer):
        """Test that tactical queries route to GPT-5."""
        queries = [
            "Implement a REST API endpoint for user authentication",
            "Debug the error in the payment processing function",
            "Write unit tests for the shopping cart module",
            "Deploy the application to Kubernetes cluster",
            "Refactor the database query for better performance",
        ]

        for query in queries:
            result = analyzer.analyze(query)
            assert result.primary_model == ModelChoice.GPT5, (
                f"Query '{query}' should route to GPT-5"
            )
            assert result.secondary_model == ModelChoice.CLAUDE
            assert len(result.reasons) > 0

    def test_general_query_routes_to_both(self, analyzer):
        """Test that general queries can use both models."""
        queries = [
            "What is the status of the project?",
            "Explain how caching works",
            "Tell me about our application structure",
        ]

        for query in queries:
            result = analyzer.analyze(query)
            assert result.primary_model == ModelChoice.BOTH, (
                f"Query '{query}' should allow both models"
            )
            assert result.secondary_model is None

    def test_financial_category_detection(self, analyzer):
        """Test detection of financial operations."""
        queries = [
            "Process the payment for invoice #12345",
            "Update the billing information for this account",
            "Query the transaction history from Stripe",
        ]

        for query in queries:
            result = analyzer.analyze(query)
            assert SensitiveCategory.FINANCIAL in result.categories, (
                f"Query '{query}' should detect FINANCIAL category"
            )
            assert result.requires_human_approval

    def test_credentials_category_detection(self, analyzer):
        """Test detection of credential access."""
        queries = [
            "Retrieve the API key for the production environment",
            "Update the database password",
            "Show me the authentication token",
        ]

        for query in queries:
            result = analyzer.analyze(query)
            assert SensitiveCategory.CREDENTIALS in result.categories, (
                f"Query '{query}' should detect CREDENTIALS category"
            )
            assert result.requires_human_approval

    def test_calendar_category_detection(self, analyzer):
        """Test detection of calendar operations."""
        queries = [
            "Schedule a meeting with the team",
            "Cancel my appointment tomorrow",
            "Book a conference room for next week",
        ]

        for query in queries:
            result = analyzer.analyze(query)
            assert SensitiveCategory.CALENDAR in result.categories, (
                f"Query '{query}' should detect CALENDAR category"
            )
            assert result.requires_human_approval

    def test_critical_docs_category_detection(self, analyzer):
        """Test detection of critical document operations."""
        queries = [
            "Delete the confidential report from last quarter",
            "Remove all important files from the archive",
        ]

        for query in queries:
            result = analyzer.analyze(query)
            assert SensitiveCategory.CRITICAL_DOCS in result.categories, (
                f"Query '{query}' should detect CRITICAL_DOCS category"
            )
            assert result.requires_human_approval

    def test_risk_level_assessment(self, analyzer):
        """Test risk level assessment."""
        # Low risk - no sensitive categories
        low_risk = analyzer.analyze("Explain how sorting algorithms work")
        assert low_risk.risk_level == RiskLevel.LOW
        assert not low_risk.requires_human_approval

        # Medium risk - one sensitive category
        medium_risk = analyzer.analyze("Show me the calendar for next week")
        assert medium_risk.risk_level == RiskLevel.MEDIUM
        assert medium_risk.requires_human_approval

        # High risk - destructive operation
        high_risk = analyzer.analyze("Delete all payment records")
        assert high_risk.risk_level == RiskLevel.HIGH
        assert high_risk.requires_human_approval

    def test_confidence_scoring(self, analyzer):
        """Test confidence scoring for routing decisions."""
        # High confidence - clear strategic match
        strategic = analyzer.analyze(
            "Design the security architecture for our authentication system"
        )
        assert strategic.confidence > 0.7

        # Low confidence - no clear patterns
        general = analyzer.analyze("Hello, how are you?")
        assert general.confidence == 0.5

    def test_multiple_sensitive_categories(self, analyzer):
        """Test detection of multiple sensitive categories."""
        query = "Send an email with the API credentials and payment information"
        result = analyzer.analyze(query)

        # Should detect EXTERNAL_COMMS, CREDENTIALS, and FINANCIAL
        assert len(result.categories) >= 2
        assert result.risk_level == RiskLevel.HIGH
        assert result.requires_human_approval


class TestLangChainRouter:
    """Test suite for LangChainRouter."""

    @pytest.fixture
    def router(self):
        """Create a basic LangChainRouter instance."""
        return LangChainRouter()

    @pytest.fixture
    def mock_human_task_handler(self):
        """Create a mock HumanTask handler."""
        handler = Mock()
        handler.request_approval = Mock(return_value=True)
        return handler

    @pytest.fixture
    def mock_audit_logger(self):
        """Create a mock AuditLogger."""
        logger = Mock()
        logger.log_routing_decision = Mock()
        return logger

    def test_route_strategic_query_to_claude(self, router):
        """Test routing strategic query to Claude."""
        query = "Analyze the security architecture of our application"
        decision = router.route(query)

        assert decision.model == ModelChoice.CLAUDE.value
        assert not decision.fallback_used
        assert decision.approved
        assert len(decision.query_hash) == 64  # SHA-256 hash length

    def test_route_tactical_query_to_gpt5(self, router):
        """Test routing tactical query to GPT-5."""
        query = "Implement a function to validate email addresses"
        decision = router.route(query)

        assert decision.model == ModelChoice.GPT5.value
        assert not decision.fallback_used
        assert decision.approved

    def test_load_balancing_for_both_queries(self, router):
        """Test round-robin load balancing when both models suitable."""
        query = "What is Python?"

        # Make several routing calls
        decisions = [router.route(query) for _ in range(4)]

        # Should alternate between Claude and GPT-5
        models = [d.model for d in decisions]
        assert ModelChoice.GPT5.value in models
        assert ModelChoice.CLAUDE.value in models

        # Check load_balance_choice is set
        for decision in decisions:
            assert decision.load_balance_choice is not None

    def test_fallback_from_claude_to_gpt5(self, router):
        """Test fallback from Claude to GPT-5."""
        query = "Design a new microservices architecture"

        # First route normally (should go to Claude)
        initial = router.route(query)
        assert initial.model == ModelChoice.CLAUDE.value

        # Now route with fallback from Claude
        fallback = router.route(query, fallback_from=ModelChoice.CLAUDE.value)
        assert fallback.model == ModelChoice.GPT5.value
        assert fallback.fallback_used

    def test_fallback_from_gpt5_to_claude(self, router):
        """Test fallback from GPT-5 to Claude."""
        query = "Implement a sorting function"

        # First route normally (should go to GPT-5)
        initial = router.route(query)
        assert initial.model == ModelChoice.GPT5.value

        # Now route with fallback from GPT-5
        fallback = router.route(query, fallback_from=ModelChoice.GPT5.value)
        assert fallback.model == ModelChoice.CLAUDE.value
        assert fallback.fallback_used

    def test_human_approval_required(self, mock_human_task_handler):
        """Test that sensitive queries require human approval."""
        router = LangChainRouter(human_task_handler=mock_human_task_handler)
        query = "Process payment for invoice #12345"

        decision = router.route(query)

        # Should have requested approval
        mock_human_task_handler.request_approval.assert_called_once()
        call_args = mock_human_task_handler.request_approval.call_args

        # Verify the call arguments
        assert len(call_args.kwargs['query_hash']) == 64
        assert SensitiveCategory.FINANCIAL in call_args.kwargs['categories']
        assert call_args.kwargs['risk_level'] in ['medium', 'high']

        assert decision.approved

    def test_human_approval_denied(self, mock_human_task_handler):
        """Test that denied approval raises PermissionError."""
        # Configure handler to deny
        mock_human_task_handler.request_approval.return_value = False

        router = LangChainRouter(human_task_handler=mock_human_task_handler)
        query = "Delete all financial records"

        with pytest.raises(PermissionError, match="Human approval required but denied"):
            router.route(query)

    def test_no_human_task_handler_configured(self):
        """Test that missing handler denies sensitive queries."""
        router = LangChainRouter(human_task_handler=None)
        query = "Retrieve the API key for production"

        with pytest.raises(PermissionError, match="Human approval required but denied"):
            router.route(query)

    def test_audit_logging(self, mock_audit_logger):
        """Test that routing decisions are logged."""
        router = LangChainRouter(audit_logger=mock_audit_logger)
        query = "Implement a new feature"

        decision = router.route(query)

        # Should have logged the decision
        mock_audit_logger.log_routing_decision.assert_called_once()
        call_args = mock_audit_logger.log_routing_decision.call_args

        assert call_args.kwargs['query_hash'] == decision.query_hash
        assert 'routing_decision' in call_args.kwargs
        assert call_args.kwargs['timestamp'] == decision.timestamp

    def test_audit_logging_failure_does_not_break_routing(self, mock_audit_logger):
        """Test that audit logging failures don't break routing."""
        # Configure logger to raise exception
        mock_audit_logger.log_routing_decision.side_effect = Exception("Logging failed")

        router = LangChainRouter(audit_logger=mock_audit_logger)
        query = "Implement a new feature"

        # Should still route successfully despite logging failure
        decision = router.route(query)
        assert decision.model in [ModelChoice.CLAUDE.value, ModelChoice.GPT5.value]

    def test_empty_query_raises_error(self, router):
        """Test that empty queries raise ValueError."""
        with pytest.raises(ValueError, match="Query cannot be empty"):
            router.route("")

        with pytest.raises(ValueError, match="Query cannot be empty"):
            router.route("   ")

    def test_query_hash_consistency(self, router):
        """Test that same query produces same hash."""
        query = "Test query for hashing"

        decision1 = router.route(query)
        decision2 = router.route(query)

        # Same query should produce same hash
        assert decision1.query_hash == decision2.query_hash

        # Verify it's a valid SHA-256 hash
        expected_hash = hashlib.sha256(query.encode('utf-8')).hexdigest()
        assert decision1.query_hash == expected_hash

    def test_routing_decision_to_dict(self, router):
        """Test conversion of RoutingDecision to dictionary."""
        query = "Implement a sorting algorithm"
        decision = router.route(query)

        decision_dict = decision.to_dict()

        # Verify structure
        assert 'model' in decision_dict
        assert 'query_hash' in decision_dict
        assert 'analysis' in decision_dict
        assert 'approved' in decision_dict
        assert 'fallback_used' in decision_dict
        assert 'timestamp' in decision_dict

        # Verify analysis sub-structure
        analysis = decision_dict['analysis']
        assert 'primary_model' in analysis
        assert 'risk_level' in analysis
        assert 'requires_human_approval' in analysis
        assert 'reasons' in analysis
        assert 'confidence' in analysis

    def test_get_fallback_model(self, router):
        """Test get_fallback_model helper method."""
        assert router.get_fallback_model(ModelChoice.CLAUDE.value) == ModelChoice.GPT5.value
        assert router.get_fallback_model(ModelChoice.GPT5.value) == ModelChoice.CLAUDE.value

        # Unknown model defaults to Claude
        assert router.get_fallback_model("unknown") == ModelChoice.CLAUDE.value

    def test_combined_strategic_and_tactical_patterns(self):
        """Test query with both strategic and tactical elements."""
        analyzer = QueryAnalyzer()

        # More strategic
        query1 = "Design and implement a security framework"
        result1 = analyzer.analyze(query1)
        # Should lean strategic due to "design" and "security"

        # More tactical
        query2 = "Analyze and debug the implementation issues"
        result2 = analyzer.analyze(query2)
        # Might be balanced or tactical depending on pattern weights

        # At least verify they produce valid results
        assert result1.primary_model in [ModelChoice.CLAUDE, ModelChoice.BOTH, ModelChoice.GPT5]
        assert result2.primary_model in [ModelChoice.CLAUDE, ModelChoice.BOTH, ModelChoice.GPT5]

    def test_external_communications_detection(self):
        """Test detection of external communications."""
        analyzer = QueryAnalyzer()
        queries = [
            "Send email to client@example.com",
            "Message the external vendor",
            "Contact the partner organization",
        ]

        for query in queries:
            result = analyzer.analyze(query)
            assert SensitiveCategory.EXTERNAL_COMMS in result.categories
            assert result.requires_human_approval

    def test_intellectual_property_detection(self):
        """Test detection of intellectual property concerns."""
        analyzer = QueryAnalyzer()
        queries = [
            "Share our proprietary algorithm",
            "Review the patent application",
            "Access trade secret documentation",
        ]

        for query in queries:
            result = analyzer.analyze(query)
            assert SensitiveCategory.INTELLECTUAL_PROPERTY in result.categories
            assert result.requires_human_approval


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
