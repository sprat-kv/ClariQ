# G-SIA Data Visualization System

## Overview

The G-SIA (GovAI Secure Intelligence Assistant) now includes comprehensive data visualization capabilities that automatically detect when healthcare data would benefit from visual representation and format it for React frontend consumption.

## 🚀 Quick Start

### Running Tests

```bash
# Quick validation test (recommended for CI/CD)
uv run python scripts/test_visualization_quick.py

# Comprehensive integration test
uv run python scripts/test_visualization_integration.py

# Interactive demo with healthcare scenarios
uv run python scripts/demo_visualization.py

# Basic functionality test (no API key required)
uv run python scripts/test_visualization_basic.py
```

### Basic Usage

```python
from g_sia.utils.visualization_detector import VisualizationDetector
from g_sia.utils.healthcare_data_formatter import HealthcareDataFormatter

# Detect if query needs visualization
detector = VisualizationDetector()
result = detector.detect_visualization_intent(
    query="Show me patient demographics by gender",
    sql_results=[{"gender": "Male", "count": 150}, {"gender": "Female", "count": 180}],
    row_count=2
)

if result['should_visualize']:
    # Format data for React frontend
    formatter = HealthcareDataFormatter()
    chart_data = formatter.format_data_for_visualization(
        chart_type=result['chart_type'],
        sql_results=sql_results,
        query=query
    )
```

## 🎯 Features

### Intelligent Detection
- **Explicit Requests**: "Show me a chart", "Plot the data", "Visualize trends"
- **Implicit Opportunities**: "Most common conditions", "Trends over time", "Distribution by gender"
- **Healthcare Patterns**: Demographics, temporal analysis, frequency studies

### Chart Types Supported
- **Pie Charts**: Demographics, small category distributions (≤5 items)
- **Bar Charts**: Category comparisons, condition frequencies
- **Horizontal Bar Charts**: Top N lists, few categories with large differences
- **Line Charts**: Temporal trends, time-based analysis
- **Scatter Plots**: Correlations, continuous variable relationships

### Healthcare Intelligence
- Age group categorization when beneficial
- Medical terminology awareness
- Temporal pattern recognition (monthly, yearly trends)
- Frequency-based analysis for clinical insights

## 📊 API Response Format

### Without Visualization
```json
{
  "success": true,
  "policy_agent_verdict": "ALLOW",
  "summary": "Analysis completed with 150 patient records",
  "result": [...]
}
```

### With Visualization
```json
{
  "success": true,
  "policy_agent_verdict": "ALLOW", 
  "summary": "Analysis shows demographic distribution with pie chart available",
  "result": [...],
  "should_visualize": true,
  "visualization_type": "pie",
  "visualization_reason": "Demographic breakdown with few categories",
  "visualization_data": {
    // React-ready chart data
  }
}
```

## ⚛️ React Integration

### Chart Data Formats

#### Pie Chart
```javascript
// visualization_data format
[
  { "id": 0, "value": 150, "label": "Male" },
  { "id": 1, "value": 180, "label": "Female" }
]
```

#### Bar Chart
```javascript
// visualization_data format
{
  "labels": ["Diabetes", "Hypertension", "Asthma"],
  "values": [{ "data": [45, 67, 23], "label": "Patient Count" }]
}
```

#### Line Chart
```javascript
// visualization_data format
{
  "xValues": ["2020", "2021", "2022", "2023"],
  "yValues": [{ "data": [45.2, 46.1, 46.8, 47.3], "label": "Average Age" }]
}
```

### Component Usage
```javascript
function HealthcareAnalysis({ apiResponse }) {
  const { should_visualize, visualization_type, visualization_data } = apiResponse;
  
  if (!should_visualize) return <DataTable data={apiResponse.result} />;
  
  return (
    <div>
      <p>{apiResponse.summary}</p>
      {visualization_type === 'pie' && <PieChart data={visualization_data} />}
      {visualization_type === 'bar' && <BarChart data={visualization_data} />}
      {visualization_type === 'line' && <LineChart data={visualization_data} />}
    </div>
  );
}
```

## 🏥 Healthcare Use Cases

### Demographics Analysis
```
Query: "Show patient distribution by gender"
Chart: Pie chart for proportional analysis
Value: Quick demographic insights for care planning
```

### Temporal Trends
```
Query: "What's the trend in diabetes cases over 5 years?"
Chart: Line chart for trend visualization
Value: Pattern recognition for predictive analysis
```

