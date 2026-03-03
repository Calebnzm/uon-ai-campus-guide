# 🎓 UoN AI Campus Guide

An intelligent, location-aware campus assistant for the **University of Nairobi** — built with Retrieval-Augmented Generation (RAG), Chain-of-Thought (CoT) reasoning, and semantic location search.

> **Computer Science Area:** Large Language Models (LLMs)  
> **Department:** Computing and Informatics, University of Nairobi  
> **Date:** December 2025

---

## The Problem

The University of Nairobi serves tens of thousands of students, staff, and visitors who constantly need quick, reliable answers to questions about academics, admissions, campus services, and physical locations. The existing information channels — scattered websites, notice boards, and in-person office visits — are slow, fragmented, and often confusing.

This project tackles that problem by leveraging modern AI techniques to create a **conversational campus assistant** that can:

- **Understand natural-language queries** about university policies, services, and campus life.
- **Reference official documents** rather than hallucinate — ensuring factual, source-backed answers.
- **Guide users to physical locations** on campus with Google Maps directions.
- **Reason step-by-step** through complex, multi-part questions using Chain-of-Thought prompting.

---

## How It Works — At a Glance

```
┌──────────────────────────────────────────────────────────────────────┐
│                         User Query                                   │
│              "Where is the undergraduate lab?"                       │
└──────────────────────┬───────────────────────────────────────────────┘
                       │
                       ▼
          ┌────────────────────────┐
          │     Flask REST API     │
          │   (JWT-Authenticated)  │
          └─────┬──────────┬───────┘
                │          │
       ┌────────▼──┐  ┌────▼──────────┐
       │ Document   │  │  Location     │
       │ Retriever  │  │  Retriever    │
       │ (FAISS)    │  │  (FAISS)      │
       └────┬───────┘  └────┬──────────┘
            │               │
            │  Top-k chunks │  Best-match building
            │               │  + Google Maps link
            ▼               ▼
       ┌────────────────────────────┐
       │   Context Augmentation     │
       │  (Documents + Locations)   │
       └────────────┬───────────────┘
                    │
                    ▼
       ┌────────────────────────────┐
       │   Gemini LLM (gemini-2.5) │
       │  Chain-of-Thought Prompt   │
       └────────────┬───────────────┘
                    │
                    ▼
       ┌────────────────────────────┐
       │  Structured Response       │
       │  answer + sources + maps   │
       └────────────────────────────┘
```

---

## System Architecture

The system follows a **client-server architecture** with a React frontend and a Python/Flask backend, connected through a REST API secured with JWT authentication.

### 1. Document Ingestion & Preprocessing

**Module:** `server/extraction_and_chunking/`

Official University of Nairobi PDFs (regulations, student guides, brochures, staff handbooks) are processed into searchable chunks:

| Step | What Happens |
|------|-------------|
| **Extract** | `pdfplumber` pulls text from PDFs; `pytesseract` OCR handles scanned documents |
| **Clean** | Repeated headers/footers are detected and removed; hyphenation and whitespace are normalized |
| **Chunk** | Documents are split into ~2,000 character segments with 400-character overlaps to preserve context across boundaries |
| **Classify** | Each document is automatically categorized (regulation, brochure, student guide, etc.) via metadata tagging |

The output is a JSONL corpus stored in `server/processed/` — each chunk carries its source filename, page range, and document type.

### 2. Dual Vector Stores (FAISS)

The system maintains **two separate FAISS indices**, each serving a different retrieval purpose:

#### Document Index — `server/vectorstore/`

- Embeds every text chunk using the **`all-MiniLM-L6-v2`** sentence transformer (384-dimensional vectors).
- Uses **L2 distance** search to find the top-*k* most relevant document chunks for a given query.
- Provides the factual knowledge base for RAG — official policies, academic regulations, campus services.

#### Location Index — `server/maps/`

- Embeds a structured knowledge base of campus buildings, labs, offices, and indoor locations (`locations.json`).
- Uses **inner-product (cosine) similarity** search for location matching.
- Includes **ambiguity detection**: if two locations score within a configurable margin, the system asks the user to clarify rather than guessing.
- Generates **Google Maps directions links** from matched coordinates.

