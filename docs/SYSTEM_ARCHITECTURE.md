# G-SIA System Architecture

This document provides a detailed overview of the G-SIA (GovAI Secure Intelligence Assistant) system architecture, including the roles and response structures of its agents, the LangGraph orchestration flow, and the final response structure.

## 1. Agent Implementation and Response Structures

The G-SIA system is composed of several specialized agents that work together to process user queries in a secure and compliant manner.

### 1.1 `PolicyAgent`

The `PolicyAgent` is the first point of contact for any user query. It is responsible for analyzing the query against a corpus of compliance documents (HIPAA, GDPR, CCPA) to determine if it is compliant.

-   **Source Code:** `src/g_sia/agents/policy_agent_simple.py`
-   **Core Logic:** Uses a RAG (Retrieval-Augmented Generation) pipeline over a vector store of policy documents to classify the query.
-   **Verdict:** Returns one of three verdicts: `ALLOW`, `REWRITE`, or `BLOCK`.

#### Response Structure

The `get_policy_verdict` method returns a JSON object with the following structure:

```json
{
    "verdict": "ALLOW|REWRITE|BLOCK",
    "reasoning": "Detailed explanation of the decision, citing specific policies.",
    "violated_policies": ["List of specific policy violations with section references"],
    "suggested_modifications": "If REWRITE, suggestions on how to modify the query.",
    "risk_level": "LOW|MEDIUM|HIGH",
    "applicable_regulations": ["HIPAA|GDPR|CCPA sections that apply"],
    "compliance_requirements": ["Specific requirements that must be met"],
    "confidence_score": 0.95
}
```

### 1.2 `QueryRewriter`

If the `PolicyAgent` returns a `REWRITE` verdict, the `QueryRewriter` modifies the original query to make it compliant while preserving the user's analytical intent.

-   **Source Code:** `src/g_sia/agents/query_rewriter_simple.py`
-   **Core Logic:** Uses an LLM to rewrite the query based on identified violations and compliance requirements. Common strategies include removing PII and adding aggregation.

#### Response Structure

The `rewrite_query` method returns a JSON object with the following structure:

```json
{
    "success": true,
    "rewritten_query": "The compliant version of the query.",
    "rewrite_strategy": "Primary strategy used (e.g., 'add_aggregation').",
    "changes_made": ["List of specific changes made."],
    "compliance_rationale": "How the rewritten query addresses compliance issues.",
    "data_utility_preserved": "How analytical value is maintained.",
    "additional_safeguards": ["Any additional recommended safeguards."],
    "confidence_score": 0.95,
    "original_query": "The original user query.",
    "violations_found": ["Types of violations found in the original query."],
    "model_used": "The LLM model used for rewriting."
}
```

### 1.3 `SQLAgent`

The `SQLAgent` is responsible for converting a compliant natural language query (either the original or the rewritten one) into a secure SQL query and executing it against the database.

-   **Source Code:** `src/g_sia/agents/sql_agent_simple.py`
-   **Core Logic:** Uses an LLM with schema context to generate a SQL query. It includes security validations to prevent forbidden operations (e.g., `DROP`, `DELETE`) and direct PII access.

#### Response Structure

The `process_query` method returns a JSON object with the following structure:

```json
{
    "success": true,
    "data": [
        {"column1": "value1", "column2": "value2"},
    ],
    "row_count": 10,
    "generated_sql": "SELECT COUNT(*) FROM patients WHERE ... LIMIT 100;",
    "query": "The natural language query used for SQL generation."
}
```
In case of failure, `success` is `false` and an `error` field is included.

### 1.4 `ResponseFormatter`

The `ResponseFormatter` is the final agent in the chain. It synthesizes the results from the entire workflow into a concise, analyst-style summary for the end-user. It also includes logic for recommending and formatting data for visualizations.

-   **Source Code:** `src/g_sia/agents/response_formatter.py`
-   **Core Logic:** Uses an LLM to generate a summary based on the final workflow state. It also invokes a `VisualizationDetector` to determine if a chart is appropriate for the results.

#### Response Structure

The `format_response` method returns a JSON object containing the final summary and, if applicable, visualization data.

```json
{
    "success": true,
    "summary": "A concise, data-driven summary of the findings.",
    "model_used": "gpt-4",
    "should_visualize": true,
    "visualization_type": "bar",
    "visualization_reason": "Data is suitable for a bar chart representation.",
    "visualization_data": {
        "title": "Patient Count by Condition",
        "labels": ["Diabetes", "Hypertension"],
        "datasets": [{
            "label": "Patient Count",
            "data": [150, 200]
        }]
    }
}
```

