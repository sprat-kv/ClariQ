"""
Healthcare-specific data formatter for visualization.

Formats SQL query results from healthcare databases into chart-ready data
structures compatible with React frontend visualization libraries.
"""

import json
from typing import Dict, Any, List, Optional
from datetime import datetime, date
from langchain_openai import ChatOpenAI


class HealthcareDataFormatter:
    """
    Format healthcare data for visualization in React frontend.
    
    Converts SQL results into chart-ready formats for bar, line, pie,
    scatter, and horizontal bar charts with healthcare domain knowledge.
    """
    
    def __init__(self, model: str = "gpt-4"):
        """Initialize with LLM for intelligent labeling."""
        self.llm = ChatOpenAI(model=model, temperature=0.0)
        
        # Healthcare-specific formatting instructions
        self.chart_instructions = {
            "bar": """
            Format data as:
            {
                "labels": string[],  // X-axis categories
                "values": [{"data": number[], "label": string}]  // Y-axis data series
            }
            
            For healthcare data:
            - Labels should be clear medical terms or demographics
            - Values should represent counts, percentages, or averages
            - Use meaningful series labels (e.g., "Patient Count", "Average Age")
            """,
            
            "horizontal_bar": """
            Format data as:
            {
                "labels": string[],  // Y-axis categories  
                "values": [{"data": number[], "label": string}]  // X-axis data series
            }
            
            Best for healthcare comparisons with few categories or large value differences.
            """,
            
            "line": """
            Format data as:
            {
                "xValues": string[] | number[],  // Time periods or continuous values
                "yValues": [{"data": number[], "label": string}]  // Data series over time
            }
            
            For healthcare trends:
            - X-values should be time periods (months, years) or age groups
            - Y-values represent metrics like patient counts, condition prevalence
            """,
            
            "pie": """
            Format data as:
            [
                {"id": number, "value": number, "label": string}
            ]
            
            For healthcare demographics and distributions:
            - Each slice represents a category (gender, race, condition type)
            - Values should be counts or percentages
            - Labels should be clear demographic or medical categories
            """,
            
            "scatter": """
            Format data as:
            {
                "series": [
                    {
                        "data": [{"x": number, "y": number, "id": number}],
                        "label": string
                    }
                ]
            }
            
            For healthcare correlations:
            - X/Y values should be continuous medical metrics
            - Each series can represent different patient groups
            """
        }
    
    def format_data_for_visualization(
        self, 
        chart_type: str, 
        sql_results: List[Dict[str, Any]], 
        query: str,
        sql_query: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Format SQL results for the specified chart type.
        
        Args:
            chart_type: Type of chart (bar, line, pie, scatter, horizontal_bar)
            sql_results: Results from SQL query
            query: Original user query for context
            sql_query: Generated SQL query for context
            
        Returns:
            Formatted data ready for React visualization
        """
        if not sql_results or chart_type == "none":
            return {"formatted_data_for_visualization": None}
        
        try:
            # Try rule-based formatting first (faster)
            if chart_type in ["bar", "horizontal_bar"]:
                return self._format_bar_data(sql_results, query, chart_type)
            elif chart_type == "line":
                return self._format_line_data(sql_results, query)
            elif chart_type == "pie":
                return self._format_pie_data(sql_results, query)
            elif chart_type == "scatter":
                return self._format_scatter_data(sql_results, query)
            else:
                # Fallback to LLM formatting
                return self._format_with_llm(chart_type, sql_results, query, sql_query)
                
        except Exception as e:
            # Fallback to LLM formatting on any error
            return self._format_with_llm(chart_type, sql_results, query, sql_query)
    
    def _format_bar_data(
        self, 
        results: List[Dict[str, Any]], 
        query: str, 
        chart_type: str = "bar"
    ) -> Dict[str, Any]:
        """Format data for bar or horizontal bar charts."""
        first_row = results[0]
        columns = list(first_row.keys())
        
        if len(columns) == 2:
            # Simple bar chart: category, value
            labels = [str(row[columns[0]]) for row in results]
            data_values = [float(row[columns[1]]) if row[columns[1]] is not None else 0 for row in results]
            
            # Generate intelligent label using healthcare context
            series_label = self._generate_series_label(query, columns[1])
            
            formatted_data = {
                "labels": labels,
                "values": [{"data": data_values, "label": series_label}]
            }
            
        elif len(columns) == 3:
            # Grouped bar chart: category, group, value
            # Determine which column is the grouping variable
            category_col, group_col, value_col = self._identify_bar_columns(columns, results)
            
            # Get unique categories and groups
            categories = sorted(list(set(row[category_col] for row in results)))
            groups = sorted(list(set(row[group_col] for row in results)))
            
            # Build data structure
            labels = [str(cat) for cat in categories]
            values = []
            
            for group in groups:
                group_data = []
                for category in categories:
                    # Find value for this category-group combination
                    value = 0
                    for row in results:
                        if row[category_col] == category and row[group_col] == group:
                            value = float(row[value_col]) if row[value_col] is not None else 0
                            break
                    group_data.append(value)
                
                values.append({"data": group_data, "label": str(group)})
            
            formatted_data = {
                "labels": labels,
                "values": values
            }
        else:
            raise ValueError(f"Unexpected number of columns for bar chart: {len(columns)}")
        
        return {"formatted_data_for_visualization": formatted_data}
    
    def _format_line_data(self, results: List[Dict[str, Any]], query: str) -> Dict[str, Any]:
        """Format data for line charts (typically time-based)."""
        first_row = results[0]
        columns = list(first_row.keys())
        
        if len(columns) == 2:
            # Simple line: x-axis, y-axis
            x_values = [str(row[columns[0]]) for row in results]
            y_values = [float(row[columns[1]]) if row[columns[1]] is not None else 0 for row in results]
            
            series_label = self._generate_series_label(query, columns[1])
            
            formatted_data = {
                "xValues": x_values,
                "yValues": [{"data": y_values, "label": series_label}]
            }
            
        elif len(columns) == 3:
            # Multi-series line: x-axis, series, y-axis
            x_col, series_col, y_col = self._identify_line_columns(columns, results)
            
            # Get unique x-values and series
            x_values = sorted(list(set(row[x_col] for row in results)))
            series_names = sorted(list(set(row[series_col] for row in results)))
            
            # Build data structure
            x_values_str = [str(x) for x in x_values]
            y_values = []
            
            for series_name in series_names:
                series_data = []
                for x_val in x_values:
                    # Find y-value for this x-series combination
                    y_val = 0
                    for row in results:
                        if row[x_col] == x_val and row[series_col] == series_name:
                            y_val = float(row[y_col]) if row[y_col] is not None else 0
                            break
                    series_data.append(y_val)
                
                y_values.append({"data": series_data, "label": str(series_name)})
            
            formatted_data = {
                "xValues": x_values_str,
                "yValues": y_values
            }
        else:
            raise ValueError(f"Unexpected number of columns for line chart: {len(columns)}")
        
        return {"formatted_data_for_visualization": formatted_data}
    
    def _format_pie_data(self, results: List[Dict[str, Any]], query: str) -> Dict[str, Any]:
        """Format data for pie charts."""
        first_row = results[0]
        columns = list(first_row.keys())
        
        if len(columns) != 2:
            raise ValueError(f"Pie chart requires exactly 2 columns, got {len(columns)}")
        
        # Format as array of objects with id, value, label
        formatted_data = []
        for i, row in enumerate(results):
            formatted_data.append({
                "id": i,
                "value": float(row[columns[1]]) if row[columns[1]] is not None else 0,
                "label": str(row[columns[0]])
            })
        
        return {"formatted_data_for_visualization": formatted_data}
    
    def _format_scatter_data(self, results: List[Dict[str, Any]], query: str) -> Dict[str, Any]:
        """Format data for scatter plots."""
        first_row = results[0]
        columns = list(first_row.keys())
        
        if len(columns) == 2:
            # Simple scatter: x, y
            data_points = []
            for i, row in enumerate(results):
                data_points.append({
                    "x": float(row[columns[0]]) if row[columns[0]] is not None else 0,
                    "y": float(row[columns[1]]) if row[columns[1]] is not None else 0,
                    "id": i + 1
                })
            
            formatted_data = {
                "series": [{
                    "data": data_points,
                    "label": "Data Points"
                }]
            }
            
        elif len(columns) == 3:
            # Grouped scatter: x, y, group or x, group, y
            x_col, y_col, group_col = self._identify_scatter_columns(columns, results)
            
            # Group data by series
            series_data = {}
            for i, row in enumerate(results):
                group = str(row[group_col])
                if group not in series_data:
                    series_data[group] = []
                
                series_data[group].append({
                    "x": float(row[x_col]) if row[x_col] is not None else 0,
                    "y": float(row[y_col]) if row[y_col] is not None else 0,
                    "id": len(series_data[group]) + 1
                })
            
            # Format as series array
            formatted_data = {
                "series": [
                    {"data": data, "label": group}
                    for group, data in series_data.items()
                ]
            }
        else:
            raise ValueError(f"Unexpected number of columns for scatter plot: {len(columns)}")
        
        return {"formatted_data_for_visualization": formatted_data}
    
    def _identify_bar_columns(self, columns: List[str], results: List[Dict[str, Any]]) -> tuple:
        """Identify category, group, and value columns for grouped bar charts."""
        # Find the numeric column (value)
        value_col = None
        for col in columns:
            if all(isinstance(row[col], (int, float)) or row[col] is None for row in results):
                value_col = col
                break
        
        if not value_col:
            raise ValueError("No numeric column found for bar chart values")
        
        # Remaining columns are category and group
        other_cols = [col for col in columns if col != value_col]
        category_col, group_col = other_cols[0], other_cols[1]
        
        return category_col, group_col, value_col
    
    def _identify_line_columns(self, columns: List[str], results: List[Dict[str, Any]]) -> tuple:
        """Identify x-axis, series, and y-axis columns for line charts."""
        # Find the numeric column (y-axis)
        y_col = None
        for col in columns:
            if all(isinstance(row[col], (int, float)) or row[col] is None for row in results):
                y_col = col
                break
        
        if not y_col:
            raise ValueError("No numeric column found for line chart y-axis")
        
        # Check for date/time column (x-axis)
        x_col = None
        for col in columns:
            if col != y_col and any(date_indicator in col.lower() for date_indicator in ['date', 'time', 'year', 'month']):
                x_col = col
                break
        
        if not x_col:
            # Use first non-numeric column as x-axis
            other_cols = [col for col in columns if col != y_col]
            x_col = other_cols[0]
        
        # Remaining column is series
        series_col = [col for col in columns if col not in [x_col, y_col]][0]
        
        return x_col, series_col, y_col
    
    def _identify_scatter_columns(self, columns: List[str], results: List[Dict[str, Any]]) -> tuple:
        """Identify x, y, and group columns for scatter plots."""
        # Find numeric columns
        numeric_cols = []
        for col in columns:
            if all(isinstance(row[col], (int, float)) or row[col] is None for row in results):
                numeric_cols.append(col)
        
        if len(numeric_cols) < 2:
            raise ValueError("Scatter plot requires at least 2 numeric columns")
        
        x_col, y_col = numeric_cols[0], numeric_cols[1]
        group_col = [col for col in columns if col not in [x_col, y_col]][0]
        
        return x_col, y_col, group_col
    
    def _generate_series_label(self, query: str, column_name: str) -> str:
        """Generate an intelligent series label using LLM."""
        try:
            prompt = f"""
            Given a healthcare data analysis query and a column name, provide a concise, 
            meaningful label for the data series in a chart.
            
            Query: "{query}"
            Column: "{column_name}"
            
            Examples:
            - Query: "How many patients have diabetes?" Column: "count" → "Patient Count"
            - Query: "Average age by gender" Column: "avg_age" → "Average Age"
            - Query: "Top 5 conditions" Column: "condition_count" → "Condition Frequency"
            
            Provide only the label, no explanation:
            """
            
            response = self.llm.invoke(prompt)
            return response.content.strip().replace('"', '')
            
        except Exception:
            # Fallback to column name cleanup
            return column_name.replace('_', ' ').title()
    
    def _format_with_llm(
        self, 
        chart_type: str, 
        results: List[Dict[str, Any]], 
        query: str,
        sql_query: Optional[str] = None
    ) -> Dict[str, Any]:
        """Fallback formatting using LLM for complex cases."""
        instructions = self.chart_instructions.get(chart_type, "")
        
        prompt = f"""
        You are a healthcare data visualization expert. Format the following SQL results 
        for a {chart_type} chart that will be displayed in a React frontend.
        
        Original Query: {query}
        SQL Query: {sql_query or "Not provided"}
        
        Data (first 5 rows): {json.dumps(results[:5], default=str)}
        Total Rows: {len(results)}
        
        Formatting Instructions:
        {instructions}
        
        Return ONLY the JSON data structure, no markdown or explanation.
        Ensure the output is valid JSON that can be parsed directly.
        """
        
        try:
            response = self.llm.invoke(prompt)
            formatted_data = json.loads(response.content.strip())
            return {"formatted_data_for_visualization": formatted_data}
            
        except json.JSONDecodeError:
            return {
                "error": "Failed to format data for visualization", 
                "raw_response": response.content if 'response' in locals() else "No response"
            }
        except Exception as e:
            return {
                "error": f"Visualization formatting failed: {str(e)}",
                "fallback_data": results[:10]  # Return first 10 rows as fallback
            }


