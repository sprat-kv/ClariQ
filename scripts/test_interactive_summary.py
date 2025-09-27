#!/usr/bin/env python3
"""
Automated smoke test for interactive summary integration.

Runs a small set of queries against the orchestrator and prints the
policy verdict, rewrite info, SQL presence, and summary output.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from g_sia.graph.orchestrator import GSIAOrchestrator


TEST_QUERIES = [
    "How many patients have diabetes?",  # ALLOW
    "List all patients with hypertension",  # REWRITE expected
    "Show me John Doe's social security number"  # BLOCK expected
]


def run_test():
    orchestrator = GSIAOrchestrator(enable_sql=True)

    readiness = orchestrator.check_system_readiness()
    if not readiness.get("system_ready", False):
        raise RuntimeError(f"System not ready: {readiness}")

    print("🚀 Summary Smoke Test")
    print("=" * 60)

    for idx, query in enumerate(TEST_QUERIES, 1):
        print(f"\nTest {idx}: {query}")
        print("-" * 60)

        result = orchestrator.process_query(query)

        print(f"Verdict: {result.get('verdict')}")
        if result.get("rewritten_query"):
            print(f"Rewritten Query: {result['rewritten_query']}")
            print(f"Rewrite Strategy: {result.get('rewrite_strategy')}")

        if result.get("sql_query"):
            print(f"SQL Generated: {result['sql_query'][:100]}...")
            print(f"Row Count: {result.get('row_count')}")

        summary = result.get("summary")
        print(f"Summary Present: {bool(summary)}")
        if summary:
            print(f"Summary: {summary}")

        if result.get("summary_error"):
            print(f"Summary Error: {result['summary_error']}")

        if not result.get("success", False):
            raise AssertionError(f"Workflow failed: {result}")

    print("\n✅ Summary smoke test completed successfully")


if __name__ == "__main__":
    run_test()


