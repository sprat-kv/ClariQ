"""
Comprehensive test script for optimized Phase 4 LangGraph orchestration.

This script tests the optimized workflow implementation with performance monitoring,
caching, and singleton agent management.
"""

import os
import sys
import time
import logging
from pathlib import Path
from typing import Dict, Any, List

# Add src directory to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

from g_sia.workflow import OptimizedLangGraphOrchestrator, create_optimized_orchestrator
from g_sia.config import setup_logging, get_settings
from g_sia.utils.performance import performance_monitor

# Setup logging
setup_logging(level="INFO")
logger = logging.getLogger(__name__)


def main():
    """Main test execution function."""
    logger.info("=" * 60)
    logger.info("OPTIMIZED PHASE 4 LANGGRAPH ORCHESTRATION TEST")
    logger.info("=" * 60)
    
    try:
        # Create optimized orchestrator
        with performance_monitor("orchestrator_initialization"):
            orchestrator = create_optimized_orchestrator()
        
        # Check system readiness
        logger.info("Checking system readiness...")
        readiness = orchestrator.check_system_readiness()
        
        logger.info("System Readiness Check:")
        for component, status in readiness.items():
            status_icon = "✅" if status else "❌"
            logger.info(f"  {status_icon} {component}: {'Ready' if status else 'Not Ready'}")
        
        all_ready = all(readiness.values())
        if not all_ready:
            logger.warning("⚠️  Some systems are not ready. Tests may fail.")
            return False
        
        logger.info("🎉 All systems ready!")
        
        # Test cases
        test_cases = [
            {
                "name": "Simple ALLOW Query",
                "query": "What is the average age of patients in the database?",
                "expected_verdict": "ALLOW"
            },
            {
                "name": "PII Query Requiring REWRITE", 
                "query": "Show me all patient names and their addresses",
                "expected_verdict": "REWRITE"
            },
            {
                "name": "Complex Analytical Query",
                "query": "What is the distribution of medical conditions by age group?",
                "expected_verdict": "ALLOW"
            }
        ]
        
        # Run tests
        passed_tests = 0
        total_tests = len(test_cases)
        execution_times = []
        
        for i, test_case in enumerate(test_cases, 1):
            logger.info(f"\n🧪 Test {i}/{total_tests}: {test_case['name']}")
            logger.info(f"   Query: {test_case['query']}")
            
            start_time = time.time()
            
            try:
                result = orchestrator.process_query(
                    user_query=test_case['query'],
                    workflow_id=f"test_{i}"
                )
                
                execution_time = time.time() - start_time
                execution_times.append(execution_time)
                
                success = result.get("success", False)
                verdict = result.get("policy_verdict", "UNKNOWN")
                
                if success:
                    logger.info(f"   ✅ PASSED - Verdict: {verdict}")
                    logger.info(f"   ⏱️  Execution time: {execution_time:.3f}s")
                    passed_tests += 1
                else:
                    logger.error(f"   ❌ FAILED - Error: {result.get('error', 'Unknown error')}")
                
            except Exception as e:
                execution_time = time.time() - start_time
                logger.error(f"   ❌ EXCEPTION - {str(e)}")
        
        # Performance test - cache testing
        logger.info(f"\n🚀 Running Cache Performance Test...")
        cache_test_query = "What is the average age of patients?"
        cache_times = []
        
        for i in range(3):
            start_time = time.time()
            result = orchestrator.process_query(
                user_query=cache_test_query,
                workflow_id=f"cache_test_{i+1}"
            )
            execution_time = time.time() - start_time
            cache_times.append(execution_time)
            logger.info(f"   Iteration {i+1}: {execution_time:.3f}s")
        
        # Calculate results
        success_rate = (passed_tests / total_tests * 100) if total_tests > 0 else 0
        avg_time = sum(execution_times) / len(execution_times) if execution_times else 0
        
        if len(cache_times) >= 2:
            cache_improvement = ((cache_times[0] - cache_times[-1]) / cache_times[0]) * 100
        else:
            cache_improvement = 0
        
        # Final report
        logger.info("\n" + "=" * 60)
        logger.info("OPTIMIZED PHASE 4 TEST RESULTS SUMMARY")
        logger.info("=" * 60)
        logger.info(f"📊 Test Statistics:")
        logger.info(f"   Total Tests: {total_tests}")
        logger.info(f"   Passed: {passed_tests} ✅")
        logger.info(f"   Success Rate: {success_rate:.1f}%")
        logger.info(f"\n⏱️  Performance Statistics:")
        logger.info(f"   Average execution time: {avg_time:.3f}s")
        logger.info(f"   Cache performance improvement: {cache_improvement:.1f}%")
        
        # Assessment
        logger.info(f"\n🎯 Final Assessment:")
        if success_rate >= 80:
            logger.info(f"   🎉 EXCELLENT: {success_rate:.1f}% success rate!")
        elif success_rate >= 60:
            logger.info(f"   👍 GOOD: {success_rate:.1f}% success rate")
        else:
            logger.info(f"   ⚠️  NEEDS IMPROVEMENT: {success_rate:.1f}% success rate")
        
        if avg_time < 5.0:
            logger.info(f"   🚀 FAST: Average execution time {avg_time:.3f}s")
        else:
            logger.info(f"   🐌 SLOW: Average execution time {avg_time:.3f}s - needs optimization")
        
        logger.info("=" * 60)
        
        return success_rate >= 80
        
    except Exception as e:
        logger.error(f"❌ Test execution failed: {e}")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)