"""
LangChain-style router for WENDI AI orchestration.

Routes queries to appropriate AI models (Claude or GPT-5) based on analysis.
Integrates with HumanTask safety gates and AuditLogger for compliance.
"""

import hashlib
import logging
import time
from typing import Optional, Callable, Dict, Any, Protocol
from dataclasses import dataclass, asdict

from backend.ai_orchestration.query_analyzer import (
    QueryAnalyzer,
    QueryAnalysisResult,
    ModelChoice,
)


# Configure logging
logger = logging.getLogger(__name__)


class HumanTaskHandler(Protocol):
    """Protocol for HumanTask handlers."""

    def request_approval(
        self,
        query_hash: str,
        categories: set,
        risk_level: str,
        reasons: list,
    ) -> bool:
        """
        Request human approval for a sensitive query.

        Args:
            query_hash: SHA-256 hash of the query
            categories: Set of sensitive categories
            risk_level: Risk level assessment
            reasons: List of reasons for requiring approval

        Returns:
            True if approved, False if rejected
        """
        ...


class AuditLogger(Protocol):
    """Protocol for audit logging."""

    def log_routing_decision(
        self,
        query_hash: str,
        routing_decision: Dict[str, Any],
        timestamp: float,
    ) -> None:
        """
        Log a routing decision for audit trail.

        Args:
            query_hash: SHA-256 hash of the query
            routing_decision: Complete routing decision data
            timestamp: Unix timestamp of the decision
        """
        ...


@dataclass
class RoutingDecision:
    """
    Complete routing decision with metadata.

    Attributes:
        model: The model to use for this query
        query_hash: SHA-256 hash of the query for provenance
        analysis: Full analysis result from QueryAnalyzer
        approved: Whether the query was approved (if approval required)
        fallback_used: Whether this is a fallback routing
        timestamp: Unix timestamp when decision was made
        load_balance_choice: If load balancing was used, which model was chosen
    """
    model: str
    query_hash: str
    analysis: QueryAnalysisResult
    approved: bool
    fallback_used: bool
    timestamp: float
    load_balance_choice: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "model": self.model,
            "query_hash": self.query_hash,
            "analysis": {
                "primary_model": self.analysis.primary_model.value,
                "secondary_model": (
                    self.analysis.secondary_model.value
                    if self.analysis.secondary_model
                    else None
                ),
                "categories": [cat.value for cat in self.analysis.categories],
                "risk_level": self.analysis.risk_level.value,
                "requires_human_approval": self.analysis.requires_human_approval,
                "reasons": self.analysis.reasons,
                "confidence": self.analysis.confidence,
            },
            "approved": self.approved,
            "fallback_used": self.fallback_used,
            "timestamp": self.timestamp,
            "load_balance_choice": self.load_balance_choice,
        }


