# NestAssist — Family Wealth Intelligence Assistant

NestAssist is an AI-powered family wealth intelligence assistant built for the WealthNest case study challenge. It helps Indian families understand their financial position using natural language, combining deterministic Python financial analytics, PyMuPDF PDF ingestion, ChromaDB vector retrieval (`all-MiniLM-L6-v2`), and grounded Gemini responses (`google-genai`).

> **Demo Notice:** All family profiles, bank balances, investments, insurance policies, and expenses are synthetic demo data. No real WealthNest accounts or credentials are connected.

## Features

- **Family Wealth Dashboard**: Net worth, total assets, liabilities, monthly savings, asset allocation donut chart, 6-month expense bar chart, recent transactions, upcoming obligations, and data-derived financial snapshot insights.
- **Source-Grounded AI Assistant**: Query classification, ChromaDB semantic retrieval with relevance thresholding, deterministic `Decimal` financial tool execution, structured JSON validation, confidence badges (`high` / `medium` / `low`), and expandable PDF page citations.
- **PDF Document Ingestion**: Upload `.pdf` files, extract page-level text via PyMuPDF (`fitz`), clean and chunk (~500 tokens, 80-token overlap), embed with `all-MiniLM-L6-v2`, and persist in ChromaDB.
- **Automated Evaluation Pipeline**: 11-case benchmark measuring retrieval hit rate, source recall, deterministic calculation accuracy, and unsupported-query rejection rate.

## Architecture

```mermaid
flowchart LR
    U["User (React + Vite + Tailwind)"] -->|"REST /api/*"| API["FastAPI Backend"]
    API -->|"Deterministic Decimal Math"| Tools["Financial Analytics Engine"]
    API -->|"PDF Upload (PyMuPDF)"| Ingest["Chunking & Metadata"]
    Ingest -->|"all-MiniLM-L6-v2"| Chroma["ChromaDB Vector Store"]
    API -->|"Semantic Query + Threshold"| Chroma
    Chroma -->|"Relevant Chunks"| Gemini["Gemini Service (google-genai)"]
    Tools -->|"Verified Totals"| Gemini
    Gemini -->|"Validated JSON + Citations"| U
```

## Technology Stack

- **Frontend**: React, Vite, Tailwind CSS, React Router, Recharts, Lucide React, Axios
- **Backend**: Python 3.11+, FastAPI, Pydantic, Uvicorn, Pandas, PyMuPDF (`fitz`)
- **AI & Retrieval**: `google-genai` SDK (`gemini-helium` default, replacing deprecated `gemini-2.5-flash`), `sentence-transformers` (`all-MiniLM-L6-v2`), ChromaDB
- **Testing**: Pytest, FastAPI `TestClient`

## RAG Pipeline

1. **Query Classification**: Routes queries into `Portfolio analytics`, `Transactions`, `Insurance`, `Financial documents`, or `General financial information`.
2. **Semantic Retrieval**: Embeds the query with `all-MiniLM-L6-v2` and queries ChromaDB, filtering out chunks below `RAG_RELEVANCE_THRESHOLD`.
3. **Deterministic Tool Execution**: Calls `Decimal`-backed Python analytics functions for numerical questions so Gemini never invents or estimates totals.
4. **Grounded Generation & Validation**: Sends retrieved chunks, verified tool outputs, and strict system instructions to Gemini, validating the structured JSON response (`answer`, `confidence`, `sources`, `limitations`). Returns HTTP `503` if `GEMINI_API_KEY` is unavailable.

## Evaluation Methodology

The evaluation suite (`/api/evaluation/run`) runs 14 benchmark cases covering net worth, investments, insurance renewal/premium/coverage, 6-month grocery spend, mutual fund allocation share, contradictory figures, missing fields (e.g., health insurance expiry, Sovereign Gold Bonds), and unrelated/unsupported queries (e.g., cryptocurrency, weather). It measures:
- **Retrieval Expected-Source Recall**: Fraction of supported queries retrieving the expected source document in top-k results.
- **Retrieval Precision**: Average fraction of retrieved chunks matching the expected source document.
- **Deterministic Calculation Accuracy**: Accuracy of `Decimal`-backed `financial_tools` outputs against expected values.
- **Citation Validity Rate**: Fraction of generated citations verified against actual retrieved `(document_name, page_number)` metadata.
- **Grounded Answer Correctness**: Deterministic verification that retrieved chunks and tool outputs contain the expected factual tokens (does not invoke live Gemini LLM calls).
- **Unsupported-Query Abstention Accuracy**: Fraction of unsupported, missing-field, and unrelated queries properly abstained by the evidence-gating layer.

## Installation & Running

### Environment Variables (`backend/.env`)

Copy `backend/.env.example` to `backend/.env` and set:

```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-helium
EMBEDDING_MODEL=all-MiniLM-L6-v2
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Run backend tests:

```bash
cd backend
python -m pytest -v
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Build frontend for production:

```bash
cd frontend
npm run build
```

## Screenshots

- *Overview Dashboard* (`/`) — Net worth KPIs, Asset Allocation donut chart, 6-month expense bar chart, and financial snapshot insights.
- *AI Assistant* (`/assistant`) — Conversational interface with suggested questions, confidence badges, and expandable PDF page citations.
- *Financial Documents* (`/documents`) — Seeded & uploaded PDFs with chunk counts and upload status.
- *Analytics & Evaluation* (`/analytics`) — Category expense table and live RAG evaluation metrics.

## Limitations & Future Improvements

- Requires a valid `GEMINI_API_KEY` on the backend for live `/api/chat` LLM synthesis (returns HTTP `503` when unconfigured).
- Uses synthetic single-family data (`Sharma Family`) rather than live bank or WealthNest account aggregation.
- Future improvements: multi-family authentication, OCR for scanned PDFs, and automated scheduled document refresh.
