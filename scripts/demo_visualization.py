#!/usr/bin/env python3
"""
Demo script showing G-SIA visualization capabilities.

Demonstrates how the visualization system works with realistic
healthcare queries and data.
"""

import sys
import json
from pathlib import Path

# Add src directory to path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from g_sia.utils.visualization_detector import VisualizationDetector
from g_sia.graph.workflow_state import create_workflow_state, format_result


def demo_healthcare_visualizations():
    """Demonstrate healthcare visualization scenarios."""
    print("🏥 G-SIA Healthcare Visualization Demo")
    print("=" * 50)
    print("Showing how the system handles real healthcare queries")
    
    detector = VisualizationDetector()
    
    scenarios = [
        {
            "title": "Patient Demographics Analysis",
            "query": "Show me a pie chart of our patient population by gender",
            "sql_query": "SELECT gender, COUNT(*) as patient_count FROM patients GROUP BY gender",
            "mock_data": [
                {"gender": "Male", "patient_count": 1247},
                {"gender": "Female", "patient_count": 1453},
                {"gender": "Other", "patient_count": 23}
            ],
            "description": "Demographic breakdown for population analysis"
        },
        {
            "title": "Condition Prevalence Trends",
            "query": "What's the trend in diabetes cases over the last 5 years?",
            "sql_query": "SELECT EXTRACT(YEAR FROM start_date) as year, COUNT(*) as case_count FROM conditions WHERE description LIKE '%diabetes%' GROUP BY year ORDER BY year",
            "mock_data": [
                {"year": "2019", "case_count": 145},
                {"year": "2020", "case_count": 156},
                {"year": "2021", "case_count": 168},
                {"year": "2022", "case_count": 189},
                {"year": "2023", "case_count": 203}
            ],
            "description": "Time-based trend analysis for clinical insights"
        },
        {
            "title": "Top Medical Procedures",
            "query": "Show the top 10 most common procedures performed",
            "sql_query": "SELECT description, COUNT(*) as procedure_count FROM procedures GROUP BY description ORDER BY procedure_count DESC LIMIT 10",
            "mock_data": [
                {"description": "Medication administration", "procedure_count": 2341},
                {"description": "Vital signs assessment", "procedure_count": 1876},
                {"description": "Blood pressure monitoring", "procedure_count": 1654},
                {"description": "Laboratory test", "procedure_count": 1432},
                {"description": "Patient consultation", "procedure_count": 1298}
            ],
            "description": "Frequency analysis for operational insights"
        },
        {
            "title": "Age Group Distribution",
            "query": "Display patient distribution across age groups",
            "sql_query": "SELECT CASE WHEN age < 18 THEN 'Pediatric' WHEN age < 65 THEN 'Adult' ELSE 'Senior' END as age_group, COUNT(*) as patient_count FROM patients GROUP BY age_group",
            "mock_data": [
                {"age_group": "Pediatric", "patient_count": 342},
                {"age_group": "Adult", "patient_count": 1876},
                {"age_group": "Senior", "patient_count": 505}
            ],
            "description": "Age-based segmentation for care planning"
        },
        {
            "title": "Monthly Admission Patterns",
            "query": "Visualize patient admissions by month to identify seasonal patterns",
            "sql_query": "SELECT TO_CHAR(start_date, 'Month') as month, COUNT(*) as admissions FROM encounters WHERE encounterclass = 'inpatient' GROUP BY month ORDER BY MIN(EXTRACT(MONTH FROM start_date))",
            "mock_data": [
                {"month": "January", "admissions": 234},
                {"month": "February", "admissions": 198},
                {"month": "March", "admissions": 267},
                {"month": "April", "admissions": 223},
                {"month": "May", "admissions": 245},
                {"month": "June", "admissions": 189}
            ],
            "description": "Seasonal pattern analysis for resource planning"
        }
    ]
    
    for i, scenario in enumerate(scenarios, 1):
        print(f"\n📊 Scenario {i}: {scenario['title']}")
        print("=" * 50)
        print(f"Query: '{scenario['query']}'")
        print(f"Purpose: {scenario['description']}")
        print(f"Data: {len(scenario['mock_data'])} records")
        
        # Analyze with visualization detector
        result = detector.detect_visualization_intent(
            query=scenario['query'],
            sql_results=scenario['mock_data'],
            row_count=len(scenario['mock_data'])
        )
        
        print(f"\n🔍 Analysis:")
        print(f"  Should Visualize: {result['should_visualize']}")
        
        if result['should_visualize']:
            print(f"  Recommended Chart: {result['chart_type'].upper()}")
            print(f"  Reasoning: {result['reason']}")
            print(f"  Explicit Request: {'Yes' if result.get('explicit_request') else 'No'}")
            
            # Show what the frontend would receive
            print(f"\n📱 Frontend Integration:")
            print(f"  Chart Type: '{result['chart_type']}'")
            print(f"  Data Structure: {result.get('data_analysis', {}).get('column_count', 'Unknown')} columns")
            
            # Simulate the complete workflow result
            state = create_workflow_state(scenario['query'])
            state.verdict = "ALLOW"
            state.data = scenario['mock_data']
            state.row_count = len(scenario['mock_data'])
            state.sql_query = scenario['sql_query']
            
            # Add visualization metadata
            state.should_visualize = True
            state.visualization_type = result['chart_type']
            state.visualization_reason = result['reason']
            
            # Show final result structure
            final_result = format_result(state)
            
            print(f"\n💻 API Response Structure:")
            response_sample = {
                "success": final_result.get('success', False),
                "verdict": final_result.get('verdict'),
                "row_count": final_result.get('row_count'),
                "should_visualize": final_result.get('should_visualize'),
                "visualization_type": final_result.get('visualization_type'),
                "visualization_reason": final_result.get('visualization_reason', '')[:60] + "..."
            }
            print(json.dumps(response_sample, indent=2))
            
            print(f"\n🎯 Clinical Value:")
            if result['chart_type'] == 'pie':
                print("  • Quick visual assessment of proportional relationships")
                print("  • Ideal for demographic and categorical analysis")
            elif result['chart_type'] == 'line':
                print("  • Trend identification for longitudinal studies")
                print("  • Pattern recognition for predictive analysis")
            elif result['chart_type'] in ['bar', 'horizontal_bar']:
                print("  • Easy comparison between categories")
                print("  • Identification of high-impact areas")
            
        else:
            print("  ❌ No visualization recommended")
            print("  Reason: Data not suitable or query too simple")
        
        print("\n" + "-" * 50)
    
    print(f"\n🎉 Demo Complete!")
    print(f"The G-SIA visualization system successfully:")
    print(f"• Analyzed {len(scenarios)} healthcare scenarios")
    print(f"• Recommended appropriate visualizations")
    print(f"• Provided clinical context and value")
    print(f"• Generated React-ready API responses")


