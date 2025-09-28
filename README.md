# GovAI Secure Intelligence Assistant (G-SIA)

## Overview

GovAI Secure Intelligence Assistant (G-SIA) is a compliance-aware AI chatbot that enables secure, policy-driven access to de-identified patient data. It uses a multi-agent workflow orchestrated with LangGraph to enforce regulatory policies (HIPAA, GDPR, CCPA), rewrite non-compliant queries, execute secure database queries, and deliver final responses as insightful summaries with optional data visualizations.

This project follows a "Simple is Better Than Complex" philosophy, prioritizing a clean, maintainable, and production-ready architecture.

## Objectives

*   Enforce data privacy and regulatory compliance (HIPAA, GDPR, CCPA).
*   Enable secure, aggregated, and compliant access to a structured healthcare database.
*   Provide explainable, policy-backed responses with integrated data visualizations.
*   Demonstrate a robust, simplified, and observable agentic workflow using the LangChain ecosystem.

## Key Features

*   **Policy-Aware Reasoning**: Validates every query against compliance documents using a RAG pipeline with a Qdrant vector store.
*   **Query Rewriting**: Automatically modifies non-compliant queries (e.g., requests for PII) to be compliant while preserving analytical intent.
*   **Secure SQL Agent**: Generates and executes secure, read-only SQL queries against a PostgreSQL database.
*   **Automated Data Visualization**: Detects opportunities for visualization and formats data for frontend rendering (Bar, Pie, Line, Scatter charts).
*   **Insightful Summaries**: A final `ResponseFormatter` agent synthesizes the results into a concise, analyst-style summary.
*   **Comprehensive Observability**: Leverages LangSmith for detailed tracing and debugging of the entire agentic workflow.

## System Architecture

The G-SIA system uses LangGraph to orchestrate a workflow where a user query passes through a series of agents, each with a specific responsibility.

```
+---------------------------------------------------+
|                User Interface / API               |
+---------------------------------------------------+
                       │
                       ▼
+---------------------------------------------------+
|         LangGraph Orchestrator (`orchestrator.py`)|
|      (Manages state and routing between nodes)    |
+---------------------------------------------------+
       │                      │                  
       ▼                      ▼                  
+--------------+      +-----------------+   
| Policy Agent |----->| Query Rewriter  |
| (RAG, gives         | (if verdict is  |
| verdict:     |      |   `REWRITE`)    |
| ALLOW/REWRITE/|     +-----------------+   
| BLOCK)       |              │             
+--------------+              ▼
       │               +-----------------+
       │               |   SQL Agent     |
       └──────────────>| (Generates and  |
                       | executes secure |
                       | SQL)            |
                       +-----------------+
                              │
                              ▼
+---------------------------------------------------+
|               Response Formatter                  |
| (Summarizes results and prepares visualization)   |
+---------------------------------------------------+
                       │
                       ▼
+---------------------------------------------------+
|      Secure PostgreSQL Database (Synthea Data)    |
+---------------------------------------------------+
```

## Agent Descriptions

### 1. **Policy Agent**
*   **Purpose**: Determines if a user query complies with regulations.
*   **Functionality**:
    *   Uses RAG to retrieve relevant policies from a Qdrant vector store.
    *   Classifies queries with a verdict: **`ALLOW`**, **`REWRITE`**, or **`BLOCK`**.
    *   Provides detailed reasoning for its decision based on the retrieved policies.

### 2. **Query Rewriter**
*   **Purpose**: Modifies non-compliant queries to make them safe and compliant.
*   **Functionality**:
    *   Triggered only when the `Policy Agent` returns a `REWRITE` verdict.
    *   Removes requests for PII and converts queries asking for individual records into requests for aggregate statistics (e.g., counts, averages).

### 3. **SQL Agent**
*   **Purpose**: Converts a natural language query into secure SQL and executes it.
*   **Functionality**:
    *   Uses an LLM with database schema context to generate a secure, read-only SQL query.
    *   Includes multiple security checks, such as preventing forbidden keywords (`DROP`, `DELETE`) and requiring a `LIMIT` clause.

### 4. **Response Formatter**
*   **Purpose**: Synthesizes the final result into a user-friendly format.
*   **Functionality**:
    *   Generates a concise, analyst-style summary of the query result.
    *   Detects if the data is suitable for visualization and, if so, formats it into a chart-ready JSON structure for a frontend client.

## Workflow