### Frequency Analysis
```
Query: "Most common medical procedures"
Chart: Horizontal bar chart for easy comparison
Value: Operational insights for resource allocation
```

### Comparative Analysis
```
Query: "Compare condition prevalence by age group"
Chart: Bar chart for category comparison
Value: Risk stratification and targeted interventions
```

## 🔧 Configuration

### Detection Sensitivity
```python
# Customize visualization triggers
detector = VisualizationDetector()
detector.viz_keywords['explicit'].append('display')  # Add custom keywords
```

### Chart Selection Rules
- Temporal data → Line charts
- Demographics (≤5 categories) → Pie charts  
- Demographics (>5 categories) → Bar charts
- Frequency analysis (≤5 items) → Horizontal bar charts
- Default fallback → Bar charts

### Data Suitability Rules
- Minimum 2 rows required
- Maximum 100 rows (prevents overwhelming visualizations)
- At least 2 columns needed
- Must contain numeric data

## 🔒 Security & Compliance

### Privacy Protection
- No PII included in visualization data
- Aggregated data only
- Same security standards as existing G-SIA workflow
- HIPAA, GDPR, CCPA compliant

### Audit Trail
- All visualization requests logged
- Policy compliance maintained
- No additional data storage required

## 🧪 Testing

### Test Suites Available
1. **Quick Validation** (`test_visualization_quick.py`)
   - Core functionality verification
   - Perfect for CI/CD pipelines
   - No external dependencies

2. **Integration Test** (`test_visualization_integration.py`)
   - End-to-end workflow testing
   - Mock components for API-free testing
   - Complete feature coverage

3. **Demo Script** (`demo_visualization.py`)
   - Interactive healthcare scenarios
   - React integration examples
   - Clinical value demonstration

### Running Tests
```bash
# All tests pass without OpenAI API key
uv run python scripts/test_visualization_quick.py
```

## 📈 Performance

### Optimization Strategies
- **Rule-based formatting** for common cases (fast)
- **LLM fallback** for complex scenarios (comprehensive)
- **Data structure analysis** for intelligent recommendations
- **Caching** for repeated pattern recognition

### Scalability
- Handles 2-100 row datasets efficiently
- Minimal memory footprint
- No additional database storage
- Stateless operation

## 🛠️ Architecture

### Components
```
src/g_sia/utils/
├── visualization_detector.py     # Intent detection & chart recommendation
├── healthcare_data_formatter.py  # Data formatting for React
└── __init__.py                  # Package exports

src/g_sia/agents/
└── response_formatter.py        # Enhanced with visualization

src/g_sia/graph/
├── workflow_state.py            # Extended with visualization fields
└── workflow_nodes.py            # Updated response formatting node
```

### Integration Points
- **Detection**: Analyzes queries and data in ResponseFormatter
- **Formatting**: Converts SQL results to React-ready structures
- **State Management**: Tracks visualization metadata in WorkflowState
- **Output**: Includes visualization data in final API response

## 🚀 Deployment

### Requirements
- Python 3.11+
- Existing G-SIA dependencies
- Optional: OpenAI API key for LLM-enhanced formatting

### Environment Setup
```bash
# Install dependencies
uv sync

# Run tests
uv run python scripts/test_visualization_quick.py

# Start with existing G-SIA workflow - visualization is automatic
```

### Production Checklist
- ✅ All tests passing
- ✅ API key configured (optional)
- ✅ Frontend chart libraries installed
- ✅ Security review completed
- ✅ Performance testing done

## 🔮 Future Enhancements

### Planned Features
- Geographic analysis (patient distribution by location)
- Advanced correlations (multi-dimensional scatter plots)
- Time series analysis (seasonal patterns, forecasting)
- Custom healthcare visualizations (medical-specific charts)
- Interactive elements (drill-down capabilities)

### Extensibility
- Easy to add new chart types
- Configurable pattern recognition
- Custom healthcare visualizations
- Plugin architecture for specialized domains

## 📞 Support

### Documentation
- [Integration Guide](docs/VISUALIZATION_INTEGRATION.md)
- [API Reference](docs/api_reference.md)
- [Healthcare Use Cases](docs/healthcare_scenarios.md)

### Testing
- Run `test_visualization_quick.py` for immediate validation
- Use `demo_visualization.py` for interactive exploration
- Check `test_visualization_integration.py` for comprehensive testing

---

**🎉 The G-SIA visualization system is production-ready and optimized for healthcare environments!**