## 2. LangGraph Orchestration

The entire multi-agent workflow is orchestrated using LangGraph, which manages the state and routing between the different agents.

-   **Source Code:** `src/g_sia/graph/orchestrator.py`

### 2.1 Workflow State

A `WorkflowState` dataclass (`src/g_sia/graph/workflow_state.py`) is used to maintain the state throughout the process. It is a simple dictionary-backed class that tracks all inputs and outputs from each step.

**Key Fields:**
-   `query`: The initial user query.
-   `workflow_id`: A unique identifier for the session.
-   `status`: The current status of the workflow (e.g., `POLICY_CHECK`, `SQL_EXECUTION`).
-   `verdict`: The verdict from the `PolicyAgent`.
-   `rewritten_query`: The compliant query from the `QueryRewriter`.
-   `sql_query`: The generated SQL query.
-   `data`: The results from the database.
-   `summary`: The final JSON summary object.
-   `should_visualize`: A boolean indicating if a visualization is recommended.
-   `visualization_data`: The formatted data for the chart.

### 2.2 Workflow Nodes

The workflow is defined by a series of nodes, each corresponding to an agent's function:

-   `policy_check`: Invokes the `PolicyAgent`.
-   `query_rewrite`: Invokes the `QueryRewriter`.
-   `sql_execution`: Invokes the `SQLAgent`.
-   `blocked_response`: A terminal node for blocked queries.
-   `response_format`: Invokes the `ResponseFormatter` to generate the final output.

### 2.3 Conditional Routing

The core of the orchestration is the conditional routing logic that directs the workflow based on the `PolicyAgent`'s verdict.

-   **`ALLOW`:** The workflow proceeds directly from `policy_check` to `sql_execution`.
-   **`REWRITE`:** The workflow is routed from `policy_check` to `query_rewrite`, and then to `sql_execution`.
-   **`BLOCK`:** The workflow is routed from `policy_check` to the `blocked_response` node and then to `response_format` to generate a final blocked message.

## 3. Orchestrator Final Response Structure

The `GSIAOrchestrator.process_query` method returns a final, comprehensive JSON object that consolidates all information from the workflow execution. This structure is generated by the `format_result` function in `src/g_sia/graph/workflow_state.py`.

```json
{
    "success": true,
    "workflow_id": "a4b8cde1",
    "status": "completed",
    "query": "Show me a list of patients by state",
    "verdict": "REWRITE",
    "processing_time": 7.89,
    "reasoning": "The query requests a list of individual records, which violates the minimum necessary principle. It should be rewritten to provide aggregate statistics.",
    "risk_level": "MEDIUM",
    "violated_policies": ["HIPAA Minimum Necessary Rule"],
    "applicable_regulations": ["HIPAA"],
    "compliance_requirements": ["Queries should return aggregate data instead of individual records."],
    "rewritten_query": "What is the total number of patients in each state?",
    "rewrite_strategy": "add_aggregation",
    "sql_query": "SELECT \"STATE\", COUNT(\"Id\") as patient_count FROM patients GROUP BY \"STATE\" ORDER BY patient_count DESC LIMIT 100;",
    "row_count": 5,
    "data": [
        {"STATE": "Massachusetts", "patient_count": 50},
        {"STATE": "New York", "patient_count": 45},
        {"STATE": "California", "patient_count": 42},
        {"STATE": "Texas", "patient_count": 38},
        {"STATE": "Florida", "patient_count": 35}
    ],
    "summary": {
        "policy_agent_verdict": "REWRITE",
        "rewritten_query": "What is the total number of patients in each state?",
        "reason": "Adjusted to comply with the HIPAA minimum necessary rule.",
        "summary": "The analysis shows the distribution of patients across different states, with Massachusetts having the highest count. A bar chart is available for a visual comparison.",
        "result": [
            {"STATE": "Massachusetts", "patient_count": 50},
            {"STATE": "New York", "patient_count": 45},
            {"STATE": "California", "patient_count": 42},
            {"STATE": "Texas", "patient_count": 38},
            {"STATE": "Florida", "patient_count": 35}
        ]
    },
    "summary_success": true,
    "summary_model": "gpt-4",
    "should_visualize": true,
    "visualization_type": "bar",
    "visualization_reason": "The query asks for a breakdown by category, which is suitable for a bar chart.",
    "visualization_data": {
        "title": "Patient Distribution by State",
        "labels": ["Massachusetts", "New York", "California", "Texas", "Florida"],
        "datasets": [
            {
                "label": "Number of Patients",
                "data": [50, 45, 42, 38, 35]
            }
        ]
    }
}
```