1.  **User Query**: A user asks a question (e.g., "Show me the number of patients by state").
2.  **Policy Agent**: Checks the query against HIPAA, GDPR, and CCPA policies. Returns a verdict (`ALLOW`, `REWRITE`, or `BLOCK`).
3.  **Conditional Routing**:
    *   ✅ **`ALLOW`**: The query is sent directly to the `SQL Agent`.
    *   ⚠️ **`REWRITE`**: The query is sent to the `Query Rewriter` to be modified, and the rewritten query is then sent to the `SQL Agent`.
    *   ❌ **`BLOCK`**: The workflow terminates and a final response is generated explaining the policy violation.
4.  **SQL Agent**: Generates and executes a secure SQL query against the PostgreSQL database.
5.  **Response Formatter**: Receives the data, generates a summary, checks for visualization potential, and creates the final JSON response.
6.  **Observability**: The entire process is traced and logged in LangSmith for debugging and monitoring.

## Data Layer

**Dataset**: Synthea Synthetic Patient Dataset (fully de-identified).

**Core Tables**:

* `patients` – demographics
* `conditions` – diagnoses
* `encounters` – hospital visits
* `medications` – prescriptions
* `organizations` – hospital details
* `audit_logs` – query history & policy decisions

## Tech Stack

*   **LLM**: OpenAI models (via Azure)
*   **Orchestration**: LangChain & LangGraph
*   **Vector Store**: Qdrant
*   **Observability**: LangSmith
*   **Database**: PostgreSQL
*   **Backend**: FastAPI
*   **Dependency Management**: `uv`

## Project Structure

```
.
├── data/             # Synthea CSV files for data loading
├── db/               # SQL schema scripts
├── docs/             # Project documentation
├── policy_corpus/    # Compliance documents (HIPAA, GDPR, CCPA)
├── scripts/          # Utility scripts (data loading, testing)
├── src/
│   └── g_sia/        # Main G-SIA application code
│       ├── agents/   # Simple agents for each workflow step
│       ├── core/     # Core components (database, vector store)
│       ├── graph/    # LangGraph orchestration logic
│       └── utils/    # Utilities (visualization detector)
├── notebooks/        # Jupyter notebooks for exploration
└── pyproject.toml    # Dependencies managed with uv
```

## Installation

This project uses `uv` for dependency management, which handles both virtual environments and package installation.

```bash
# Clone the repository
git clone https://github.com/your-username/govai-secure-assistant.git
cd govai-secure-assistant

# Install dependencies and create the virtual environment
uv sync
```

## Running the Project

1.  **Load Data**:
    Run the data loading script to populate the PostgreSQL database with the Synthea dataset.
    ```bash
    uv run python scripts/load_data.py
    ```
2.  **Embed Policies**:
    Run the embedding script to process the policy documents and load them into the Qdrant vector store.
    ```bash
    uv run python scripts/embed_policies.py
    ```
3.  **Run the Chatbot**:
    Start the interactive chatbot to test the system.
    ```bash
    uv run python scripts/chatbot.py
    ```

## Example Query Flow

**User Query:** "Show me a list of patients for each state."

*   **Policy Agent**: ⚠️ **`REWRITE`** (Reason: Query requests individual records, which violates the minimum necessary principle).
*   **Query Rewriter**: Rewrites query to "What is the total number of patients in each state?".
*   **SQL Agent**: Generates and executes a secure `SELECT "STATE", COUNT(...)` query.
*   **Response Formatter**:
    *   **Summary**: "The analysis shows the distribution of patients across different states... A bar chart is available for a visual comparison."
    *   **Visualization**: Formats the data for a bar chart, as the result is a categorical breakdown.
*   **Final Response**: Returns a JSON object containing the summary, the original data, and the formatted visualization data.

## Why This Project Stands Out

*   ✅ **Simplified & Production-Ready**: A clean, maintainable multi-agent architecture.
*   ✅ **Policy-Driven AI**: Implements robust, RAG-based compliance checks.
*   ✅ **Integrated Data Visualization**: Automatically detects and prepares data for charts.
*   ✅ **Secure and Auditable**: Provides a fully observable and secure solution for interacting with sensitive data.

## Author

**Sai Pratheek Kerthi Venkata**
AI/ML Engineer | Cloud & Data Security Enthusiast
[LinkedIn](https://linkedin.com/in/pratheekkv) | [GitHub](https://github.com/pratheekkerthivenkata)
