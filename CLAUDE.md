# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Law-Sight is a Korean legal AI assistant that analyzes case facts using the **IRAC framework** (Issue, Rule, Application, Conclusion). It combines BM25 keyword search and Chroma vector search (hybrid retrieval) with GPT-4o to generate structured legal analyses.

## Repository Layout

```
Law-Sight/
├── c/
│   ├── backend/         # FastAPI app (Python)
│   │   ├── app/
│   │   │   ├── api/v1/      # Route handlers
│   │   │   ├── chains/      # IRAC stage chains (Stage 1-3)
│   │   │   ├── services/    # Business logic
│   │   │   ├── retrievers/  # BM25 + Chroma retriever implementations
│   │   │   ├── repositories/# SQLite data access
│   │   │   ├── schemas/     # Pydantic request/response models
│   │   │   ├── core/        # Config (env vars, paths)
│   │   │   └── data/        # Indices (chroma/, bm25/) and processed data
│   │   ├── main.py          # FastAPI app factory
│   │   └── requirements.txt
│   └── scripts/         # One-time data indexing scripts
│       ├── build_chroma_index.py
│       ├── build_bm25_index.py
│       └── ingest_documents.py
├── frontend/            # React UI (Vite)
└── lawsight_mvp.db      # SQLite database (project root)
```

## Running the Project

### Backend
```powershell
cd c/backend
# First time: create venv and install deps
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt

# Start API server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
# Docs: http://localhost:8000/docs
```

### Frontend
```powershell
cd frontend
npm install
npm run dev
# UI: http://localhost:5173
```

### Rebuilding Indices
Run these scripts when the SQLite database is updated:
```powershell
cd c/scripts
python build_chroma_index.py    # Rebuild Chroma vector index
python build_bm25_index.py      # Rebuild BM25 pickle index
```

## Architecture

### Request Flow (Case Analysis)
```
Frontend POST /api/v1/analysis/case
  → IRACService.analyze_case()
      → PreprocessService  (normalize text)
      → IRACStage1Chain    (LLM: extract issues, summarize case)
      → HybridRetriever    (BM25 + Chroma → RRF merge)
      → IRACStage2Chain    (LLM: map issues to retrieved docs)
      → IRACStage3Chain    (LLM: apply law, generate conclusion)
  ← JSON response with full IRAC result
```

### Hybrid Retrieval
`HybridRetriever` merges results from two retrievers using **Reciprocal Rank Fusion (RRF)**:
- `BM25Retriever` — loads a pickle index from `data/indices/bm25/`
- `ChromaRetriever` — queries Chroma collection `"precedents"` using KoSBERT embeddings (`jhgan/ko-sbert-nli`)

Default weights: `BM25_WEIGHT=0.4`, `VECTOR_WEIGHT=0.6` (configurable in `.env`).

### Configuration
`c/backend/.env` holds all runtime config. Key variables:
- `OPENAI_API_KEY` — required for LLM calls (GPT-4o)
- `EMBEDDING_MODEL_NAME` — sentence-transformer model name
- `BM25_WEIGHT` / `VECTOR_WEIGHT` — hybrid search blend
- `DEFAULT_TOP_K` — default retrieval count

`app/core/config.py` loads `.env` and also resolves all data directory paths (indices, raw, processed, SQLite).

### Data Storage
- **SQLite** (`lawsight_mvp.db` at project root): Tables `TB_CASE`, `TB_CASE_CHUNK`, `TB_JUDGMENT`, `TB_SEARCH_SESSION`
- **Chroma** (`c/backend/app/data/indices/chroma/`): persistent vector store
- **BM25** (`c/backend/app/data/indices/bm25/`): pickle file

### Frontend ↔ Backend
The React frontend (`frontend/`) calls the FastAPI backend at `http://localhost:8000`. Both services must be running simultaneously during development. Schema changes to the API require updating Pydantic models in `app/schemas/` **and** the corresponding frontend API calls.

## MVP Limitations (from README)
- BM25/vector score normalization is not yet properly tuned
- Elasticsearch is not integrated (using in-process BM25 instead)
- IRAC Stages 2 and 3 chains have placeholder LLM logic that needs expansion
- Embedding model may be upgraded from MiniLM to a full KoBERT variant
