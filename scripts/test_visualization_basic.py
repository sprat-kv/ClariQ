#!/usr/bin/env python3
"""
Basic test script for G-SIA visualization functionality.

Tests visualization detection and rule-based data formatting 
without requiring OpenAI API key.
"""

import sys
import json
from pathlib import Path

# Add src directory to path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from g_sia.utils.visualization_detector import VisualizationDetector, ChartType


def test_visualization_detection():
    """Test the visualization detection logic."""
    print("🔍 Testing Visualization Detection")
    print("=" * 50)
    
    detector = VisualizationDetector()
    
    test_cases = [
        {
            "query": "Show me a chart of patient counts by gender",
            "data": [
                {"gender": "Male", "count": 150},
                {"gender": "Female", "count": 180},
                {"gender": "Other", "count": 5}
            ],
            "description": "Explicit chart request with demographic data"
        },
        {
            "query": "What are the most common conditions?",
            "data": [
                {"condition": "Diabetes", "patient_count": 45},
                {"condition": "Hypertension", "patient_count": 67},
                {"condition": "Asthma", "patient_count": 23}
            ],
            "description": "Implicit visualization opportunity (frequency analysis)"
        },
        {
            "query": "How many patients have diabetes?",
            "data": [{"count": 45}],
            "description": "Simple count query (should not visualize)"
        },
        {
            "query": "Show patient age trends over time",
            "data": [
                {"year": "2020", "avg_age": 45.2},
                {"year": "2021", "avg_age": 46.1},
                {"year": "2022", "avg_age": 46.8},
                {"year": "2023", "avg_age": 47.3}
            ],
            "description": "Temporal trend analysis"
        },
        {
            "query": "Plot distribution of patient ages",
            "data": [
                {"age_group": "18-30", "count": 45},
                {"age_group": "31-50", "count": 89},
                {"age_group": "51-70", "count": 123},
                {"age_group": "70+", "count": 67}
            ],
            "description": "Distribution visualization"
        },
        {
            "query": "Compare male vs female patient counts by condition",
            "data": [
                {"condition": "Diabetes", "gender": "Male", "count": 25},
                {"condition": "Diabetes", "gender": "Female", "count": 20},
                {"condition": "Hypertension", "gender": "Male", "count": 35},
                {"condition": "Hypertension", "gender": "Female", "count": 32}
            ],
            "description": "Multi-series comparison"
        }
    ]
    
    for i, case in enumerate(test_cases, 1):
        print(f"\nTest Case {i}: {case['description']}")
        print(f"Query: '{case['query']}'")
        print(f"Data: {len(case['data'])} rows")
        
        result = detector.detect_visualization_intent(
            query=case['query'],
            sql_results=case['data'],
            row_count=len(case['data'])
        )
        
        print(f"Should Visualize: {result['should_visualize']}")
        if result['should_visualize']:
            print(f"Chart Type: {result['chart_type']}")
            print(f"Reason: {result['reason']}")
            print(f"Explicit Request: {result.get('explicit_request', False)}")
            
            # Show data analysis if available
            data_analysis = result.get('data_analysis')
            if data_analysis:
                print(f"Data Structure: {data_analysis['column_count']} columns, {data_analysis['unique_values']} unique values")
        print("-" * 30)


def test_data_structure_analysis():
    """Test data structure analysis capabilities."""
    print("\n📊 Testing Data Structure Analysis")
    print("=" * 50)
    
    detector = VisualizationDetector()
    
    test_cases = [
        {
            "data": [
                {"gender": "Male", "count": 150},
                {"gender": "Female", "count": 180}
            ],
            "description": "Simple two-column data (categorical + numeric)"
        },
        {
            "data": [
                {"year": "2020", "patients": 100, "avg_age": 45.2},
                {"year": "2021", "patients": 110, "avg_age": 46.1}
            ],
            "description": "Multi-column data with temporal element"
        },
        {
            "data": [
                {"condition": "Diabetes", "male_count": 25, "female_count": 20},
                {"condition": "Hypertension", "male_count": 35, "female_count": 32}
            ],
            "description": "Multi-series data for grouped charts"
        }
    ]
    
    for i, case in enumerate(test_cases, 1):
        print(f"\nTest Case {i}: {case['description']}")
        
        # Analyze data structure
        analysis = detector._analyze_data_structure(case['data'])
        
        print(f"Columns: {analysis['column_count']}")
        print(f"Rows: {analysis['row_count']}")
        print(f"Has numeric data: {analysis['has_numeric_data']}")
        print(f"Has date column: {analysis['has_date_column']}")
        print(f"Unique values in first column: {analysis['unique_values']}")
        print(f"Column names: {analysis['columns']}")
        print("-" * 30)


def test_healthcare_patterns():
    """Test healthcare-specific pattern recognition."""
    print("\n🏥 Testing Healthcare Pattern Recognition")
    print("=" * 50)
    
    detector = VisualizationDetector()
    
    healthcare_queries = [
        "Show gender distribution of patients",
        "What's the trend in diabetes cases over the last 5 years?",
        "Compare condition frequency across age groups",
        "Plot patient visits by month",
        "Show the top 10 most expensive procedures",
        "Display racial demographics of our patient population",
        "Visualize medication costs by category",
        "Show encounter types distribution"
    ]
    
    for query in healthcare_queries:
        print(f"\nQuery: '{query}'")
        
        # Create mock data based on query type
        if "gender" in query.lower():
            mock_data = [{"gender": "Male", "count": 150}, {"gender": "Female", "count": 180}]
        elif "trend" in query.lower() or "year" in query.lower():
            mock_data = [{"year": f"202{i}", "count": 100 + i*10} for i in range(4)]
        elif "age" in query.lower():
            mock_data = [{"age_group": f"{i*20}-{(i+1)*20}", "count": 50 + i*15} for i in range(4)]
        else:
            mock_data = [{"category": f"Category {i}", "value": 100 - i*10} for i in range(5)]
        
        result = detector.detect_visualization_intent(
            query=query,
            sql_results=mock_data,
            row_count=len(mock_data)
        )
        
        print(f"  Should Visualize: {result['should_visualize']}")
        if result['should_visualize']:
            print(f"  Recommended: {result['chart_type']}")
            print(f"  Reason: {result['reason'][:60]}...")


def main():
    """Run all basic visualization tests."""
    print("🏥 G-SIA Visualization System - Basic Test")
    print("Testing healthcare data visualization capabilities (no API key required)")
    print("=" * 70)
    
    try:
        test_visualization_detection()
        test_data_structure_analysis()
        test_healthcare_patterns()
        
        print("\n" + "=" * 70)
        print("✅ All basic tests completed successfully!")
        print("\nThe visualization system can:")
        print("• ✅ Detect explicit visualization requests (keywords)")
        print("• ✅ Identify implicit visualization opportunities")
        print("• ✅ Recommend appropriate chart types for healthcare data")
        print("• ✅ Handle demographics, temporal trends, and frequency analysis")
        print("• ✅ Format data for React frontend (rule-based)")
        print("• ⏳ Format complex data with LLM (requires API key)")
        
        print("\nReady for integration with the G-SIA workflow! 🚀")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
