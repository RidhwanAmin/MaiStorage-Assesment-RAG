"""
Query Complexity Analyzer for Hybrid RAG Mode Selection.

This module analyzes query complexity to determine whether to use
Traditional RAG or Agentic RAG.
"""

import re
from typing import Optional
from dataclasses import dataclass


@dataclass
class QueryComplexity:
    """Query complexity analysis result."""
    score: int  # 0-100, higher = more complex
    use_agentic: bool  # Whether to use agentic RAG
    reasoning: str  # Explanation of decision
    detected_patterns: list[str]  # Patterns that triggered complexity


class QueryComplexityAnalyzer:
    """
    Analyzes query complexity to determine optimal RAG mode.

    Scoring system (0-100):
    - 0-30: Simple queries → Traditional RAG
    - 31-50: Medium complexity → Traditional RAG (unless patterns suggest otherwise)
    - 51-100: Complex queries → Agentic RAG
    """

    # Patterns that strongly suggest agentic RAG (high weight)
    AGENTIC_PATTERNS_HIGH = [
        (r'\b(compare|contrast)\b.*\b(and|with|versus|vs)\b', 25, 'Comparison query'),
        (r'\b(difference|differences)\s+between\b', 25, 'Difference analysis'),
        (r'\b(relationship|correlation)\s+between\b', 20, 'Relationship analysis'),
        (r'\b(analyze|analysis)\b.*\b(trend|pattern|data)\b', 20, 'Complex analysis'),
        (r'\b(why|how)\b.*\b(why|how)\b', 20, 'Multiple causal questions'),
        (r'\b(both|all|multiple)\b.*\b(sources?|documents?|files?)\b', 20, 'Multi-source query'),
    ]

    # Patterns that suggest agentic RAG (medium weight)
    AGENTIC_PATTERNS_MEDIUM = [
        (r'\b(summarize|summary)\b.*\b(across|from|all)\b', 15, 'Cross-document summary'),
        (r'\b(find|identify|locate)\b.*\b(all|every|each)\b', 15, 'Exhaustive search'),
        (r'\b(combine|merge|integrate)\b.*\b(information|data)\b', 15, 'Information synthesis'),
        (r'\b(explain|describe)\b.*\b(detail|thoroughly|comprehensive)', 15, 'Detailed explanation'),
        (r'\b(list|enumerate)\b.*\b(all|every)\b', 10, 'Comprehensive list'),
    ]

    # Patterns that suggest traditional RAG (negative weight)
    TRADITIONAL_PATTERNS = [
        (r'^\s*what\s+(is|are|was|were)\b', -10, 'Simple definition'),
        (r'^\s*who\s+(is|are|was|were)\b', -10, 'Simple identity'),
        (r'^\s*when\s+(is|are|was|were|did)\b', -10, 'Simple temporal'),
        (r'^\s*where\s+(is|are|was|were)\b', -10, 'Simple location'),
        (r'\b(yes|no)\b.*\bquestion\b', -15, 'Binary question'),
    ]

    # Complexity indicators (additive scoring)
    COMPLEXITY_INDICATORS = [
        (r'\?.*\?', 10, 'Multiple questions'),
        (r'\b(step|steps|process|procedure)\b', 5, 'Process-oriented'),
        (r'\b(criteria|requirements|conditions)\b', 5, 'Multiple criteria'),
        (r'\b(including|such as|for example)\b', 3, 'Requires examples'),
        (r'\b(also|additionally|furthermore|moreover)\b', 5, 'Multi-part query'),
    ]

    def __init__(self, complexity_threshold: int = 35):
        """
        Initialize analyzer.

        Args:
            complexity_threshold: Score threshold for agentic RAG (default 35)
        """
        self.complexity_threshold = complexity_threshold

    def analyze(self, query: str, conversation_history: Optional[list] = None) -> QueryComplexity:
        """
        Analyze query complexity.

        Args:
            query: The user query to analyze
            conversation_history: Optional conversation history for context

        Returns:
            QueryComplexity object with scoring and recommendation
        """
        score = 0
        detected_patterns = []
        query_lower = query.lower()

        # Base complexity from query length
        word_count = len(query.split())
        if word_count > 30:
            score += 10
            detected_patterns.append(f'Long query ({word_count} words)')
        elif word_count > 20:
            score += 5
            detected_patterns.append(f'Medium-length query ({word_count} words)')

        # Check high-weight agentic patterns
        for pattern, weight, description in self.AGENTIC_PATTERNS_HIGH:
            if re.search(pattern, query_lower, re.IGNORECASE):
                score += weight
                detected_patterns.append(description)

        # Check medium-weight agentic patterns
        for pattern, weight, description in self.AGENTIC_PATTERNS_MEDIUM:
            if re.search(pattern, query_lower, re.IGNORECASE):
                score += weight
                detected_patterns.append(description)

        # Check traditional patterns (reduces score)
        for pattern, weight, description in self.TRADITIONAL_PATTERNS:
            if re.search(pattern, query_lower, re.IGNORECASE):
                score += weight  # Weight is negative
                detected_patterns.append(description)

        # Check complexity indicators
        for pattern, weight, description in self.COMPLEXITY_INDICATORS:
            if re.search(pattern, query_lower, re.IGNORECASE):
                score += weight
                detected_patterns.append(description)

        # Conversation context analysis
        if conversation_history and len(conversation_history) > 2:
            # Multi-turn conversations might benefit from agentic RAG
            score += 5
            detected_patterns.append(f'Multi-turn conversation ({len(conversation_history)} turns)')

        # Ensure score is within bounds
        score = max(0, min(100, score))

        # Decision
        use_agentic = score >= self.complexity_threshold

        # Generate reasoning
        if use_agentic:
            reasoning = f"Complex query (score: {score}/{self.complexity_threshold}). Agentic RAG recommended for multi-step retrieval."
        else:
            reasoning = f"Simple query (score: {score}/{self.complexity_threshold}). Traditional RAG sufficient."

        return QueryComplexity(
            score=score,
            use_agentic=use_agentic,
            reasoning=reasoning,
            detected_patterns=detected_patterns
        )

    def should_use_agentic(
        self,
        query: str,
        conversation_history: Optional[list] = None,
        user_override: Optional[bool] = None
    ) -> tuple[bool, str]:
        """
        Determine if agentic RAG should be used.

        Args:
            query: The user query
            conversation_history: Optional conversation history
            user_override: User's explicit preference (overrides auto-detection)

        Returns:
            Tuple of (use_agentic: bool, reasoning: str)
        """
        # User override takes precedence
        if user_override is not None:
            reasoning = "User explicitly requested " + ("agentic" if user_override else "traditional") + " RAG mode"
            return user_override, reasoning

        # Auto-detect based on complexity
        analysis = self.analyze(query, conversation_history)
        return analysis.use_agentic, analysis.reasoning


# Global analyzer instance
query_analyzer = QueryComplexityAnalyzer()