> **Why two indices?** Document retrieval and location retrieval have fundamentally different data shapes and similarity semantics. Separating them allows each to be tuned, scored, and gated independently — the RAG chain fuses their outputs downstream.

### 3. RAG + Chain-of-Thought Reasoning Engine

**Module:** `server/rag/`

This is the core intelligence layer. When a query arrives:

1. **Parallel Retrieval** — The document retriever and location retriever both search for relevant content.
2. **Confidence Gating** — If neither retriever returns useful results, the system returns an *"I don't know"* response rather than hallucinating.
3. **Context Augmentation** — Document chunks and location data (with indoor navigation details and Maps links) are merged into a single structured context block.
4. **Chain-of-Thought Prompting** — A carefully engineered prompt instructs Gemini to:
   - Identify whether the question needs document info, location info, or both
   - Reason step-by-step through the retrieved context
   - Never fabricate policies, locations, or directions
5. **Response Generation** — Gemini (`gemini-2.5-flash`) produces the final answer, which is returned alongside source attribution.

**Key configuration** (`server/rag/config.py`):

| Parameter | Value | Purpose |
|-----------|-------|---------|
| `temperature` | 0.3 | Low creativity — prioritizes factual accuracy |
| `RETRIEVAL_TOP_K` | 5 | Number of document chunks retrieved per query |
| `CONFIDENCE_THRESHOLD` | 0.7 | Below this, the system declines to answer |
| `max_output_tokens` | 2048 | Maximum response length |

### 4. Authentication & Session Management

**Module:** `server/auth/`

- **JWT-based authentication** using `flask-jwt-extended`.
- **Domain-restricted registration**: only `@students.uonbi.ac.ke` email addresses can sign up, ensuring the system is used by verified university members.
- **Password security**: bcrypt hashing with salted passwords.
- **Chat sessions**: conversations are organized into sessions with full message history persistence (SQLite via SQLAlchemy), allowing users to return to previous conversations.

### 5. Flask REST API

**Module:** `server/app.py`