class LangChainRouter:
    """
    LangChain-style router for WENDI AI model selection.

    This router analyzes queries and decides whether to route them to:
    - Claude (strategic: architecture, security, governance, analysis)
    - GPT-5 (tactical: implementation, debugging, code generation, DevOps)

    It integrates with:
    - HumanTask safety gates for sensitive operations
    - AuditLogger for compliance and provenance
    - Load balancing for queries suitable for both models
    - Fallback logic when primary model is unavailable

    The router does NOT call AI APIs directly - it only makes routing decisions.
    """

    def __init__(
        self,
        human_task_handler: Optional[HumanTaskHandler] = None,
        audit_logger: Optional[AuditLogger] = None,
        analyzer: Optional[QueryAnalyzer] = None,
    ):
        """
        Initialize the router.

        Args:
            human_task_handler: Optional handler for HumanTask approval requests
            audit_logger: Optional audit logger for compliance
            analyzer: Optional query analyzer (creates default if not provided)
        """
        self.analyzer = analyzer or QueryAnalyzer()
        self.human_task_handler = human_task_handler
        self.audit_logger = audit_logger

        # Round-robin state for load balancing
        self._load_balance_counter = 0

        logger.info("LangChainRouter initialized")

    def route(
        self,
        query: str,
        fallback_from: Optional[str] = None,
    ) -> RoutingDecision:
        """
        Route a query to the appropriate AI model.

        Args:
            query: The user query to route
            fallback_from: If this is a fallback, which model failed

        Returns:
            RoutingDecision with the selected model and metadata

        Raises:
            ValueError: If query is empty or None
            PermissionError: If human approval is required but denied
        """
        if not query or not query.strip():
            raise ValueError("Query cannot be empty")

        # Hash the query for provenance (never log raw query)
        query_hash = self._hash_query(query)
        logger.info(f"Routing query with hash: {query_hash[:16]}...")

        # Analyze the query
        analysis = self.analyzer.analyze(query)

        logger.info(
            f"Analysis complete: primary={analysis.primary_model.value}, "
            f"risk={analysis.risk_level.value}, "
            f"requires_approval={analysis.requires_human_approval}"
        )

        # Check if human approval is required
        approved = True
        if analysis.requires_human_approval:
            approved = self._request_human_approval(
                query_hash, analysis
            )
            if not approved:
                logger.warning(
                    f"Human approval denied for query {query_hash[:16]}"
                )
                raise PermissionError(
                    "Human approval required but denied for this query"
                )

        # Determine the model to use
        model = self._select_model(analysis, fallback_from)

        # Create routing decision
        decision = RoutingDecision(
            model=model,
            query_hash=query_hash,
            analysis=analysis,
            approved=approved,
            fallback_used=fallback_from is not None,
            timestamp=time.time(),
            load_balance_choice=(
                model if analysis.primary_model == ModelChoice.BOTH else None
            ),
        )

        # Log the decision
        self._log_decision(decision)

        logger.info(
            f"Routing decision: model={model}, "
            f"fallback={decision.fallback_used}"
        )

        return decision

    def _hash_query(self, query: str) -> str:
        """
        Create SHA-256 hash of query for provenance tracking.

        Args:
            query: The query to hash

        Returns:
            Hex string of SHA-256 hash
        """
        return hashlib.sha256(query.encode('utf-8')).hexdigest()

    def _request_human_approval(
        self,
        query_hash: str,
        analysis: QueryAnalysisResult,
    ) -> bool:
        """
        Request human approval via HumanTask handler.

        Args:
            query_hash: SHA-256 hash of the query
            analysis: Analysis result

        Returns:
            True if approved, False if denied
        """
        if not self.human_task_handler:
            # No handler configured - log warning and deny by default
            logger.warning(
                f"Human approval required for {query_hash[:16]} "
                "but no handler configured - denying by default"
            )
            return False

        logger.info(f"Requesting human approval for query {query_hash[:16]}")

        try:
            approved = self.human_task_handler.request_approval(
                query_hash=query_hash,
                categories=analysis.categories,
                risk_level=analysis.risk_level.value,
                reasons=analysis.reasons,
            )
            return approved
        except Exception as e:
            logger.error(
                f"Error requesting human approval: {e}",
                exc_info=True,
            )
            # Fail closed - deny on error
            return False

    def _select_model(
        self,
        analysis: QueryAnalysisResult,
        fallback_from: Optional[str] = None,
    ) -> str:
        """
        Select the model based on analysis and fallback status.

        Args:
            analysis: Query analysis result
            fallback_from: Model that failed (if fallback)

        Returns:
            Model name to use
        """
        # Handle fallback
        if fallback_from:
            if fallback_from == ModelChoice.CLAUDE.value:
                logger.info("Falling back from Claude to GPT-5")
                return ModelChoice.GPT5.value
            elif fallback_from == ModelChoice.GPT5.value:
                logger.info("Falling back from GPT-5 to Claude")
                return ModelChoice.CLAUDE.value
            else:
                logger.warning(
                    f"Unknown fallback_from value: {fallback_from}, "
                    "using primary model"
                )

        # Handle "both" - use round-robin load balancing
        if analysis.primary_model == ModelChoice.BOTH:
            return self._load_balance()

        # Use primary model
        return analysis.primary_model.value

    def _load_balance(self) -> str:
        """
        Simple round-robin load balancing between Claude and GPT-5.

        Returns:
            Model name to use
        """
        self._load_balance_counter += 1
        if self._load_balance_counter % 2 == 0:
            logger.debug("Load balancing: selecting Claude")
            return ModelChoice.CLAUDE.value
        else:
            logger.debug("Load balancing: selecting GPT-5")
            return ModelChoice.GPT5.value

    def _log_decision(self, decision: RoutingDecision) -> None:
        """
        Log the routing decision to audit logger if available.

        Args:
            decision: The routing decision to log
        """
        if not self.audit_logger:
            return

        try:
            self.audit_logger.log_routing_decision(
                query_hash=decision.query_hash,
                routing_decision=decision.to_dict(),
                timestamp=decision.timestamp,
            )
            logger.debug(
                f"Logged routing decision to audit log: {decision.query_hash[:16]}"
            )
        except Exception as e:
            # Don't fail routing if audit logging fails
            logger.error(
                f"Error logging routing decision: {e}",
                exc_info=True,
            )

    def get_fallback_model(self, failed_model: str) -> str:
        """
        Get the fallback model for a failed model.

        Args:
            failed_model: The model that failed

        Returns:
            The fallback model to use
        """
        if failed_model == ModelChoice.CLAUDE.value:
            return ModelChoice.GPT5.value
        elif failed_model == ModelChoice.GPT5.value:
            return ModelChoice.CLAUDE.value
        else:
            logger.warning(
                f"Unknown model '{failed_model}' for fallback, defaulting to Claude"
            )
            return ModelChoice.CLAUDE.value
