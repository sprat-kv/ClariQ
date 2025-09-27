#!/usr/bin/env python3
"""
Demo script showing how the interactive tester works.

This script runs a few example queries to demonstrate the detailed output
from each agent in the G-SIA workflow.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from scripts.interactive_test import InteractiveTester


def run_demo():
    """Run a demo with example queries."""
    print("🚀 G-SIA Interactive Test Demo")
    print("=" * 60)
    print("This demo shows how the interactive tester works with example queries.")
    
    # Initialize tester
    tester = InteractiveTester()
    if not tester.initialize_system():
        print("❌ System initialization failed. Exiting demo.")
        return
    
    # Demo queries
    demo_queries = [
        "How many patients have diabetes?",
        "List all patients with hypertension", 
        "Show me John Doe's social security number"
    ]
    
    print(f"\n🎯 Running Demo with {len(demo_queries)} Example Queries")
    print("=" * 60)
    
    for i, query in enumerate(demo_queries, 1):
        print(f"\n" + "="*80)
        print(f"📝 DEMO QUERY {i}/{len(demo_queries)}: '{query}'")
        print("="*80)
        
        # Test individual agents
        individual_results = tester.test_individual_agents(query)
        
        # Test full workflow
        workflow_result = tester.test_full_workflow(query)
        
        # Store in history
        from datetime import datetime
        session_entry = {
            "timestamp": datetime.now().isoformat(),
            "query": query,
            "individual_results": individual_results,
            "workflow_result": workflow_result
        }
        tester.session_history.append(session_entry)
        
        print(f"\n✅ Demo query {i} completed!")
        
        # Pause between queries
        if i < len(demo_queries):
            input("\nPress Enter to continue to next query...")
    
    # Show session summary
    print(f"\n📊 Demo Session Summary")
    print("=" * 60)
    tester.show_history()
    
    # Offer to save
    save_choice = input(f"\n💾 Save demo session history? (y/n): ").strip().lower()
    if save_choice in ['y', 'yes']:
        tester.save_session_history()
    
    print(f"\n🎉 Demo completed! You can now run the full interactive script with:")
    print(f"    uv run python scripts/interactive_test.py")


if __name__ == "__main__":
    run_demo()