The backend exposes a clean REST API:

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/api/auth/register` | POST | — | Register with UoN email |
| `/api/auth/login` | POST | — | Login, receive JWT |
| `/api/health` | GET | — | Server health check |
| `/api/sessions` | GET | JWT | List user's chat sessions |
| `/api/sessions` | POST | JWT | Create a new session |
| `/api/sessions/:id` | DELETE | JWT | Delete a session |
| `/api/sessions/:id/messages` | GET | JWT | Get session messages |
| `/api/inference` | POST | JWT | Send a query, get AI response |

### 6. React Frontend

**Module:** `client/`

A single-page application built with **React + Vite**:

- **Login / Register** pages with UoN email validation.
- **Chat interface** with session management — users can create, switch between, and delete conversation threads.
- Displays AI responses with source citations.
- Communicates with the backend via JWT-authenticated API calls.

---

## Tech Stack

| Layer | Technology | Role |
|-------|-----------|------|
| **LLM** | Google Gemini 2.5 Flash | Chain-of-Thought response generation |
| **Embeddings** | `all-MiniLM-L6-v2` (Sentence Transformers) | Semantic vector representations |
| **Vector Store** | FAISS (Facebook AI Similarity Search) | Fast nearest-neighbor retrieval |
| **Backend** | Flask, Flask-JWT-Extended, SQLAlchemy | REST API, auth, session persistence |
| **Frontend** | React, Vite, React Router | Chat UI, authentication flow |
| **Database** | SQLite | User accounts, chat history |
| **Document Processing** | pdfplumber, pytesseract, pdf2image | PDF extraction with OCR fallback |
| **Location Data** | Google Maps API | Campus directions and navigation |
| **Language** | Python 3.12+ (server), JavaScript (client) | |

---

## Project Structure

```
uon-ai-campus-guide/
├── client/                          # React frontend (Vite)
│   ├── src/
│   │   ├── pages/
│   │   │   ├── Chat.jsx             # Main chat interface
│   │   │   ├── Login.jsx            # Login page
│   │   │   └── Register.jsx         # Registration page
│   │   ├── App.jsx                  # Routing & auth state
│   │   └── main.jsx                 # Entry point
│   ├── index.html
│   └── package.json
│
├── server/                          # Flask backend
│   ├── auth/                        # Authentication module
│   │   ├── models.py                # User, ChatSession, ChatMessage models
│   │   └── routes.py                # Register & login endpoints
│   │
│   ├── extraction_and_chunking/     # Document processing pipeline
│   │   ├── extract_text.py          # PDF text extraction (+ OCR fallback)
│   │   ├── clean_and_chunk.py       # Cleaning, chunking, metadata tagging
│   │   └── utils.py                 # Helper functions
│   │
│   ├── vectorstore/                 # Document vector store
│   │   ├── build_index.py           # Generates embeddings → FAISS index
│   │   ├── retriever.py             # Top-k semantic search
│   │   ├── uon_faiss.faiss          # FAISS index (generated)
│   │   └── uon_metadata.json        # Chunk metadata (generated)
│   │
│   ├── maps/                        # Location intelligence module
│   │   ├── locations.json           # Campus building database
│   │   ├── location_index.py        # Location FAISS index + Maps links
│   │   ├── location_index.faiss     # Location index (generated)
│   │   └── location_meta.json       # Location metadata (generated)
│   │
│   ├── rag/                         # RAG + CoT reasoning engine
│   │   ├── chain.py                 # RAGChain: retrieval → augmentation → generation
│   │   └── config.py                # Gemini & retrieval configuration
│   │
│   ├── raw_documents/               # Source PDFs (university documents)
│   ├── processed/                   # Chunked output (JSONL + CSV)
│   ├── app.py                       # Flask application & API routes
│   └── main.py                      # CLI interactive demo
│
└── README.md
```

---

## Key AI/ML Concepts Demonstrated

This project is a practical demonstration of several core techniques relevant to modern AI engineering:

- **Retrieval-Augmented Generation (RAG)** — Grounding LLM responses in retrieved evidence to reduce hallucination.
- **Chain-of-Thought (CoT) Prompting** — Instructing the LLM to reason step-by-step before answering, improving accuracy on complex queries.
- **Semantic Search with FAISS** — Using dense vector embeddings and approximate nearest-neighbor search for fast, meaning-based retrieval.
- **Confidence Gating** — Programmatic "I don't know" logic that prevents the system from answering when context is insufficient.
- **Hybrid Retrieval** — Fusing document and structured location data into a single augmented context before generation.
- **Domain-Specific Document Processing** — Building a custom ingestion pipeline for heterogeneous PDF sources (text + scanned documents via OCR).

---

## Team

| Member | Contribution |
|--------|-------------|
| **Solomon Wambua** | Document ingestion & preprocessing, Streamlit frontend |
| **Faiza Said** | Embeddings & vector database |
| **Andrew Muchiri** | Chain-of-Thought reasoning |
| **Caleb Muthama** | RAG + LLM-driven Google Maps integration |

---

## Getting Started

### Prerequisites

- Python 3.12+
- Node.js 18+
- A [Gemini API key](https://aistudio.google.com/app/apikey) (free tier available)
- System packages: `tesseract-ocr`, `libpoppler-cpp-dev` (for PDF processing)

### Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/Calebnzm/uon-ai-campus-guide.git
cd uon-ai-campus-guide

# 2. Set up the server
cd server
python3 -m venv .venv && source .venv/bin/activate
pip install .
export GEMINI_API_KEY='your-api-key'

# 3. Build the vector indices
python extraction_and_chunking/clean_and_chunk.py
python vectorstore/build_index.py

# 4. Start the backend
python app.py

# 5. Set up the client (in a new terminal)
cd client
npm install
npm run dev
```

The frontend will be available at `http://localhost:5173` and the API at `http://localhost:5000`.

---

## License

University of Nairobi — Department of Computing and Informatics.  
Developed as a third-year project for the Bachelor of Science in Computer Science program.
