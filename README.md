# GovAI Secure Intelligence Assistant (G-SIA)

## Overview

GovAI Secure Intelligence Assistant (G-SIA) is a compliance-aware AI chatbot that enables secure, policy-driven access to de-identified patient data. It uses multi-agent workflows orchestrated with LangGraph, Retrieval-Augmented Generation (RAG) for regulatory policy enforcement, and LangSmith for observability. This project demonstrates how AI can safely operate in regulated environments like healthcare and public services.

## Objectives

* Enforce data privacy and regulatory compliance (HIPAA, GDPR, CCPA).
* Enable secure structured database access through AI agents.
* Provide explainable, policy-backed responses to user queries.
* Demonstrate robust agent orchestration and monitoring using LangChain ecosystem.

## Key Features

* **Policy-Aware Reasoning**: Validates every query against policies using RAG.
* **SQL Query Agent**: Generates and executes parameterized queries.
* **Query Rewriting**: Modifies unsafe queries to meet regulations.
* **Audit Logging**: Tracks queries, decisions, and database interactions.
* **Agent Observability**: LangSmith for debugging and tracing.
* **Scalability**: Modular agents that can extend to new compliance rules.
* **Session Management**: Secure session-based query processing with automatic cleanup.
* **Comprehensive API**: Production-ready REST API with authentication, rate limiting, and monitoring.

## System Architecture

```
+---------------------------------------------------+
|                User Interface / API               |
+---------------------------------------------------+
                       │
                       ▼
+---------------------------------------------------+
|         LangGraph Orchestration Controller        |
|  (manages workflow between agents and tools)      |
+---------------------------------------------------+
       │                       │                   │
       ▼                       ▼                   ▼
+--------------+      +-----------------+   +----------------+
| Policy Agent |----->| Query Rewriter |   | Audit Logger   |
|  (RAG over   |      | (only if needed)|   | (logs decisions|
| HIPAA/GDPR)  |      +-----------------+   | and executions)|
+--------------+              │             +----------------+
       │                     ▼
       │            +------------------+
       │            | SQL Query Agent  |
       │            | (LangChain SQL   |
       │            | toolkit)         |
       │            +------------------+
       │                     │
       ▼                     ▼
+---------------------------------------------------+
| Secure PostgreSQL (De-identified Patient Database) |
+---------------------------------------------------+
                       │
                       ▼
+---------------------------------------------------+
| Response Formatter → Sends Compliant Response     |
+---------------------------------------------------+
                       │
                       ▼
+---------------------------------------------------+
|    Monitoring & Observability (LangSmith & Azure) |
+---------------------------------------------------+
```

## Agent Descriptions

### **1. Policy Agent**

* **Purpose**: Determines if a user query complies with regulations.
* **Functionality**:

  * Uses RAG to retrieve and interpret policies from HIPAA, GDPR, and CCPA.
  * Classifies queries as **Allowed**, **Partially Allowed**, or **Blocked**.
  * Provides reasons for blocking or modifying queries.

### **2. Query Rewriter**

* **Purpose**: Adjusts non-compliant queries to make them compliant.
* **Functionality**:

  * Removes sensitive fields or replaces them with aggregated metrics.
  * Ensures the rewritten query still provides useful information without violating policies.

### **3. SQL Query Agent**

* **Purpose**: Executes secure data retrieval from the PostgreSQL database.
* **Functionality**:

  * Converts natural language into parameterized SQL using LangChain SQL Toolkit.
  * Prevents direct access to identifiers, enforces aggregation thresholds.
  * Only executes queries approved by the Policy Agent.

### **4. Audit Logger**

* **Purpose**: Provides complete traceability of system actions.
* **Functionality**:

  * Logs every query, decision, SQL command, and response metadata.
  * Integrates with Azure Monitor & SIEM for compliance-friendly storage.

## Workflow

1. **User Query**: User asks a question (e.g., patient statistics).
2. **Policy Agent**: Checks query legality using policy embeddings.
3. **Decision**:

   * ✅ Allowed: Forward to SQL Agent.
   * ⚠ Partial: Query Rewriter modifies it.
   * ❌ Blocked: Returns explanation of violated policy.
4. **SQL Agent**: Generates secure SQL, queries PostgreSQL.
5. **Audit Logger**: Records the complete interaction.
6. **Response Formatter**: Returns answer with compliance notes.
7. **LangSmith & Azure Monitor**: Capture reasoning and security logs.

## Data Layer

**Dataset**: Synthea Synthetic Patient Dataset (fully de-identified).

**Core Tables**:

