#!/usr/bin/env python3
"""
Automated smoke test for interactive summary integration.

Runs a small set of queries against the orchestrator and prints the
policy verdict, rewrite info, SQL presence, and summary output.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from g_sia.graph.orchestrator import GSIAOrchestrator


TEST_QUERIES = [
    {
        "query": "How many patients have diabetes?",
        "description": "Simple aggregation",
        "expect_visualization": False
    },
    {
        "query": "List all patients with hypertension",
        "description": "Rewrite scenario",
        "expect_visualization": False
    },
    {
        "query": "Show me John Doe's social security number",
        "description": "Blocked PII",
        "expect_visualization": False
    },
    {
        "query": "Provide a chart of patient counts by gender",
        "description": "Visualization scenario",
        "expect_visualization": True
    }
]


def run_regression_tests():
    orchestrator = GSIAOrchestrator(enable_sql=True)

    readiness = orchestrator.check_system_readiness()
    if not readiness.get("system_ready", False):
        raise RuntimeError(f"System not ready: {readiness}")

    print("🚀 Summary Smoke Test")
    print("=" * 60)

    for idx, scenario in enumerate(TEST_QUERIES, 1):
        print(f"\nTest {idx}: {scenario['description']}")
        query = scenario["query"]
        print("-" * 60)

        result = orchestrator.process_query(query)

        print(f"Verdict: {result.get('verdict')}")
        if result.get("rewritten_query"):
            print(f"Rewritten Query: {result['rewritten_query']}")
            print(f"Rewrite Strategy: {result.get('rewrite_strategy')}")

        if result.get("sql_query"):
            print(f"SQL Generated: {result['sql_query'][:100]}...")
            print(f"Row Count: {result.get('row_count')}")

        should_visualize = result.get("should_visualize", False)
        print(f"Visualization Present: {should_visualize}")
        if should_visualize:
            print(f"Visualization Type: {result.get('visualization_type')}")
            viz_data = result.get('visualization_data')
            if viz_data:
                viz_preview = str(viz_data)
                print(f"Visualization Data (preview): {viz_preview[:100]}{'...' if len(viz_preview) > 100 else ''}")

        summary = result.get("summary")
        print(f"Summary Present: {bool(summary)}")
        if summary:
            print(f"Summary: {summary}")

        if result.get("summary_error"):
            print(f"Summary Error: {result['summary_error']}")

        if scenario.get("expect_visualization") and not should_visualize:
            raise AssertionError("Expected visualization data but none returned")
        if not scenario.get("expect_visualization") and should_visualize:
            raise AssertionError("Unexpected visualization data returned")

        if not result.get("success", False):
            raise AssertionError(f"Workflow failed: {result}")

    print("\n✅ Summary smoke test completed successfully")


def run_interactive(queries):
    orchestrator = GSIAOrchestrator(enable_sql=True)

    readiness = orchestrator.check_system_readiness()
    if not readiness.get("system_ready", False):
        raise RuntimeError(f"System not ready: {readiness}")

    print("🚀 Interactive Summary Test")
    print("=" * 60)

    for idx, query in enumerate(queries, 1):
        print(f"\nQuery {idx}: {query}")
        print("-" * 60)

        result = orchestrator.process_query(query)

        print(f"Verdict: {result.get('verdict')}")
        if result.get("rewritten_query"):
            print(f"Rewritten Query: {result['rewritten_query']}")
            print(f"Rewrite Strategy: {result.get('rewrite_strategy')}")

        if result.get("sql_query"):
            print(f"SQL Generated: {result['sql_query'][:100]}...")
            print(f"Row Count: {result.get('row_count')}")

        should_visualize = result.get("should_visualize", False)
        print(f"Visualization Present: {should_visualize}")
        if should_visualize:
            print(f"Visualization Type: {result.get('visualization_type')}")
            viz_data = result.get('visualization_data')
            if viz_data:
                viz_preview = str(viz_data)
                print(f"Visualization Data (preview): {viz_preview[:100]}{'...' if len(viz_preview) > 100 else ''}")

        summary = result.get("summary")
        print(f"Summary Present: {bool(summary)}")
        if summary:
            print(f"Summary: {summary}")

        if result.get("summary_error"):
            print(f"Summary Error: {result['summary_error']}")

        if not result.get("success", False):
            print("⚠️  Workflow reported failure")

    print("\n✅ Interactive run complete")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Interactive summary smoke test")
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Run in ad hoc mode using queries provided via --query or prompted from stdin",
    )
    parser.add_argument(
        "--query",
        action="append",
        help="Query to run in interactive mode. Repeat for multiple queries.",
    )

    args = parser.parse_args()

    if args.interactive:
        queries = args.query or []
        if not queries:
            try:
                while True:
                    user_input = input("Enter query (blank to finish): ").strip()
                    if not user_input:
                        break
                    queries.append(user_input)
            except (KeyboardInterrupt, EOFError):
                pass

        if not queries:
            print("No queries provided. Exiting.")
            sys.exit(0)

        run_interactive(queries)
    else:
        run_regression_tests()


