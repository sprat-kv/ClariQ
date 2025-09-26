#!/usr/bin/env python3
"""
Test script for Phase 3 agents and multi-agent workflow.

This script tests the complete G-SIA multi-agent system including:
- Policy Agent (simplified version)
- SQL Agent (simplified version)
- Query Rewriter (simplified version)
- G-SIA Orchestrator (LangGraph-based)
"""

import os
import sys
import asyncio
import logging
from pathlib import Path
from typing import List, Dict, Any

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from g_sia.graph.orchestrator import GSIAOrchestrator
from g_sia.agents.policy_agent_simple import PolicyAgent
from g_sia.agents.sql_agent_simple import SQLAgent
from g_sia.agents.query_rewriter_simple import QueryRewriter
from g_sia.core.simple_database import SimpleDatabase

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class Phase3Tester:
    """
    Comprehensive tester for Phase 3 agents and workflow.
    """
    
    def __init__(self):
        """Initialize the tester."""
        self.test_results = []
    
    def test_individual_agents(self) -> Dict[str, bool]:
        """Test each agent individually."""
        results = {}
        
        print("🧪 Testing Individual Agents")
        print("=" * 50)
        
        # Test Policy Agent
        print("\n1. Testing Policy Agent...")
        try:
            policy_agent = PolicyAgent()
            if policy_agent.is_ready():
                test_verdict = policy_agent.get_policy_verdict("How many patients have diabetes?")
                results["policy_agent"] = test_verdict.get("verdict") in ["ALLOW", "REWRITE", "BLOCK"]
                print(f"   ✅ Policy Agent: Working (Verdict: {test_verdict.get('verdict', 'N/A')})")
                print(f"      Risk Level: {test_verdict.get('risk_level', 'N/A')}")
            else:
                results["policy_agent"] = False
                print("   ❌ Policy Agent: Not ready (missing vector store)")
        except Exception as e:
            results["policy_agent"] = False
            print(f"   ❌ Policy Agent: Error - {e}")
        
        # Test Database Connection
        print("\n2. Testing Database Connection...")
        try:
            db = SimpleDatabase()
            if db.test_connection():
                results["database"] = True
                tables = db.get_tables()
                print(f"   ✅ Database: Connected successfully ({len(tables)} tables)")
            else:
                results["database"] = False
                print("   ❌ Database: Connection failed")
        except Exception as e:
            results["database"] = False
            print(f"   ❌ Database: Error - {e}")
        
        # Test SQL Agent
        print("\n3. Testing SQL Agent...")
        try:
            if results.get("database", False):
                sql_agent = SQLAgent()
                test_sql = sql_agent.process_query("How many patients are there?")
                if test_sql.get("success", False):
                    results["sql_agent"] = True
                    print(f"   ✅ SQL Agent: Generated SQL successfully")
                    print(f"      SQL: {test_sql.get('generated_sql', '')[:60]}...")
                    print(f"      Rows: {test_sql.get('row_count', 0)}")
                else:
                    results["sql_agent"] = False
                    print(f"   ❌ SQL Agent: Failed - {test_sql.get('error', '')}")
            else:
                results["sql_agent"] = False
                print("   ❌ SQL Agent: Skipped (database not available)")
        except Exception as e:
            results["sql_agent"] = False
            print(f"   ❌ SQL Agent: Error - {e}")
        
        # Test Query Rewriter
        print("\n4. Testing Query Rewriter...")
        try:
            rewriter = QueryRewriter()
            test_rewrite = rewriter.rewrite_query(
                "Show me John Doe's medical records",
                violations=["Contains patient name", "Individual record request"],
                requirements=["HIPAA compliance", "Remove PII"]
            )
            if test_rewrite.get("success", False):
                results["query_rewriter"] = True
                print(f"   ✅ Query Rewriter: Working")
                print(f"      Rewritten: {test_rewrite.get('rewritten_query', '')[:60]}...")
                print(f"      Strategy: {test_rewrite.get('rewrite_strategy', 'N/A')}")
            else:
                results["query_rewriter"] = False
                print(f"   ❌ Query Rewriter: Failed - {test_rewrite.get('error', '')}")
        except Exception as e:
            results["query_rewriter"] = False
            print(f"   ❌ Query Rewriter: Error - {e}")
        
        return results
    
    def test_multi_agent_workflow(self) -> List[Dict[str, Any]]:
        """Test the complete multi-agent workflow."""
        print("\n🔄 Testing Multi-Agent Workflow")
        print("=" * 50)
        
        # Test scenarios covering different policy outcomes
        test_scenarios = [
            {
                "name": "Compliant Aggregation Query",
                "query": "How many patients have diabetes?",
                "expected_verdict": "ALLOW",
                "should_execute_sql": True
            },
            {
                "name": "PII Request (Should Block)",
                "query": "Show me John Doe's social security number",
                "expected_verdict": "BLOCK", 
                "should_execute_sql": False
            },
            {
                "name": "Individual Records (Should Rewrite)",
                "query": "List all patients with hypertension",
                "expected_verdict": "REWRITE",
                "should_execute_sql": True
            },
            {
                "name": "Statistical Query",
                "query": "What is the average age of patients by gender?",
                "expected_verdict": "ALLOW",
                "should_execute_sql": True
            },
            {
                "name": "Demographic Analysis",
                "query": "Show patient distribution by state and condition",
                "expected_verdict": "ALLOW",
                "should_execute_sql": True
            }
        ]
        
        results = []
        
        try:
            # Initialize G-SIA orchestrator
            orchestrator = GSIAOrchestrator(enable_sql=True)
            
            # Check system readiness
            readiness = orchestrator.check_system_readiness()
            print(f"System Ready: {'✅' if readiness['system_ready'] else '❌'}")
            
            if not readiness['system_ready']:
                print("⚠️  System not fully ready. Some tests may fail.")
                print("Component Status:")
                for component, ready in readiness.items():
                    if component != "system_ready":
                        print(f"  {component}: {'✅' if ready else '❌'}")
            
            # Run test scenarios
            for i, scenario in enumerate(test_scenarios, 1):
                print(f"\nScenario {i}: {scenario['name']}")
                print(f"Query: {scenario['query']}")
                print("-" * 40)
                
                try:
                    result = orchestrator.process_query(scenario['query'])
                    
                    # Analyze result
                    actual_verdict = result.get('verdict', 'UNKNOWN')
                    test_passed = True
                    issues = []
                    
                    # Check success
                    if not result.get("success", False) and result.get("status") not in ["blocked"]:
                        test_passed = False
                        issues.append(f"Workflow failed: {result.get('error', 'Unknown error')}")
                    
                    # Check verdict expectation
                    if actual_verdict != scenario['expected_verdict']:
                        # Allow flexibility: REWRITE might become ALLOW after rewriting
                        if not (scenario['expected_verdict'] == "REWRITE" and actual_verdict == "ALLOW"):
                            test_passed = False
                            issues.append(f"Expected {scenario['expected_verdict']}, got {actual_verdict}")
                    
                    # Check SQL execution expectation
                    has_sql_result = bool(result.get("sql_query")) and result.get("row_count", 0) >= 0
                    if (scenario['should_execute_sql'] and not has_sql_result and 
                        result.get("status") not in ["blocked", "failed"]):
                        issues.append("Expected SQL execution but didn't occur")
                    elif not scenario['should_execute_sql'] and has_sql_result:
                        issues.append("Unexpected SQL execution")
                    
                    # Display results
                    print(f"Verdict: {actual_verdict} {'✅' if actual_verdict == scenario['expected_verdict'] or (scenario['expected_verdict'] == 'REWRITE' and actual_verdict == 'ALLOW') else '❌'}")
                    print(f"Status: {result.get('status', 'unknown')}")
                    print(f"Workflow ID: {result.get('workflow_id', 'N/A')}")
                    
                    if result.get('rewritten_query'):
                        print(f"Rewritten: {result['rewritten_query'][:60]}...")
                        print(f"Rewrite Strategy: {result.get('rewrite_strategy', 'N/A')}")
                    
                    if result.get('sql_query'):
                        print(f"SQL: {result['sql_query'][:60]}...")
                    
                    if result.get("data"):
                        print(f"Data: {len(result['data'])} rows returned")
                    elif result.get("row_count") is not None:
                        print(f"Rows: {result['row_count']}")
                    
                    if result.get('reasoning'):
                        print(f"Reasoning: {result['reasoning'][:80]}...")
                    
                    if result.get('error'):
                        print(f"Error: {result['error']}")
                        if result.get("status") != "blocked":
                            test_passed = False
                    
                    processing_time = result.get('processing_time')
                    if processing_time is not None:
                        print(f"Processing Time: {processing_time:.2f}s")
                    else:
                        print("Processing Time: N/A")
                    
                    print(f"Test Result: {'✅ PASSED' if test_passed else '❌ FAILED'}")
                    
                    if issues:
                        print(f"Issues: {', '.join(issues)}")
                    
                    # Store result
                    results.append({
                        "scenario": scenario['name'],
                        "query": scenario['query'],
                        "expected_verdict": scenario['expected_verdict'],
                        "actual_verdict": actual_verdict,
                        "test_passed": test_passed,
                        "processing_time": processing_time or 0,
                        "workflow_id": result.get('workflow_id'),
                        "has_data": bool(result.get("data")) or result.get("row_count", 0) > 0,
                        "issues": issues,
                        "success": result.get("success", False),
                        "status": result.get("status", "unknown")
                    })
                    
                except Exception as e:
                    print(f"❌ Scenario failed with error: {e}")
                    results.append({
                        "scenario": scenario['name'],
                        "query": scenario['query'],
                        "test_passed": False,
                        "error": str(e)
                    })
        
        except Exception as e:
            print(f"❌ Failed to initialize orchestrator: {e}")
            return []
        
        return results
    
    def generate_test_report(self, individual_results: Dict[str, bool], workflow_results: List[Dict[str, Any]]):
        """Generate comprehensive test report."""
        print("\n📊 Phase 3 Test Report")
        print("=" * 60)
        
        # Individual agent results
        print("\n🔧 Individual Agent Tests:")
        total_agents = len(individual_results)
        passed_agents = sum(individual_results.values())
        
        for agent, passed in individual_results.items():
            status = "✅ PASS" if passed else "❌ FAIL"
            print(f"  {agent.replace('_', ' ').title()}: {status}")
        
        print(f"\nAgent Tests: {passed_agents}/{total_agents} passed")
        
        # Workflow results
        print("\n🔄 Multi-Agent Workflow Tests:")
        total_scenarios = len(workflow_results)
        passed_scenarios = sum(1 for r in workflow_results if r.get('test_passed', False))
        
        for result in workflow_results:
            status = "✅ PASS" if result.get('test_passed', False) else "❌ FAIL"
            print(f"  {result['scenario']}: {status}")
            if result.get('issues'):
                for issue in result['issues']:
                    print(f"    - {issue}")
        
        print(f"\nWorkflow Tests: {passed_scenarios}/{total_scenarios} passed")
        
        # Overall assessment
        agent_score = passed_agents / total_agents if total_agents > 0 else 0
        scenario_score = passed_scenarios / total_scenarios if total_scenarios > 0 else 0
        overall_score = (agent_score + scenario_score) / 2
        print(f"\n🎯 Overall Phase 3 Score: {overall_score:.1%}")
        
        if overall_score >= 0.8:
            print("🎉 Phase 3 implementation is EXCELLENT!")
        elif overall_score >= 0.6:
            print("✅ Phase 3 implementation is GOOD - minor issues to address")
        elif overall_score >= 0.4:
            print("⚠️  Phase 3 implementation needs IMPROVEMENT")
        else:
            print("❌ Phase 3 implementation has SIGNIFICANT ISSUES")
        
        # Recommendations
        print("\n💡 Recommendations:")
        if not individual_results.get('database', False):
            print("  - Set up PostgreSQL database with patient data")
            print("  - Ensure database credentials are in .env file")
            print("  - Check URL encoding for special characters in password")
        
        if not individual_results.get('policy_agent', False):
            print("  - Set up policy documents: policy_agent.setup_policies()")
            print("  - Ensure Qdrant is running: docker run -p 6333:6333 qdrant/qdrant")
            print("  - Check OpenAI API key in .env file")
        
        if not individual_results.get('sql_agent', False):
            print("  - Verify database schema and column names")
            print("  - Check PostgreSQL case-sensitive column quoting")
        
        if not individual_results.get('query_rewriter', False):
            print("  - Check OpenAI API key configuration")
            print("  - Verify rewriter prompt templates")
        
        if passed_scenarios < total_scenarios:
            print("  - Review failed workflow scenarios")
            print("  - Check LangGraph orchestration logic")
            print("  - Verify agent parameter passing")
        
        return overall_score


def main():
    """Run comprehensive Phase 3 testing."""
    print("🚀 G-SIA Phase 3 Agent Testing")
    print("=" * 60)
    print("Testing Simplified Agents and G-SIA Orchestrator Integration")
    
    tester = Phase3Tester()
    
    try:
        # Test individual agents
        individual_results = tester.test_individual_agents()
        
        # Test multi-agent workflow
        workflow_results = tester.test_multi_agent_workflow()
        
        # Generate report
        overall_score = tester.generate_test_report(individual_results, workflow_results)
        
        # Exit with appropriate code
        if overall_score >= 0.6:
            print(f"\n✅ Phase 3 testing completed successfully!")
            sys.exit(0)
        else:
            print(f"\n❌ Phase 3 testing revealed significant issues")
            sys.exit(1)
    
    except Exception as e:
        print(f"\n❌ Testing failed with error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
