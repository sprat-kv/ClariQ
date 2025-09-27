#!/usr/bin/env python3
"""
Interactive test script for G-SIA orchestrator.

This script allows you to manually test queries and see detailed output
from each agent in the LangGraph workflow.
"""

import os
import sys
import json
import logging
from pprint import pformat
from pathlib import Path
from typing import Dict, Any
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from g_sia.graph.orchestrator import GSIAOrchestrator
from g_sia.agents.policy_agent_simple import PolicyAgent
from g_sia.agents.query_rewriter_simple import QueryRewriter
from g_sia.agents.sql_agent_simple import SQLAgent

# Configure logging to show agent details
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class InteractiveTester:
    """Interactive tester for G-SIA orchestrator with detailed agent output."""
    
    def __init__(self):
        """Initialize the interactive tester."""
        self.orchestrator = None
        self.policy_agent = None
        self.query_rewriter = None
        self.sql_agent = None
        self.session_history = []
        
    def _print_formatted_output(self, label: str, value: Any, indent: str = "   ") -> None:
        """Pretty-print structured output without truncation."""
        if value is None:
            return

        print(f"{indent}{label}:")
        formatted = pformat(value, indent=4, compact=False)
        for line in formatted.splitlines():
            print(f"{indent}  {line}")

    def initialize_system(self) -> bool:
        """Initialize the G-SIA orchestrator and individual agents."""
        print("🚀 Initializing G-SIA Interactive Test System")
        print("=" * 60)
        
        try:
            # Initialize orchestrator
            print("📊 Setting up orchestrator...")
            self.orchestrator = GSIAOrchestrator(enable_sql=True)
            
            # Initialize individual agents for detailed testing
            print("🤖 Setting up individual agents...")
            self.policy_agent = PolicyAgent()
            self.query_rewriter = QueryRewriter()
            self.sql_agent = SQLAgent()
            
            # Check system readiness
            readiness = self.orchestrator.check_system_readiness()
            
            print(f"\n✅ System Ready: {'YES' if readiness['system_ready'] else 'NO'}")
            print("Component Status:")
            for component, ready in readiness.items():
                if component != "system_ready":
                    status = "✅" if ready else "❌"
                    print(f"  {component}: {status}")
            
            if not readiness['system_ready']:
                print("\n⚠️  Some components are not ready. Manual testing may be limited.")
                return False
                
            print(f"\n🎉 G-SIA Interactive Test System initialized successfully!")
            return True
            
        except Exception as e:
            print(f"❌ Failed to initialize system: {e}")
            return False
    
    def test_individual_agents(self, query: str) -> Dict[str, Any]:
        """Test individual agents separately to show detailed output."""
        print(f"\n🔍 Testing Individual Agents")
        print("=" * 50)
        
        results = {}
        
        # Test Policy Agent
        print(f"\n1️⃣ Policy Agent Analysis:")
        print("-" * 30)
        try:
            if self.policy_agent.is_ready():
                policy_result = self.policy_agent.get_policy_verdict(query)
                results['policy'] = policy_result
                
                print(f"   Verdict: {policy_result.get('verdict', 'UNKNOWN')}")
                print(f"   Risk Level: {policy_result.get('risk_level', 'UNKNOWN')}")
                print(f"   Confidence: {policy_result.get('confidence_score', 0):.2f}")
                
                reasoning = policy_result.get('reasoning', '')
                if reasoning:
                    print(f"   Reasoning: {reasoning[:150]}...")
                
                if policy_result.get('suggested_modifications'):
                    print(f"   Suggestions: {policy_result['suggested_modifications'][:100]}...")
                    
                if policy_result.get('violated_policies'):
                    print(f"   Violations: {policy_result['violated_policies']}")
                    
            else:
                print("   ❌ Policy Agent not ready")
                results['policy'] = {"error": "Not ready"}
                
        except Exception as e:
            print(f"   ❌ Policy Agent error: {e}")
            results['policy'] = {"error": str(e)}
        
        # Test Query Rewriter (if needed)
        if results.get('policy', {}).get('verdict') == 'REWRITE':
            print(f"\n2️⃣ Query Rewriter Analysis:")
            print("-" * 30)
            try:
                rewrite_result = self.query_rewriter.rewrite_query(
                    query,
                    violations=results['policy'].get('violated_policies', []),
                    requirements=results['policy'].get('compliance_requirements', ['HIPAA', 'GDPR', 'CCPA'])
                )
                results['rewriter'] = rewrite_result
                
                if rewrite_result.get('success'):
                    print(f"   ✅ Rewrite successful")
                    print(f"   Original: {query}")
                    print(f"   Rewritten: {rewrite_result.get('rewritten_query', 'N/A')}")
                    print(f"   Strategy: {rewrite_result.get('rewrite_strategy', 'N/A')}")
                    print(f"   Changes: {rewrite_result.get('changes_made', [])}")
                else:
                    print(f"   ❌ Rewrite failed: {rewrite_result.get('error', 'Unknown error')}")
                    
            except Exception as e:
                print(f"   ❌ Query Rewriter error: {e}")
                results['rewriter'] = {"error": str(e)}
        else:
            print(f"\n2️⃣ Query Rewriter: Skipped (verdict: {results.get('policy', {}).get('verdict', 'UNKNOWN')})")
        
        # Test SQL Agent (if query should proceed)
        policy_verdict = results.get('policy', {}).get('verdict', 'UNKNOWN')
        if policy_verdict in ['ALLOW', 'REWRITE']:
            print(f"\n3️⃣ SQL Agent Analysis:")
            print("-" * 30)
            try:
                # Use rewritten query if available, otherwise original
                sql_query = query
                if results.get('rewriter', {}).get('success'):
                    sql_query = results['rewriter']['rewritten_query']
                
                sql_result = self.sql_agent.process_query(sql_query)
                results['sql'] = sql_result
                
                if sql_result.get('success'):
                    print(f"   ✅ SQL generation successful")
                    print(f"   Query: {sql_query}")
                    self._print_formatted_output("Generated SQL", sql_result.get('generated_sql'))
                    print(f"   Rows returned: {sql_result.get('row_count', 0)}")
                    
                    if sql_result.get('data'):
                        self._print_formatted_output("Data", sql_result['data'])
                else:
                    print(f"   ❌ SQL generation failed: {sql_result.get('error', 'Unknown error')}")
                    
            except Exception as e:
                print(f"   ❌ SQL Agent error: {e}")
                results['sql'] = {"error": str(e)}
        else:
            print(f"\n3️⃣ SQL Agent: Skipped (verdict: {policy_verdict})")
        
        return results
    
    def test_full_workflow(self, query: str) -> Dict[str, Any]:
        """Test the complete LangGraph workflow."""
        print(f"\n🔄 Testing Complete LangGraph Workflow")
        print("=" * 50)
        
        try:
            start_time = datetime.now()
            result = self.orchestrator.process_query(query)
            end_time = datetime.now()
            
            print(f"\n📊 Workflow Results:")
            print("-" * 30)
            print(f"   Status: {result.get('status', 'unknown')}")
            print(f"   Success: {result.get('success', False)}")
            print(f"   Verdict: {result.get('verdict', 'UNKNOWN')}")
            print(f"   Workflow ID: {result.get('workflow_id', 'N/A')}")
            
            if result.get('rewritten_query'):
                print(f"   Rewritten Query: {result['rewritten_query']}")
                print(f"   Rewrite Strategy: {result.get('rewrite_strategy', 'N/A')}")
            
            if result.get('sql_query'):
                self._print_formatted_output("Generated SQL", result['sql_query'])
            
            if result.get('row_count') is not None:
                print(f"   Rows: {result['row_count']}")
            
            if result.get('data'):
                self._print_formatted_output("Data", result['data'])
            
            if result.get('reasoning'):
                print(f"   Reasoning: {result['reasoning'][:200]}...")

            if result.get('summary'):
                print(f"   Analyst Summary: {result['summary']}")
                if result.get('summary_model'):
                    print(f"   Summary Model: {result['summary_model']}")
                if result.get('summary_error') and not result.get('summary_success', True):
                    print(f"   Summary Error: {result['summary_error']}")

            if result.get('error'):
                print(f"   Error: {result['error']}")
            
            processing_time = result.get('processing_time')
            if processing_time:
                print(f"   Processing Time: {processing_time:.2f}s")
            else:
                manual_time = (end_time - start_time).total_seconds()
                print(f"   Processing Time: {manual_time:.2f}s")
            
            return result
            
        except Exception as e:
            print(f"   ❌ Workflow failed: {e}")
            return {"error": str(e), "success": False}
    
    def save_session_history(self):
        """Save the session history to a file."""
        if not self.session_history:
            return
            
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"interactive_test_session_{timestamp}.json"
        
        try:
            with open(filename, 'w') as f:
                json.dump(self.session_history, f, indent=2, default=str)
            print(f"\n💾 Session history saved to: {filename}")
        except Exception as e:
            print(f"❌ Failed to save session history: {e}")
    
    def run_interactive_session(self):
        """Run the interactive testing session."""
        if not self.initialize_system():
            print("❌ System initialization failed. Exiting.")
            return
        
        print(f"\n🎯 Interactive Testing Session Started")
        print("=" * 60)
        print("Commands:")
        print("  - Enter a query to test")
        print("  - Type 'help' for more commands")
        print("  - Type 'quit' or 'exit' to end session")
        print("  - Type 'history' to see session history")
        print("  - Type 'save' to save session history")
        print("=" * 60)
        
        while True:
            try:
                # Get user input
                print(f"\n" + "="*60)
                query = input("🤔 Enter your query (or command): ").strip()
                
                if not query:
                    continue
                
                # Handle commands
                if query.lower() in ['quit', 'exit', 'q']:
                    print("👋 Ending interactive session...")
                    break
                elif query.lower() == 'help':
                    self.show_help()
                    continue
                elif query.lower() == 'history':
                    self.show_history()
                    continue
                elif query.lower() == 'save':
                    self.save_session_history()
                    continue
                elif query.lower() == 'clear':
                    os.system('cls' if os.name == 'nt' else 'clear')
                    continue
                
                # Process the query
                print(f"\n🔍 Processing Query: '{query}'")
                print("=" * 60)
                
                # Test individual agents first
                individual_results = self.test_individual_agents(query)
                
                # Test full workflow
                workflow_result = self.test_full_workflow(query)
                
                # Store in session history
                session_entry = {
                    "timestamp": datetime.now().isoformat(),
                    "query": query,
                    "individual_results": individual_results,
                    "workflow_result": workflow_result,
                    "summary": workflow_result.get("summary")
                }
                self.session_history.append(session_entry)
                
                print(f"\n✅ Query processing completed!")
                
            except KeyboardInterrupt:
                print(f"\n\n👋 Session interrupted by user. Goodbye!")
                break
            except Exception as e:
                print(f"❌ Unexpected error: {e}")
                continue
        
        # Offer to save session
        if self.session_history:
            save_choice = input(f"\n💾 Save session history? (y/n): ").strip().lower()
            if save_choice in ['y', 'yes']:
                self.save_session_history()
        
        print(f"🎉 Interactive testing session completed!")
    
    def show_help(self):
        """Show help information."""
        print(f"\n📖 Help - Interactive Test Commands")
        print("=" * 50)
        print("🔍 Query Testing:")
        print("  - Just type your query and press Enter")
        print("  - Examples:")
        print("    'How many patients have diabetes?'")
        print("    'List all patients with hypertension'")
        print("    'Show me John Doe's medical records'")
        print("")
        print("🛠️  Commands:")
        print("  help     - Show this help message")
        print("  history  - Show queries from this session")
        print("  save     - Save session history to file")
        print("  clear    - Clear the screen")
        print("  quit/exit - End the session")
        print("")
        print("📊 Output Information:")
        print("  - Individual Agent Results: Detailed output from each agent")
        print("  - Workflow Results: Complete LangGraph orchestration")
        print("  - Processing times and success indicators")
        print("  - SQL queries and data samples")
    
    def show_history(self):
        """Show session history."""
        if not self.session_history:
            print("📝 No queries in session history yet.")
            return
        
        print(f"\n📝 Session History ({len(self.session_history)} queries)")
        print("=" * 50)
        
        for i, entry in enumerate(self.session_history, 1):
            timestamp = entry['timestamp'][:19].replace('T', ' ')
            query = entry['query'][:50] + "..." if len(entry['query']) > 50 else entry['query']
            
            workflow_success = entry['workflow_result'].get('success', False)
            verdict = entry['workflow_result'].get('verdict', 'UNKNOWN')
            summary = entry.get('summary')

            status = "✅" if workflow_success else "❌"
            print(f"  {i:2d}. [{timestamp}] {status} {verdict:7s} | {query}")
            if summary:
                print(f"      Summary: {summary}")


def main():
    """Run the interactive testing session."""
    print("🚀 G-SIA Interactive Test Script")
    print("=" * 60)
    print("This script allows you to manually test queries with the G-SIA orchestrator")
    print("and see detailed output from each agent in the workflow.")
    
    tester = InteractiveTester()
    tester.run_interactive_session()


if __name__ == "__main__":
    main()



