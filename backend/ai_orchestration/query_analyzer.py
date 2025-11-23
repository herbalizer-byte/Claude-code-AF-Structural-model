"""
Query analyzer for WENDI AI routing.

Analyzes queries to determine:
- Which AI model should handle them (Claude for strategic, GPT-5 for tactical)
- Whether sensitive categories require HumanTask approval
- Risk level and routing confidence
"""

import re
from typing import Set, List, Optional
from dataclasses import dataclass
from enum import Enum


class ModelChoice(str, Enum):
    """AI model choices for routing."""
    CLAUDE = "claude"
    GPT5 = "gpt5"
    BOTH = "both"


class RiskLevel(str, Enum):
    """Risk level for query operations."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class SensitiveCategory(str, Enum):
    """Sensitive categories that may require HumanTask approval."""
    FINANCIAL = "financial_operations"
    CREDENTIALS = "credential_access"
    INTELLECTUAL_PROPERTY = "intellectual_property"
    RESEARCH_DATA = "research_data"
    EXTERNAL_COMMS = "external_communications"
    CALENDAR = "calendar"
    CRITICAL_DOCS = "critical_documents"


@dataclass
class QueryAnalysisResult:
    """
    Result of query analysis.

    Attributes:
        primary_model: Primary model to use for this query
        secondary_model: Optional backup model if primary fails
        categories: Set of sensitive categories detected
        risk_level: Overall risk level of the query
        requires_human_approval: Whether HumanTask approval is needed
        reasons: Human-readable reasons for the routing decision
        confidence: Confidence score (0.0 to 1.0) in the routing decision
    """
    primary_model: ModelChoice
    secondary_model: Optional[ModelChoice]
    categories: Set[SensitiveCategory]
    risk_level: RiskLevel
    requires_human_approval: bool
    reasons: List[str]
    confidence: float = 1.0


class QueryAnalyzer:
    """
    Analyzes queries to determine appropriate AI model routing.

    Uses keyword-based pattern matching to classify queries as:
    - Strategic (Claude): Architecture, security, governance, analysis
    - Tactical (GPT-5): Implementation, debugging, code generation, DevOps
    - Balanced (Both): General queries that either model can handle

    Also detects sensitive categories that require HumanTask approval.
    """

    # Strategic patterns - route to Claude
    STRATEGIC_PATTERNS = [
        r'\b(architect|architecture|design pattern|system design)\b',
        r'\b(security|vulnerability|threat|penetration test|audit)\b',
        r'\b(governance|compliance|policy|regulation)\b',
        r'\b(strategic|strategy|roadmap|long.?term)\b',
        r'\b(analyze|analysis|evaluate|assess|review)\b',
        r'\b(risk assessment|risk analysis)\b',
        r'\b(framework|methodology)\b',
    ]

    # Tactical patterns - route to GPT-5
    TACTICAL_PATTERNS = [
        r'\b(implement|code|program|develop|build)\b',
        r'\b(debug|fix|troubleshoot|error|bug)\b',
        r'\b(deploy|deployment|devops|ci.?cd|pipeline)\b',
        r'\b(refactor|optimize|performance)\b',
        r'\b(test|unit test|integration test)\b',
        r'\b(generate|create|write)\s+(code|function|class|script|test)\b',
        r'\bwrite\s+(unit|integration|test)',
        r'\b(docker|kubernetes|container)\b',
    ]

    # Sensitive category patterns
    SENSITIVE_PATTERNS = {
        SensitiveCategory.FINANCIAL: [
            r'\b(payment|transaction|invoice|billing|money|financial)\b',
            r'\b(bank|credit card|stripe|paypal)\b',
        ],
        SensitiveCategory.CREDENTIALS: [
            r'\b(passwords?|credentials?|api.?keys?|tokens?|secrets?)\b',
            r'\b(auth|authentication|login|access.?keys?)\b',
        ],
        SensitiveCategory.INTELLECTUAL_PROPERTY: [
            r'\b(patent|trademark|copyright|proprietary)\b',
            r'\b(intellectual property|trade secret)\b',
        ],
        SensitiveCategory.RESEARCH_DATA: [
            r'\b(research data|study data|clinical trial)\b',
            r'\b(participant|subject data|pii|phi)\b',
        ],
        SensitiveCategory.EXTERNAL_COMMS: [
            r'\b(send|sending)\s+(email|message)',
            r'\bemail\s+(to|the|client|vendor|partner)',
            r'\b(external communication|contact|reach out)\b',
            r'\bmessage\b.*(external|vendor|client|partner)\b',
        ],
        SensitiveCategory.CALENDAR: [
            r'\b(calendar|schedule|appointment|meeting)\b',
            r'\b(book|reserve|cancel.?meeting)\b',
        ],
        SensitiveCategory.CRITICAL_DOCS: [
            r'\b(delete|remove|destroy)\b.*(documents?|files?|reports?|data)\b',
            r'\b(critical|important|confidential)\b.*(documents?|files?|reports?)\b',
        ],
    }

    def __init__(self):
        """Initialize the query analyzer with compiled regex patterns."""
        self._strategic_regex = [re.compile(p, re.IGNORECASE) for p in self.STRATEGIC_PATTERNS]
        self._tactical_regex = [re.compile(p, re.IGNORECASE) for p in self.TACTICAL_PATTERNS]
        self._sensitive_regex = {
            category: [re.compile(p, re.IGNORECASE | re.DOTALL) for p in patterns]
            for category, patterns in self.SENSITIVE_PATTERNS.items()
        }

    def analyze(self, query: str) -> QueryAnalysisResult:
        """
        Analyze a query to determine routing and sensitivity.

        Args:
            query: The user query text to analyze

        Returns:
            QueryAnalysisResult with routing decision and metadata
        """
        query_lower = query.lower()

        # Count pattern matches
        strategic_matches = sum(
            1 for pattern in self._strategic_regex
            if pattern.search(query)
        )
        tactical_matches = sum(
            1 for pattern in self._tactical_regex
            if pattern.search(query)
        )

        # Detect sensitive categories
        categories = self._detect_sensitive_categories(query)

        # Determine risk level
        risk_level = self._assess_risk_level(categories, query_lower)

        # Determine model routing
        primary_model, secondary_model, reasons = self._determine_routing(
            strategic_matches, tactical_matches, query
        )

        # Determine if human approval is required
        requires_human_approval = self._requires_approval(categories, risk_level)

        # Calculate confidence based on match strength
        confidence = self._calculate_confidence(strategic_matches, tactical_matches)

        return QueryAnalysisResult(
            primary_model=primary_model,
            secondary_model=secondary_model,
            categories=categories,
            risk_level=risk_level,
            requires_human_approval=requires_human_approval,
            reasons=reasons,
            confidence=confidence,
        )

    def _detect_sensitive_categories(self, query: str) -> Set[SensitiveCategory]:
        """Detect sensitive categories in the query."""
        categories = set()

        for category, patterns in self._sensitive_regex.items():
            for pattern in patterns:
                if pattern.search(query):
                    categories.add(category)
                    break  # One match per category is enough

        return categories

    def _assess_risk_level(
        self,
        categories: Set[SensitiveCategory],
        query_lower: str
    ) -> RiskLevel:
        """Assess the risk level based on detected categories and query content."""
        # High risk if multiple sensitive categories or destructive operations
        if len(categories) >= 2:
            return RiskLevel.HIGH

        destructive_keywords = ['delete', 'remove', 'destroy', 'wipe', 'erase']
        if any(keyword in query_lower for keyword in destructive_keywords):
            return RiskLevel.HIGH

        # Medium risk if one sensitive category
        if len(categories) == 1:
            return RiskLevel.MEDIUM

        # Low risk otherwise
        return RiskLevel.LOW

    def _determine_routing(
        self,
        strategic_matches: int,
        tactical_matches: int,
        query: str
    ) -> tuple[ModelChoice, Optional[ModelChoice], List[str]]:
        """
        Determine primary and secondary model routing.

        Returns:
            Tuple of (primary_model, secondary_model, reasons)
        """
        reasons = []

        # Strong strategic preference
        if strategic_matches > tactical_matches:
            reasons.append(
                f"Query matches {strategic_matches} strategic pattern(s): "
                "routing to Claude for architecture/security/analysis"
            )
            return ModelChoice.CLAUDE, ModelChoice.GPT5, reasons

        # Strong tactical preference
        if tactical_matches > strategic_matches:
            reasons.append(
                f"Query matches {tactical_matches} tactical pattern(s): "
                "routing to GPT-5 for implementation/debugging/code generation"
            )
            return ModelChoice.GPT5, ModelChoice.CLAUDE, reasons

        # Equal or no matches - both models suitable
        if strategic_matches == tactical_matches:
            if strategic_matches > 0:
                reasons.append(
                    f"Query matches both strategic and tactical patterns: "
                    "both models suitable"
                )
            else:
                reasons.append("General query: both models suitable")
            return ModelChoice.BOTH, None, reasons

        # Fallback
        reasons.append("No specific patterns matched: both models suitable")
        return ModelChoice.BOTH, None, reasons

    def _requires_approval(
        self,
        categories: Set[SensitiveCategory],
        risk_level: RiskLevel
    ) -> bool:
        """Determine if human approval is required."""
        # Always require approval for high risk
        if risk_level == RiskLevel.HIGH:
            return True

        # Require approval if any sensitive category detected
        if categories:
            return True

        return False

    def _calculate_confidence(
        self,
        strategic_matches: int,
        tactical_matches: int
    ) -> float:
        """
        Calculate confidence score for the routing decision.

        Returns:
            Float between 0.0 and 1.0
        """
        total_matches = strategic_matches + tactical_matches

        # No matches = low confidence (0.5)
        if total_matches == 0:
            return 0.5

        # High difference = high confidence
        diff = abs(strategic_matches - tactical_matches)

        # Scale confidence: 0.6 (no diff) to 1.0 (high diff)
        confidence = 0.6 + min(diff * 0.1, 0.4)

        return min(confidence, 1.0)
