# AI Knowledge Assistance — RAG Backend

A simple, modular Retrieval-Augmented Generation (RAG) backend built with FastAPI, LangChain, Qdrant, and provider-agnostic AI services. This project implements document upload, parsing, chunking, embedding storage (Qdrant), and a question-answering API backed by a local vector store. It uses Groq (LLM) and HuggingFace sentence-transformers (embeddings) by default.

Features
- Upload PDF/DOCX/TXT documents and extract text
- Configurable chunking (size & overlap)
- Embedding generation using HuggingFace sentence-transformers (BAAI/bge-small-en-v1.5)
- Vector indexing and search using Qdrant
- Question answering workflow that retrieves relevant chunks and queries an LLM
- Config-driven via environment variables and .env

Tech stack
- Python 3.12
- FastAPI
- LangChain
- Qdrant (qdrant-client)
- SQLite (metadata)
- PyMuPDF, python-docx
- Pydantic v2, structlog

Quick start (development)
1. Clone repository
   git clone <repo-url>
   cd ai-knowledge-assistance

2. Create and activate virtual environment
   python -m venv .venv
   .\.venv\Scripts\activate

3. Install dependencies
   .\.venv\Scripts\pip install -r requirements.txt
   # or
   pip install -e .

4. Create `.env` in project root with at least:
   GROQ_API_KEY=<your-groq-api-key>
   EMBEDDING_PROVIDER=huggingface
   LLM_PROVIDER=groq
   EMBEDDING_MODEL=BAAI/bge-small-en-v1.5
   LLM_MODEL=llama-3.3-70b-versatile
   QDRANT_URL=http://localhost:6333

5. Start Qdrant (local)
   docker run -p 6333:6333 qdrant/qdrant:v1.7.0

6. Run the application
   .\.venv\Scripts\python -m uvicorn app.main:app --reload

7. Open API docs
   http://localhost:8000/docs

Configuration
All settings live in `app/core/config.py` and are loaded from environment variables (or a `.env` file). Key variables:
- GROQ_API_KEY (required for Groq LLM)
- EMBEDDING_PROVIDER (default: huggingface)
- LLM_PROVIDER (default: groq)
- EMBEDDING_MODEL (default: BAAI/bge-small-en-v1.5)
- LLM_MODEL (default: llama-3.3-70b-versatile)
- QDRANT_URL (default: http://localhost:6333)
- QDRANT_API_KEY (optional - cloud)
- COLLECTION_NAME (default: documents)
- CHUNK_SIZE, CHUNK_OVERLAP

API Endpoints
- POST /documents/upload — upload files (PDF/DOCX/TXT)
- GET /documents — list uploaded documents
- DELETE /documents/{id} — remove document and vectors
- POST /query — ask a question over uploaded documents
- GET /health — health check

Testing
- Unit and integration tests use pytest. Run:
  .\.venv\Scripts\pytest -q

Troubleshooting
- "Groq API key is required": ensure GROQ_API_KEY is set in .env or environment (for LLM). Ensure EMBEDDING_PROVIDER=huggingface for embeddings.
- "Failed to connect to Qdrant": ensure Qdrant is running at QDRANT_URL

Security
- Never commit `.env` or secret keys to git. Use environment variables in production.
- Rotate API keys periodically and set usage limits as needed.

Contributing
- Follow existing project structure: keep business logic in services, repositories handle DB access, and routes only validate/call services.
- Run tests before opening PRs.

License
Specify project license here.

Contact
For help or issues, open an issue in the repository or contact the maintainer.