def demo_react_integration():
    """Show how the frontend would use the visualization data."""
    print(f"\n⚛️ React Frontend Integration Example")
    print("=" * 50)
    
    # Simulate API response with visualization
    api_response = {
        "success": True,
        "verdict": "ALLOW",
        "summary": "Analysis of 3 gender categories shows demographic distribution with pie chart visualization available for detailed exploration.",
        "result": [
            {"gender": "Male", "patient_count": 1247},
            {"gender": "Female", "patient_count": 1453},
            {"gender": "Other", "patient_count": 23}
        ],
        "should_visualize": True,
        "visualization_type": "pie",
        "visualization_reason": "Demographic breakdown with few categories - pie chart shows proportions",
        "visualization_data": [
            {"id": 0, "value": 1247, "label": "Male"},
            {"id": 1, "value": 1453, "label": "Female"},
            {"id": 2, "value": 23, "label": "Other"}
        ]
    }
    
    print("Sample API Response:")
    print(json.dumps(api_response, indent=2)[:500] + "...")
    
    print(f"\n📝 React Component Usage:")
    react_code = '''
// React component example
function HealthcareAnalysis({ apiResponse }) {
  const { should_visualize, visualization_type, visualization_data, summary } = apiResponse;
  
  return (
    <div className="healthcare-analysis">
      <div className="summary">
        <p>{summary}</p>
      </div>
      
      {should_visualize && (
        <div className="visualization">
          {visualization_type === 'pie' && (
            <PieChart data={visualization_data} />
          )}
          {visualization_type === 'bar' && (
            <BarChart data={visualization_data} />
          )}
          {visualization_type === 'line' && (
            <LineChart data={visualization_data} />
          )}
        </div>
      )}
    </div>
  );
}
'''
    print(react_code)
    
    print(f"🔌 Chart Library Integration:")
    print(f"• Chart.js: Direct data binding to chart components")
    print(f"• Recharts: Native React chart library compatibility")
    print(f"• Victory: Modular charting for React applications")
    print(f"• D3.js: Custom visualization with provided data structures")


def main():
    """Run the complete visualization demo."""
    print("🚀 Starting G-SIA Visualization Demo")
    print("Demonstrating healthcare AI visualization capabilities")
    print("=" * 60)
    
    try:
        demo_healthcare_visualizations()
        demo_react_integration()
        
        print(f"\n" + "=" * 60)
        print("✨ Demo Summary")
        print("The G-SIA visualization system provides:")
        print("• 🧠 Intelligent detection of visualization opportunities")
        print("• 📊 Healthcare-optimized chart recommendations")
        print("• ⚛️ React-ready data formatting")
        print("• 🏥 Clinical context and insights")
        print("• 🔒 HIPAA-compliant data handling")
        print("• 🚀 Production-ready integration")
        
        print(f"\n🎯 Ready for deployment in healthcare environments!")
        
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()


