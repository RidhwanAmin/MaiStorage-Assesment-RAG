"""
Hybrid RAG Mode Selection Logic.

This module implements the decision logic for choosing between
Traditional RAG and Agentic RAG based on query complexity,
user preferences, and system configuration.
"""

import logging
from typing import Optional, Dict, Any
from dataclasses import dataclass

from app.core.config import settings
from app.core.query_analyzer import query_analyzer, QueryComplexity

logger = logging.getLogger(__name__)


@dataclass
class RAGModeDecision:
    """Decision result for RAG mode selection."""
    use_agentic: bool
    reasoning_effort: Optional[str]  # minimal | low | medium (for agentic mode)
    use_web_source: bool
    use_sharepoint_source: bool
    decision_reasoning: str
    complexity_analysis: Optional[QueryComplexity]


class HybridRAGDecisionMaker:
    """
    Makes intelligent decisions about when to use Traditional vs Agentic RAG.

    Decision Priority:
    1. User explicit override (highest priority)
    2. System configuration (if agentic disabled, always traditional)
    3. Query complexity analysis (auto-mode)
    """

    def __init__(self):
        """Initialize decision maker."""
        self.enabled = settings.ENABLE_AGENTIC_RAG
        self.auto_mode = settings.AGENTIC_RAG_AUTO_MODE
        self.default_reasoning_effort = settings.AGENTIC_RAG_DEFAULT_REASONING_EFFORT
        self.complexity_threshold = settings.AGENTIC_RAG_COMPLEXITY_THRESHOLD

    def decide(
        self,
        query: str,
        conversation_history: Optional[list] = None,
        overrides: Optional[Dict[str, Any]] = None,
    ) -> RAGModeDecision:
        """
        Decide which RAG mode to use.

        Args:
            query: The user query
            conversation_history: Optional conversation history
            overrides: Optional user overrides from request context

        Returns:
            RAGModeDecision with mode and configuration
        """
        overrides = overrides or {}
        complexity_analysis = None

        # Priority 1: User explicit override
        if "use_agentic_knowledgebase" in overrides:
            use_agentic = bool(overrides["use_agentic_knowledgebase"])
            reasoning = f"User explicitly requested {'agentic' if use_agentic else 'traditional'} RAG mode"

            logger.info(f"RAG Mode Decision: {reasoning}")

            return self._build_decision(
                use_agentic=use_agentic,
                reasoning_effort=overrides.get("retrieval_reasoning_effort", self.default_reasoning_effort),
                use_web_source=overrides.get("use_web_source", settings.AGENTIC_RAG_ENABLE_WEB_SOURCE),
                use_sharepoint_source=overrides.get("use_sharepoint_source", settings.AGENTIC_RAG_ENABLE_SHAREPOINT_SOURCE),
                decision_reasoning=reasoning,
                complexity_analysis=None,
            )

        # Priority 2: System configuration - agentic RAG disabled
        if not self.enabled:
            reasoning = "Agentic RAG is disabled in system configuration (ENABLE_AGENTIC_RAG=false)"
            logger.info(f"RAG Mode Decision: {reasoning}")

            return self._build_decision(
                use_agentic=False,
                reasoning_effort=None,
                use_web_source=False,
                use_sharepoint_source=False,
                decision_reasoning=reasoning,
                complexity_analysis=None,
            )

        # Priority 3: Auto-mode query complexity analysis
        if self.auto_mode:
            complexity_analysis = query_analyzer.analyze(query, conversation_history)

            reasoning = f"Auto-mode: {complexity_analysis.reasoning}"
            logger.info(f"RAG Mode Decision: {reasoning}")
            logger.info(f"  - Complexity Score: {complexity_analysis.score}/{self.complexity_threshold}")
            logger.info(f"  - Detected Patterns: {', '.join(complexity_analysis.detected_patterns) if complexity_analysis.detected_patterns else 'None'}")

            return self._build_decision(
                use_agentic=complexity_analysis.use_agentic,
                reasoning_effort=self._select_reasoning_effort(complexity_analysis.score),
                use_web_source=settings.AGENTIC_RAG_ENABLE_WEB_SOURCE if complexity_analysis.use_agentic else False,
                use_sharepoint_source=settings.AGENTIC_RAG_ENABLE_SHAREPOINT_SOURCE if complexity_analysis.use_agentic else False,
                decision_reasoning=reasoning,
                complexity_analysis=complexity_analysis,
            )

        # Default: Use traditional RAG if auto-mode disabled
        reasoning = "Auto-mode disabled (AGENTIC_RAG_AUTO_MODE=false), using traditional RAG by default"
        logger.info(f"RAG Mode Decision: {reasoning}")

        return self._build_decision(
            use_agentic=False,
            reasoning_effort=None,
            use_web_source=False,
            use_sharepoint_source=False,
            decision_reasoning=reasoning,
            complexity_analysis=None,
        )

    def _select_reasoning_effort(self, complexity_score: int) -> str:
        """
        Select reasoning effort level based on complexity score.

        Args:
            complexity_score: Query complexity score (0-100)

        Returns:
            Reasoning effort level: minimal | low | medium
        """
        if complexity_score >= 75:
            return "medium"  # Very complex queries
        elif complexity_score >= 60:
            return "low"  # Moderately complex
        else:
            return "minimal"  # Just above threshold

    def _build_decision(
        self,
        use_agentic: bool,
        reasoning_effort: Optional[str],
        use_web_source: bool,
        use_sharepoint_source: bool,
        decision_reasoning: str,
        complexity_analysis: Optional[QueryComplexity],
    ) -> RAGModeDecision:
        """Build RAGModeDecision object."""
        return RAGModeDecision(
            use_agentic=use_agentic,
            reasoning_effort=reasoning_effort if use_agentic else None,
            use_web_source=use_web_source and use_agentic,  # Only enable if agentic
            use_sharepoint_source=use_sharepoint_source and use_agentic,
            decision_reasoning=decision_reasoning,
            complexity_analysis=complexity_analysis,
        )

    def get_overrides_for_decision(self, decision: RAGModeDecision) -> Dict[str, Any]:
        """
        Convert decision to overrides dictionary for approach.run().

        Args:
            decision: RAGModeDecision object

        Returns:
            Dictionary of overrides
        """
        overrides = {
            "use_agentic_knowledgebase": decision.use_agentic,
        }

        if decision.use_agentic:
            overrides["retrieval_reasoning_effort"] = decision.reasoning_effort
            overrides["use_web_source"] = decision.use_web_source
            overrides["use_sharepoint_source"] = decision.use_sharepoint_source

        return overrides


# Global decision maker instance
hybrid_rag_decision_maker = HybridRAGDecisionMaker()