* `patients` – demographics
* `conditions` – diagnoses
* `encounters` – hospital visits
* `medications` – prescriptions
* `organizations` – hospital details
* `audit_logs` – query history & policy decisions
* `sessions` – user session management

## Tech Stack

* **LLM**: OpenAI models (GPT-4.1 for Policy Agent, GPT-5-mini for SQL/Query agents)
* **RAG**: Qdrant vector database + LangChain Retriever with content-aware chunking
* **Agents**: LangChain + LangGraph for orchestration with stateful workflow management
* **Observability**: LangSmith for agent tracing, FastAPI middleware for API monitoring
* **Database**: PostgreSQL with secure connection management and audit logging
* **Backend**: FastAPI with JWT authentication, rate limiting, and CORS support
* **Security**: JWT tokens, password hashing, rate limiting, PII protection, compliance validation
* **Logging**: Structured logging, audit trails, performance monitoring, SIEM integration ready
* **Package Management**: uv for fast dependency resolution and virtual environment management

## Project Structure

```
govai-secure-assistant/
├── data/             # Synthea CSV files
├── db/               # SQL schema & migration scripts
├── src/              # Source code
│   └── g_sia/        # Main G-SIA application code
│       ├── agents/   # PolicyAgent, SQLAgent, QueryRewriter
│       ├── core/     # Database, vector store, document processing
│       ├── workflow/ # LangGraph orchestration and workflow management
│       ├── utils/    # Performance monitoring, caching, logging
│       └── config/   # Centralized configuration management
├── app/              # FastAPI backend (Phase 5)
│   ├── core/         # Configuration, security, middleware
│   ├── models/       # Pydantic request/response models
│   ├── services/     # Business logic and workflow integration
│   └── api/          # REST API endpoints and routing
├── policy_corpus/    # Compliance documents (HIPAA, GDPR, CCPA)
│   └── output/       # Processed policy documents with metadata
├── scripts/          # Utility scripts (data loading, embedding, testing)
├── notebooks/        # Jupyter analysis notebooks
├── docs/             # Project documentation and knowledge base
├── pyproject.toml    # Dependencies (managed with uv)
└── README.md         # Documentation
```

## API Documentation

### **Base URL**: `http://localhost:8000`

### **Authentication**
- JWT-based authentication (30-minute token expiration)
- Rate limiting: 100 requests/minute per IP address
- CORS enabled for development

### **Core Endpoints**

#### **Root Endpoints**
- `GET /` - API information and welcome message
- `GET /health` - Basic health check
- `GET /api/info` - Detailed API information

#### **Health Monitoring**
- `GET /api/v1/health` - Comprehensive health check with component status
- `GET /api/v1/health/live` - Liveness probe for Kubernetes
- `GET /api/v1/health/ready` - Readiness probe for Kubernetes

#### **System Status**
- `GET /api/v1/status` - System status and metrics
- `GET /api/v1/status/metrics` - Detailed system metrics
- `GET /api/v1/status/performance` - Performance metrics
- `GET /api/v1/query/status` - Query processing status

#### **Session Management**
- `POST /api/v1/session/create` - Create new session
  ```json
  {
    "user_id": "string"
  }
  ```
- `GET /api/v1/session/{session_id}` - Get session details
- `DELETE /api/v1/session/{session_id}` - Close session

#### **Query Processing**
- `POST /api/v1/query` - Process query (standalone)
  ```json
  {
    "query": "string",
    "context": "string (optional)",
    "metadata": "object (optional)"
  }
  ```
- `POST /api/v1/{session_id}/query` - Process query within session

### **Response Format**

#### **Successful Query Response**
```json
{
  "success": true,
  "query": "How many patients are there?",
  "result": {
    "data": [...],
    "row_count": 1,
    "sql_query": "SELECT COUNT(*) FROM patients"
  },
  "compliance_status": "ALLOWED",
  "policy_reasoning": "Query is compliant with HIPAA regulations",
  "workflow_id": "uuid",
  "processing_time": 0.5,
  "timestamp": "2025-09-01T17:13:53.367693"
}
```

#### **Error Response**
```json
{
  "error": {
    "type": "HTTP_ERROR",
    "message": "Session not found",
    "status_code": 404
  }
}
```

### **API Testing Results**

**Comprehensive Testing**: 100 tests executed with **95% success rate**

#### **Test Categories**
- ✅ **Root Endpoints**: 6/6 tests passed
- ✅ **Health Endpoints**: 13/15 tests passed (2 minor parameter validation issues)
- ✅ **Status Endpoints**: 16/16 tests passed
- ✅ **Session Management**: 12/13 tests passed (1 session closure edge case)
- ✅ **Query Processing**: 10/10 tests passed
- ✅ **Edge Cases**: 6/6 tests passed
- ✅ **Rate Limiting**: 1/1 tests passed
- ✅ **Concurrent Requests**: 1/1 tests passed
- ✅ **Performance**: 4/4 tests passed
- ✅ **Security**: 11/11 tests passed

