# Development Plan

Implement incrementally.

## Phase 1

Project setup

- FastAPI
- Configuration
- Logging
- Health endpoint

---

## Phase 2

Document upload

Support

- PDF
- DOCX
- TXT

Extract text.

Store original files locally.

---

## Phase 3

Chunking

Implement RecursiveCharacterTextSplitter.

Configurable:

- chunk_size
- chunk_overlap

---

## Phase 4

Embeddings

Generate embeddings.

Store in Qdrant.

---

## Phase 5

Question Answering

Workflow

Question

↓

Generate embedding

↓

Similarity search

↓

Top 5 chunks

↓

Prompt

↓

LLM

↓

Return answer with citations

---