# 🩺 Lung Cancer RAG Chatbot - Backend Setup

A medical document analysis system powered by Retrieval-Augmented Generation (RAG) for intelligent Q&A on lung cancer diagnosis PDFs.

## 📋 Overview

This system:
- ✅ Extracts text from medical PDFs using Tesseract OCR
- ✅ Generates semantic embeddings (sentence-transformers)
- ✅ Stores vectors in PostgreSQL with pgvector extension
- ✅ Provides intelligent Q&A via RAG
- ✅ Highlights source text with precise bounding boxes
- ✅ Extracts clinical metadata (tumor size, stage, demographics)

---

## 🏗️ Tech Stack

- **Framework:** FastAPI (Python 3.10+)
- **Database:** PostgreSQL 15+ with pgvector
- **ORM:** SQLAlchemy (async)
- **OCR:** Tesseract + pdf2image
- **Embeddings:** HuggingFace `all-MiniLM-L6-v2`
- **LLM:** Perplexity AI Sonar API

---

## 🛠️ Prerequisites (Windows)

- Windows 10/11 (64-bit)
- Admin access for system installations
- Python 3.10 or higher
- PostgreSQL 15 or higher

---

## 📦 Step 1: Install System Dependencies

### 1.1 Install Python 3.10+

1. Download from: https://www.python.org/downloads/windows/
2. ⚠️ **Check "Add Python to PATH"** during installation
3. Verify:



### 1.2 Install Tesseract OCR

1. Download: https://github.com/UB-Mannheim/tesseract/wiki
2. Get: `tesseract-ocr-w64-setup-5.3.x.exe`
3. Install to: `C:\Program Files\Tesseract-OCR\`
4. Add to PATH: `C:\Program Files\Tesseract-OCR`
5. Verify:tesseract --version



### 1.3 Install Poppler (PDF Conversion)

1. Download: https://github.com/oschwartz10612/poppler-windows/releases/
2. Extract to: `C:\poppler\`
3. Add to PATH: `C:\poppler\Library\bin`
4. Verify:pdftoppm -v



### 1.4 Install PostgreSQL + pgvector

#### Install PostgreSQL:
1. Download: https://www.postgresql.org/download/windows/
2. Install PostgreSQL 15+
3. Set postgres user password (remember it!)
4. Default port: 5432

#### Install pgvector Extension:
1. Download: https://github.com/pgvector/pgvector/releases
2. Extract and copy:
- `vector.dll` → `C:\Program Files\PostgreSQL\15\lib\`
- SQL files → `C:\Program Files\PostgreSQL\15\share\extension\`

3. Enable extension:
CREATE DATABASE lung_cancer_rag;
\c lung_cancer_rag
CREATE EXTENSION vector;
\q

4. Create venv
python -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip

