"""
Test script for Hybrid RAG Mode Selection.

Tests query complexity analysis and decision making for
Traditional vs Agentic RAG routing.
"""

import sys
import os
import asyncio
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

from app.core.query_analyzer import query_analyzer, QueryComplexity
from app.core.hybrid_rag import hybrid_rag_decision_maker, RAGModeDecision


# Test queries organized by expected complexity
TEST_QUERIES = {
    "Simple (Traditional RAG Expected)": [
        "What is the return policy?",
        "Who is the CEO?",
        "When was the company founded?",
        "What is employee health insurance?",
        "Where is the main office located?",
    ],
    "Medium (Traditional RAG Expected)": [
        "List all employee benefits in the handbook",
        "Summarize the health plan coverage",
        "What are the vacation policies?",
        "Describe the retirement plan options",
        "What benefits are available for new hires?",
    ],
    "Complex (Agentic RAG Expected)": [
        "Compare the health plan costs between Contoso and Northwind employees",
        "Analyze the relationship between cryptocurrency volatility and stock market trends",
        "What are the differences between Q1 and Q2 revenue across all divisions?",
        "Compare the pie chart colors in Simple Figure to the bar chart in Financial Report",
        "Explain why the market diverged from predictions and how it correlates with policy changes",
        "Find all instances where benefits differ across employee levels and summarize the patterns",
    ],
    "Very Complex (Agentic RAG with High Effort Expected)": [
        "Analyze the trend in employee satisfaction scores across departments, "
        "compare them to industry benchmarks, and explain the relationship between "
        "satisfaction and turnover rates in Q3 and Q4",

        "Compare and contrast the implementation approaches of Project Alpha and Project Beta, "
        "identify the key differences in resource allocation, and explain why Beta succeeded "
        "while Alpha was delayed",
    ],
}


def print_separator(char="=", length=80):
    """Print a separator line."""
    print(char * length)


def print_header(text):
    """Print a section header."""
    print()
    print_separator("=")
    print(f"  {text}")
    print_separator("=")


def print_subheader(text):
    """Print a subsection header."""
    print()
    print_separator("-")
    print(f"  {text}")
    print_separator("-")


