"""
Visualization detection utility for G-SIA healthcare data analysis.

Analyzes user queries and SQL results to determine appropriate visualization
types for healthcare data including demographics, trends, and comparisons.
"""

import re
from typing import Dict, Any, List, Optional, Tuple
from enum import Enum


class ChartType(Enum):
    """Available chart types for healthcare data visualization."""
    BAR = "bar"
    HORIZONTAL_BAR = "horizontal_bar"
    LINE = "line"
    PIE = "pie"
    SCATTER = "scatter"
    NONE = "none"


class VisualizationDetector:
    """
    Detects visualization opportunities in healthcare queries and data.
    
    Uses keyword analysis and data structure examination to recommend
    appropriate chart types for healthcare analytics.
    """
    
    def __init__(self):
        """Initialize the visualization detector with healthcare-specific patterns."""
        
        # Visualization trigger keywords
        self.viz_keywords = {
            'explicit': [
                'chart', 'graph', 'plot', 'visualize', 'show chart', 'display graph',
                'bar chart', 'pie chart', 'line graph', 'scatter plot', 'histogram'
            ],
            'implicit': [
                'trend', 'over time', 'distribution', 'comparison', 'compare',
                'breakdown', 'proportion', 'percentage', 'top', 'most common',
                'by month', 'by year', 'by age', 'by gender', 'by race'
            ]
        }
        
        # Healthcare-specific patterns for chart type selection
        self.healthcare_patterns = {
            'demographics': [
                'gender', 'race', 'ethnicity', 'age group', 'marital status',
                'by gender', 'by race', 'by age', 'male', 'female'
            ],
            'temporal': [
                'over time', 'by month', 'by year', 'trend', 'yearly', 'monthly',
                'since', 'between', 'from', 'during', 'timeline'
            ],
            'frequency': [
                'most common', 'top', 'frequent', 'count', 'number of',
                'how many', 'total', 'sum', 'average'
            ],
            'comparison': [
                'compare', 'vs', 'versus', 'between', 'difference',
                'higher', 'lower', 'more', 'less'
            ]
        }
    
    def detect_visualization_intent(
        self, 
        query: str, 
        sql_results: Optional[List[Dict[str, Any]]] = None,
        row_count: int = 0
    ) -> Dict[str, Any]:
        """
        Detect if visualization is appropriate for the given query and data.
        
        Args:
            query: User's natural language query
            sql_results: SQL query results (optional)
            row_count: Number of rows returned
            
        Returns:
            Dictionary with visualization recommendation
        """
        query_lower = query.lower()
        
        # Check for explicit visualization requests
        explicit_request = self._has_explicit_viz_keywords(query_lower)
        
        # Check for implicit visualization opportunities
        implicit_opportunity = self._has_implicit_viz_patterns(query_lower)
        
        # Analyze data structure if available
        data_suitable = self._is_data_suitable_for_viz(sql_results, row_count)
        
        # Determine if visualization should be recommended
        should_visualize = explicit_request or (implicit_opportunity and data_suitable)
        
        if not should_visualize:
            return {
                "should_visualize": False,
                "chart_type": ChartType.NONE.value,
                "reason": "No visualization keywords detected or data not suitable for visualization"
            }
        
        # Recommend chart type based on query and data analysis
        chart_recommendation = self._recommend_chart_type(query_lower, sql_results)
        
        return {
            "should_visualize": True,
            "chart_type": chart_recommendation["chart_type"],
            "reason": chart_recommendation["reason"],
            "explicit_request": explicit_request,
            "data_analysis": self._analyze_data_structure(sql_results) if sql_results else None
        }
    
    def _has_explicit_viz_keywords(self, query: str) -> bool:
        """Check if query contains explicit visualization keywords."""
        return any(keyword in query for keyword in self.viz_keywords['explicit'])
    
    def _has_implicit_viz_patterns(self, query: str) -> bool:
        """Check if query contains patterns that suggest visualization would be helpful."""
        return any(keyword in query for keyword in self.viz_keywords['implicit'])
    
    def _is_data_suitable_for_viz(self, sql_results: Optional[List[Dict[str, Any]]], row_count: int) -> bool:
        """
        Determine if the data is suitable for visualization.
        
        Args:
            sql_results: SQL query results
            row_count: Number of rows
            
        Returns:
            True if data is suitable for visualization
        """
        # Need at least 2 rows for meaningful visualization
        if row_count < 2:
            return False
        
        # Too many rows might not be suitable for some chart types
        if row_count > 100:
            return False
        
        # If we have actual data, check structure
        if sql_results:
            first_row = sql_results[0]
            
            # Need at least 2 columns for visualization
            if len(first_row) < 2:
                return False
            
            # Check if we have numeric data
            has_numeric = any(
                isinstance(value, (int, float)) 
                for value in first_row.values() 
                if value is not None
            )
            
            return has_numeric
        
        return True
    
    def _recommend_chart_type(
        self, 
        query: str, 
        sql_results: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, str]:
        """
        Recommend the most appropriate chart type based on query and data.
        
        Args:
            query: User's query (lowercase)
            sql_results: SQL results for analysis
            
        Returns:
            Dictionary with chart_type and reason
        """
        # Analyze query patterns
        is_demographic = any(pattern in query for pattern in self.healthcare_patterns['demographics'])
        is_temporal = any(pattern in query for pattern in self.healthcare_patterns['temporal'])
        is_frequency = any(pattern in query for pattern in self.healthcare_patterns['frequency'])
        is_comparison = any(pattern in query for pattern in self.healthcare_patterns['comparison'])
        
        # Analyze data structure if available
        data_analysis = self._analyze_data_structure(sql_results) if sql_results else {}
        
        # Decision logic for healthcare data
        if is_temporal and data_analysis.get('has_date_column'):
            return {
                "chart_type": ChartType.LINE.value,
                "reason": "Temporal analysis detected with date data - line chart shows trends over time"
            }
        
        if is_demographic and (data_analysis.get('unique_values', 0) <= 10):
            # Use pie chart for small number of categories, bar chart for more
            if data_analysis.get('unique_values', 0) <= 5:
                return {
                    "chart_type": ChartType.PIE.value,
                    "reason": "Demographic breakdown with few categories - pie chart shows proportions"
                }
            else:
                return {
                    "chart_type": ChartType.BAR.value,
                    "reason": "Demographic comparison - bar chart compares categories"
                }
        
        if is_frequency or 'count' in query or 'number' in query:
            # Determine bar vs horizontal bar based on number of categories
            if data_analysis.get('unique_values', 0) <= 5:
                return {
                    "chart_type": ChartType.HORIZONTAL_BAR.value,
                    "reason": "Frequency analysis with few categories - horizontal bar chart for comparison"
                }
            else:
                return {
                    "chart_type": ChartType.BAR.value,
                    "reason": "Frequency analysis - bar chart shows counts by category"
                }
        
        if is_comparison:
            return {
                "chart_type": ChartType.BAR.value,
                "reason": "Comparison analysis - bar chart compares values across categories"
            }
        
        # Default based on data structure
        if data_analysis.get('column_count', 0) == 2:
            if data_analysis.get('has_numeric_data'):
                return {
                    "chart_type": ChartType.BAR.value,
                    "reason": "Two-column data with numeric values - bar chart for category comparison"
                }
        
        # Fallback
        return {
            "chart_type": ChartType.BAR.value,
            "reason": "General data analysis - bar chart for categorical comparison"
        }
    
    def _analyze_data_structure(self, sql_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze the structure of SQL results for visualization suitability.
        
        Args:
            sql_results: List of result dictionaries
            
        Returns:
            Dictionary with data structure analysis
        """
        if not sql_results:
            return {}
        
        first_row = sql_results[0]
        column_count = len(first_row)
        row_count = len(sql_results)
        
        # Analyze column types
        has_numeric_data = False
        has_date_column = False
        has_string_data = False
        
        for key, value in first_row.items():
            if isinstance(value, (int, float)):
                has_numeric_data = True
            elif isinstance(value, str):
                has_string_data = True
                # Check if string might be a date
                if any(date_indicator in key.lower() for date_indicator in ['date', 'time', 'year', 'month']):
                    has_date_column = True
        
        # Count unique values in first column (often the category column)
        first_column_key = list(first_row.keys())[0]
        unique_values = len(set(row[first_column_key] for row in sql_results if row[first_column_key] is not None))
        
        return {
            "column_count": column_count,
            "row_count": row_count,
            "has_numeric_data": has_numeric_data,
            "has_date_column": has_date_column,
            "has_string_data": has_string_data,
            "unique_values": unique_values,
            "columns": list(first_row.keys())
        }