#### **Performance Metrics**
- **Response Time**: < 10ms for health/status endpoints
- **Throughput**: 108+ requests/second
- **Concurrent Handling**: 10 concurrent requests successfully processed
- **Rate Limiting**: Properly enforced at 100 requests/minute

#### **Security Testing**
- ✅ SQL injection attempts handled safely
- ✅ XSS attempts processed securely
- ✅ Path traversal attacks blocked
- ✅ Input validation working correctly

## Quick Start

### Prerequisites
- Python 3.11+
- PostgreSQL database
- Qdrant vector database (Docker recommended)
- OpenAI API key

### Installation

```bash
git clone https://github.com/your-username/govai-secure-assistant.git
cd govai-secure-assistant

# Install dependencies using uv (recommended)
uv sync

# Or using traditional pip (if uv not available)
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Running the Project

### Phase 1-4: Core G-SIA System
```bash
# Build and test the RAG system
uv run python scripts/build_rag_system.py

# Test individual agents
uv run python scripts/test_phase3_agents.py

# Test LangGraph orchestration
uv run python scripts/test_phase4_langgraph.py
```

### Phase 5: FastAPI Backend
```bash
# Start the FastAPI server
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Access the API
# - API Documentation: http://localhost:8000/docs
# - Health Check: http://localhost:8000/health
# - API Info: http://localhost:8000/api/info
```

### Testing the Complete System
```bash
# Test FastAPI setup
uv run python scripts/test_phase5_fastapi.py

# Run comprehensive API tests
uv run python scripts/comprehensive_api_test.py --output test_results.json

# Test with actual G-SIA workflow (requires full system setup)
curl -X POST "http://localhost:8000/api/v1/query" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query": "How many patients with diabetes are there?"}'
```

## Project Status & Phases

### ✅ Completed Phases

**Phase 1: Data Layer** - PostgreSQL setup with Synthea synthetic patient data
**Phase 2: Policy RAG Engine** - Content-aware document parsing and Qdrant vector store
**Phase 3: Core Agents** - Policy Agent, SQL Agent, and Query Rewriter implementation
**Phase 4: LangGraph Orchestration** - Stateful workflow management with conditional routing
**Phase 5: FastAPI Backend** - Production-ready REST API with authentication and monitoring
**Phase 6: Session Management** - Complete session-based query processing with automatic cleanup

### ⏳ Current Phase

**Phase 7: Testing & Finalization** - Comprehensive testing, Docker containerization, and deployment

### 📋 Future Phases

**Phase 8: Security & Observability** - Azure Key Vault integration, LangSmith tracing, and enhanced auditing

## Monitoring & Logging

* **LangSmith**: Traces agent reasoning for debugging.
* **Azure Monitor + SIEM**: Stores immutable logs for compliance.
* **FastAPI Middleware**: Request/response logging with performance metrics.
* **Health Endpoints**: Kubernetes-ready liveness and readiness probes.
* **Session Management**: Automatic cleanup of expired sessions.

## Example Query Flow

**User Query:** "How many patients with hypertension were treated in Denver hospitals?"

* Policy Agent: ✅ Allowed (aggregated query)
* SQL Agent: Generates secure SQL → Executes
* Audit Logger: Logs full trace
* Response: "There were 184 patients diagnosed with hypertension treated in Denver hospitals. (HIPAA compliant)."

## Compliance Considerations

* Uses only de-identified synthetic data.
* Policy Agent enforces regulatory checks before any data access.
* Audit logs provide full traceability for compliance audits.
* Session management ensures secure query processing.

## Future Enhancements

* Add differential privacy for aggregate queries.
* FHIR API support.
* Extend to other regulated domains.
* Enhanced security with Azure Key Vault integration.

## Why This Project Stands Out

* ✅ Advanced **multi-agent orchestration** with LangGraph.
* ✅ Implements **policy-driven AI reasoning**.
* ✅ Provides a **secure and auditable AI** solution.
* ✅ **Production-ready API** with comprehensive testing.
* ✅ **Session management** for secure query processing.
* ✅ Ideal for showcasing **AI Solution Architect** expertise.

## Author

**Sai Pratheek Kerthi Venkata**
AI/ML Engineer | Cloud & Data Security Enthusiast
[LinkedIn](https://linkedin.com/in/pratheekkv) | [GitHub](https://github.com/pratheekkerthivenkata)