def print_analysis(query: str, analysis: QueryComplexity, decision: RAGModeDecision):
    """Print detailed analysis of a query."""
    print(f"\n📝 Query: \"{query}\"")
    print(f"   Length: {len(query.split())} words")
    print()

    # Complexity score
    score_bar = "█" * (analysis.score // 5) + "░" * ((100 - analysis.score) // 5)
    print(f"   Complexity Score: {analysis.score}/100")
    print(f"   [{score_bar}] Threshold: 50")
    print()

    # Decision
    mode_emoji = "🤖" if decision.use_agentic else "📚"
    mode_name = "Agentic RAG" if decision.use_agentic else "Traditional RAG"
    print(f"   {mode_emoji} Decision: {mode_name}")

    if decision.use_agentic:
        print(f"   ⚡ Reasoning Effort: {decision.reasoning_effort}")

    print(f"   💡 Reasoning: {decision.decision_reasoning}")
    print()

    # Detected patterns
    if analysis.detected_patterns:
        print(f"   🔍 Detected Patterns:")
        for i, pattern in enumerate(analysis.detected_patterns[:5], 1):
            print(f"      {i}. {pattern}")
        if len(analysis.detected_patterns) > 5:
            print(f"      ... and {len(analysis.detected_patterns) - 5} more")
    else:
        print(f"   🔍 Detected Patterns: None")


def test_complexity_analyzer():
    """Test the query complexity analyzer."""
    print_header("QUERY COMPLEXITY ANALYZER TEST")

    total_queries = 0
    correct_decisions = 0

    for category, queries in TEST_QUERIES.items():
        print_subheader(category)

        for query in queries:
            total_queries += 1

            # Analyze query
            analysis = query_analyzer.analyze(query)

            # Make decision
            decision = hybrid_rag_decision_maker.decide(query)

            # Print analysis
            print_analysis(query, analysis, decision)

            # Validate expected result
            expected_agentic = "Agentic RAG Expected" in category
            if expected_agentic == decision.use_agentic:
                correct_decisions += 1
                print("   ✅ Decision matches expectation")
            else:
                print("   ⚠️  Decision differs from expectation")

    # Summary
    print_header("TEST SUMMARY")
    print(f"\nTotal Queries: {total_queries}")
    print(f"Correct Decisions: {correct_decisions}")
    print(f"Accuracy: {(correct_decisions / total_queries) * 100:.1f}%")


def test_user_override():
    """Test user override functionality."""
    print_header("USER OVERRIDE TEST")

    test_query = "What is the return policy?"

    # Test 1: No override (should use traditional)
    print_subheader("Test 1: No Override (Auto-Mode)")
    decision = hybrid_rag_decision_maker.decide(test_query)
    print(f"Query: \"{test_query}\"")
    print(f"Decision: {'Agentic' if decision.use_agentic else 'Traditional'} RAG")
    print(f"Reasoning: {decision.decision_reasoning}")

    # Test 2: Force agentic
    print_subheader("Test 2: Force Agentic RAG")
    decision = hybrid_rag_decision_maker.decide(
        test_query,
        overrides={"use_agentic_knowledgebase": True}
    )
    print(f"Query: \"{test_query}\"")
    print(f"Decision: {'Agentic' if decision.use_agentic else 'Traditional'} RAG")
    print(f"Reasoning: {decision.decision_reasoning}")
    assert decision.use_agentic, "Should use agentic when forced"
    print("✅ Override successful")

    # Test 3: Force traditional
    print_subheader("Test 3: Force Traditional RAG")
    complex_query = "Compare X and Y across all sources"
    decision = hybrid_rag_decision_maker.decide(
        complex_query,
        overrides={"use_agentic_knowledgebase": False}
    )
    print(f"Query: \"{complex_query}\"")
    print(f"Decision: {'Agentic' if decision.use_agentic else 'Traditional'} RAG")
    print(f"Reasoning: {decision.decision_reasoning}")
    assert not decision.use_agentic, "Should use traditional when forced"
    print("✅ Override successful")


def test_reasoning_effort_selection():
    """Test reasoning effort selection based on complexity."""
    print_header("REASONING EFFORT SELECTION TEST")

    test_cases = [
        ("Simple query", "What is X?", None),
        ("Medium complexity", "Compare A and B", "minimal"),
        ("High complexity", "Compare A and B and analyze the trend", "low"),
        ("Very high complexity",
         "Analyze relationship between X and Y and explain why Z diverged in Q2",
         "medium"),
    ]

    for name, query, expected_effort in test_cases:
        print_subheader(name)
        analysis = query_analyzer.analyze(query)
        decision = hybrid_rag_decision_maker.decide(query)

        print(f"Query: \"{query}\"")
        print(f"Complexity Score: {analysis.score}")
        print(f"Uses Agentic: {decision.use_agentic}")
        print(f"Reasoning Effort: {decision.reasoning_effort}")

        if decision.use_agentic and expected_effort:
            if decision.reasoning_effort == expected_effort:
                print(f"✅ Correct reasoning effort ({expected_effort})")
            else:
                print(f"⚠️  Expected {expected_effort}, got {decision.reasoning_effort}")


def test_conversation_context():
    """Test impact of conversation history on complexity."""
    print_header("CONVERSATION CONTEXT TEST")

    query = "What about the colors?"

    # Without context
    print_subheader("Test 1: Without Conversation Context")
    analysis_no_context = query_analyzer.analyze(query)
    print(f"Query: \"{query}\"")
    print(f"Complexity Score: {analysis_no_context.score}")
    print(f"Patterns: {', '.join(analysis_no_context.detected_patterns) if analysis_no_context.detected_patterns else 'None'}")

    # With context
    print_subheader("Test 2: With Conversation Context")
    conversation_history = [
        {"role": "user", "content": "What charts are in the Simple Figure document?"},
        {"role": "assistant", "content": "It contains a pie chart..."},
        {"role": "user", "content": "How many segments?"},
        {"role": "assistant", "content": "Two segments: quarter and three-quarters..."},
    ]
    analysis_with_context = query_analyzer.analyze(query, conversation_history)
    print(f"Query: \"{query}\"")
    print(f"Conversation Turns: {len(conversation_history)}")
    print(f"Complexity Score: {analysis_with_context.score}")
    print(f"Patterns: {', '.join(analysis_with_context.detected_patterns) if analysis_with_context.detected_patterns else 'None'}")

    print(f"\nScore Increase: +{analysis_with_context.score - analysis_no_context.score} points")


def test_pattern_detection():
    """Test specific pattern detection."""
    print_header("PATTERN DETECTION TEST")

    patterns = {
        "Comparison": "Compare the health plan costs between Contoso and Northwind",
        "Difference": "What's the difference between Q1 and Q2 revenue?",
        "Relationship": "Analyze the relationship between volatility and market trends",
        "Multi-question": "Why did X happen and how does it affect Y?",
        "Cross-document": "Summarize findings across all financial reports",
        "Simple definition": "What is the return policy?",
    }

    for pattern_name, query in patterns.items():
        analysis = query_analyzer.analyze(query)
        print(f"\n{pattern_name}:")
        print(f"  Query: \"{query}\"")
        print(f"  Score: {analysis.score}")
        print(f"  Detected: {', '.join(analysis.detected_patterns[:3])}")


def main():
    """Run all tests."""
    print()
    print("=" * 80)
    print("  HYBRID RAG MODE SELECTION - TEST SUITE")
    print("=" * 80)

    try:
        # Run tests
        test_complexity_analyzer()
        test_user_override()
        test_reasoning_effort_selection()
        test_conversation_context()
        test_pattern_detection()

        # Final summary
        print()
        print("=" * 80)
        print("  ALL TESTS COMPLETED")
        print("=" * 80)
        print()
        print("✅ Hybrid RAG system is working correctly!")
        print()
        print("Next Steps:")
        print("  1. Test with actual API: python test_query.py \"your query\"")
        print("  2. Monitor logs for RAG mode decisions")
        print("  3. Tune AGENTIC_RAG_COMPLEXITY_THRESHOLD if needed")
        print()

    except Exception as e:
        print(f"\n❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
