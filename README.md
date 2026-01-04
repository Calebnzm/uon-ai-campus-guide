# UoN AI Campus Guide

An AI-powered campus assistant for the University of Nairobi using RAG (Retrieval-Augmented Generation) with Chain-of-Thought reasoning.

## Quick Setup

### 1. Install System Dependencies

**Linux (Ubuntu/Debian)**:
```bash
sudo apt-get update
sudo apt-get install -y tesseract-ocr tesseract-ocr-eng libpoppler-cpp-dev
```

**macOS**:
```bash
brew install tesseract poppler
```

**Windows**: Download Tesseract from [UB-Mannheim/tesseract](https://github.com/UB-Mannheim/tesseract/wiki)

### 2. Create Virtual Environment & Install Packages

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install .
```

> **Note**: This will download ~3GB of dependencies (including PyTorch for embeddings).

### 3. Set Up Gemini API Key

Get your free API key from [Google AI Studio](https://aistudio.google.com/app/apikey), then:

```bash
export GEMINI_API_KEY='your-api-key'
```

### 4. Build the Vector Index

```bash
# Generate chunks from PDFs (if not already done)
python extraction_and_chunking/clean_and_chunk.py

# Build FAISS index
python vectorstore/build_index.py
```

### 5. Run the AI Assistant

```bash
python main.py
```

You should see:
```
============================================================
🎓 UoN AI Campus Guide
   RAG + Chain-of-Thought Reasoning Demo
============================================================

✅ RAG Chain initialized successfully!

📖 Ask any question about UoN policies, services, or campus life.
   Type 'quit' or 'exit' to stop.

------------------------------------------------------------

🔹 Your Question: 
```

---

## Usage

### Generate Chunks
```bash
python extraction_and_chunking/clean_and_chunk.py
```

Or using uv:
```bash
uv run extraction_and_chunking/clean_and_chunk.py
```

### Use in Code
```python
from extraction_and_chunking.clean_and_chunk import create_chunks

# Process PDFs and get chunks directly
chunks = create_chunks()

# chunks is a list of dictionaries:
# [
#   {
#     "chunk_id": "document.pdf::chunk1",
#     "text": "chunk content...",
#     "source": "document.pdf",
#     "page_range": "1-3"
#   },
#   ...
# ]

for chunk in chunks:
    print(chunk["text"])
```

---

## Project Structure

```
uon-ai-campus-guide/
├── raw_documents/              # Input: PDF files
├── processed/                  # Output
│   ├── jsonl/uon_chunks.jsonl # All chunks (JSONL)
│   └── csv/uon_index.csv      # Metadata index (CSV)
├── extraction_and_chunking/
│   ├── extract_text.py        # PDF text extraction
│   ├── clean_and_chunk.py     # Processing pipeline
│   └── utils.py               # Helper functions
├── vectorstore/
│   ├── build_index.py         # Builds FAISS index from chunks
│   ├── retriever.py           # Semantic search retrieval
│   ├── uon_faiss.index        # FAISS index (generated)
│   └── uon_metadata.json      # Chunk metadata (generated)
├── rag/
│   ├── config.py              # Gemini & RAG configuration
│   └── chain.py               # RAGChain with Chain-of-Thought
└── main.py                     # Interactive demo
```

---

## Processing Steps

1. **Extract Text** - pdfplumber with OCR fallback for scanned PDFs
2. **Remove Headers/Footers** - Identify & remove repeated lines
3. **Clean Text** - Fix hyphenation, normalize whitespace
4. **Chunk Text** - Split into ~2000 character pieces with 400 char overlap
5. **Return & Save** - Returns list + saves to JSONL/CSV files

---

## Vector Database (FAISS)

The project includes a FAISS-based vector store for semantic search and retrieval-augmented generation (RAG).

### Build the Index

Generate embeddings and create the FAISS index from processed chunks:

```bash
python vectorstore/build_index.py
```

Or using uv:
```bash
uv run vectorstore/build_index.py
```

This will:
1. Load the `all-MiniLM-L6-v2` embedding model
2. Read chunks from `processed/jsonl/uon_chunks.jsonl`
3. Generate 384-dimensional embeddings for each chunk
4. Create a FAISS L2 index and save to `vectorstore/uon_faiss.index`
5. Save metadata to `vectorstore/uon_metadata.json`

### Retrieve Similar Chunks

Use the retriever to find semantically similar content:

```python
from vectorstore.retriever import retrieve_top_k

# Search for relevant chunks
results = retrieve_top_k("How do I connect to EduRoam on Android?", k=5)

for r in results:
    print(f"Source: {r['source']}")
    print(f"Pages: {r['page_range']}")
    print(f"Text: {r['text'][:200]}...")
```

### Test the Retriever

```bash
python vectorstore/retriever.py
```

### Vector Store Files

| File | Description |
|------|-------------|
| `vectorstore/build_index.py` | Generates embeddings and creates FAISS index |
| `vectorstore/retriever.py` | Loads index and performs top-k similarity search |
| `vectorstore/uon_faiss.index` | FAISS index file (generated) |
| `vectorstore/uon_metadata.json` | Chunk metadata for retrieval results (generated) |

### Vector Store Configuration

Edit constants in `vectorstore/build_index.py`:
```python
CHUNKS_FILE = "processed/jsonl/uon_chunks.jsonl"  # Input chunks
INDEX_FILE = "vectorstore/uon_faiss.index"        # Output index
META_FILE = "vectorstore/uon_metadata.json"       # Output metadata
MODEL_NAME = "all-MiniLM-L6-v2"                   # Embedding model
```

### Additional Dependencies

- **faiss-cpu** - Facebook AI Similarity Search
- **sentence-transformers** - Sentence embeddings
- **numpy** - Numerical operations

---

## RAG + Chain-of-Thought Reasoning

The project includes a RAG (Retrieval-Augmented Generation) system with Chain-of-Thought reasoning powered by Google Gemini.

### Use in Code

```python
from rag import RAGChain

# Initialize the chain
chain = RAGChain()

# Ask a question
result = chain.generate_response("How do I connect to EduRoam?")

print(result["answer"])
print(result["sources"])
```

### How It Works

1. **Retrieval**: Fetches relevant document chunks from the FAISS vector store
2. **Chain-of-Thought Prompting**: Asks Gemini to:
   - Analyze the question
   - Review the retrieved context
   - Reason step-by-step
   - Formulate an accurate answer
3. **"I Don't Know" Handling**: When context lacks sufficient information, the system responds honestly rather than hallucinating

### RAG Configuration

Edit settings in `rag/config.py`:
```python
GEMINI_MODEL = "gemini-3-flash-preview"  # LLM model
RETRIEVAL_TOP_K = 5                      # Chunks to retrieve
GENERATION_CONFIG = {
    "temperature": 0.3,                  # Lower = more focused
    "max_output_tokens": 2048,
}
```

### RAG Dependencies

- **google-generativeai** - Gemini API client

---

## Configuration

Edit constants in `extraction_and_chunking/clean_and_chunk.py`:
```python
CHUNK_CHAR_TARGET = 2000      # Target chunk size
CHUNK_CHAR_OVERLAP = 400      # Overlap for context
RAW_DIR = "raw_documents"     # Input directory
OUT_JSONL = "processed/jsonl/uon_chunks.jsonl"
OUT_CSV = "processed/csv/uon_index.csv"
```

---

## Dependencies

- **Python 3.12+**
- **pdfplumber** - PDF text extraction
- **pdf2image** - PDF to image conversion
- **pytesseract** - OCR for scanned PDFs
- **tqdm** - Progress bars
- **regex, nltk, tiktoken** - Text processing

---

## Document Types Detected

The pipeline automatically categorizes documents:
- `regulation` - Regulations, acts, laws
- `joining_instruction` - Joining instructions
- `constitution` - Constitution, draft documents
- `brochure` - Brochures
- `website_printout` - Website content
- `student_guide` - Student guides
- `staff_handbook` - Staff/employee handbooks
- `policy_document` - Policies
- `unknown` - Other documents

---

## Notes

- Place PDF files in `raw_documents/` directory
- Output files are created in `processed/` directory
- Logs show processing progress and any errors
- Failed PDFs are reported but don't stop processing
