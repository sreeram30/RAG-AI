# 🌩️ CloudHalo Chatbot Backend

CloudHalo is a high-performance RAG (Retrieval-Augmented Generation) chatbot system powered by **FastAPI**, **Pinecone**, and **Ollama**. It is designed to ingest structured financial data and provide intelligent, data-driven answers through a local Large Language Model.

---

## 🏗️ Architecture & Flow

### End-to-End RAG Process
```mermaid
sequenceDiagram
    participant FE as Frontend (React)
    participant BE as Backend (FastAPI)
    participant RAG as RAG System (Pinecone)
    participant LLM as LLM (Ollama)

    FE->>BE: POST /api/chat { message, project_name }
    BE->>RAG: get_relevant_context(query, project_name)
    RAG->>RAG: Generate Embedding (MiniLM-L6)
    RAG-->>BE: Return Context Chunks (Scores > 0.2)
    BE->>BE: Augment Prompt (System Prompt + Context + Query)
    BE->>LLM: Stream Tokens (ollama.chat)
    LLM-->>FE: SSE Stream (Text Data)
```

---

## 🛣️ API Workflow & Function Map

### 1. Project Management
Used to organize knowledge into separate namespaces (silos).

*   **List Projects** (`GET /api/chat/projects`)
    1.  `app.routers.chat.get_projects()`
    2.  `rag_system_pinecone.list_project_names()`
    3.  `rag_system_pinecone.sync_project_namespaces()` (Connects to Pinecone if not initialized)
    4.  `pinecone_index.describe_index_stats()` (Fetches cloud namespaces from Pinecone API)

*   **Create Project** (`POST /api/chat/projects`)
    1.  `app.routers.chat.create_project(name)`
    2.  `rag_system_pinecone.create_project_namespace(name)`
    3.  `pinecone_index.upsert(...)` (Creates a namespace placeholder vector in Pinecone)

---

### 2. Knowledge Ingestion (RAG Upload)
Converts documents or structured financial JSON into searchable vectors.

*   **Upload Data** (`POST /api/chat/upload`)
    1.  `app.routers.chat.upload_knowledge(file, project_name)`
    2.  `rag_system_pinecone.project_exists(project_name)` (Validates namespace existence)
    3.  `rag_system_pinecone.ingest_jsonl_string(text, project_name)`
    4.  **Transformation**: If structured JSON is detected, it auto-summarizes fields (Ticker, EPS, Revenue) into a searchable text block.
    5.  `rag_system_pinecone.ingest_document(text, metadata)`
    6.  `pinecone_index.upsert(vectors)`

---

### 3. Conversational AI (Chat)
The core loop that combines user questions with retrieved knowledge.

*   **Chat with Context** (`POST /api/chat`)
    1.  `app.routers.chat.chat_endpoint()`
    2.  `app.services.chat_service.get_or_create_conversation()`
    3.  `app.services.chat_service.chat_completion_stream(...)`
    4.  `rag_system_pinecone.get_relevant_context(message, project_name)`
    5.  **Retrieval**: Queries Pinecone with a similarity threshold of **0.2**.
    6.  **Logging**: Terminal prints `🎯 RAG Match found` with the similarity score.
    7.  `Ollama.chat(options={"num_ctx": 2048})` (Memory-optimized execution to prevent OOM)

---

### 4. System Health
*   **Health Check** (`GET /api/health`)
    1.  `app.routers.health.health_check()`
    2.  Returns: App Name, Version, and Timestamp.

---

## 🛠️ Configuration
All settings are managed via the `.env` file in the `Backend` directory:
- `PINECONE_API_KEY`: Connection to the cloud vector DB.
- `LLM_MODEL`: The Ollama model name (e.g., `phi3.5`).
- `PORT`: Default is `8002`.

## 🚀 Running the App
1. Ensure the **Virtual Environment** is active (`venv\Scripts\activate`).
2. Run via the VS Code Debugger (F5) or use:
   ```bash
   uvicorn run:app --reload --port 8002
   ```
