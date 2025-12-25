# FloatChat — ARGO Data Conversational Explorer 🌊

**FloatChat** is a lightweight pipeline and demo app for ingesting ARGO float NetCDF data, indexing float metadata and measurements into a vector database, and providing a conversational interface to ask analytical questions and request visualizations of oceanographic data.

## 🚀 Features

- Automated download and ingestion of ARGO NetCDF files
- Storage of measurements in PostgreSQL for efficient analytical queries
- Semantic search of float metadata using ChromaDB + Sentence Transformers
- FastAPI backend that translates user queries into SQL and LLM prompts
- Streamlit frontend for chat, map visualizations, and profile plots

## 🏗 Architecture

- Data: raw NetCDF files in `data/`
- Ingestion scripts: `download_data.py`, `load_data.py`
- Database: PostgreSQL stores parsed ARGO records
- Vector DB: ChromaDB with sentence-transformer embeddings (see `build_vectordb_v2.py`)
- Backend: `backend.py` (FastAPI) — handles chat, SQL execution, and LLM calls
- Frontend: `frontend.py` (Streamlit) — chat UI and plotting

## ✅ Prerequisites

- Python 3.10+ (project tested with CPython)
- PostgreSQL installed and running locally (service name on Windows often `postgresql-x64-17` or similar)
- Optional: API credentials for your chosen LLM provider (set via environment variables; see your provider docs)

## ⚙️ Setup (Windows)

1. Create and activate a virtual environment

```cmd
python -m venv floatchat_env
floatchat_env\Scripts\activate
```

2. Install requirements

```cmd
pip install -r requirements.txt
```

3. Start PostgreSQL if it's not running

```cmd
net start postgresql-x64-17
# (Use your installed service name/version)
```

4. Configure environment variables (example)

```cmd
set FLGC_GEMINI_API_KEY=your_api_key_here
set DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/your_db
```

5. Build the vector DB (embeddings)

```cmd
python build_vectordb_v2.py
```

6. Ingest NetCDF data (if not already loaded)

```cmd
python download_data.py
python load_data.py
```

7. Start the backend and frontend

```cmd
python backend.py
# In another terminal
streamlit run frontend.py
```

Alternatively, run `start_app.bat` if provided.

## 🧪 Quick demo prompts

- "Show me salinity profiles near the equator in March 2023"
- "Find floats near 150°W and show temperature vs depth"
- "Which floats have the deepest measurements in 2020?"

If a query returns "no data", try widening the latitude/longitude/date range or inspect the DB contents (see Troubleshooting).

## 🔍 Troubleshooting

- Backend warns: `Could not connect to PostgreSQL: Not an executable object: 'SELECT 1'`

  - Fix: update connection test to use SQLAlchemy 2.x syntax: `conn.execute(text("SELECT 1"))` (this repo already includes that fix).

- If queries return no data:

  - Confirm PostgreSQL service is running and the DB contains imported records.
  - Run sample SQL directly against the DB to inspect available dates and lat/lon ranges.

- If the chat echoes the user input (AI returns the query verbatim):
  - This often indicates an LLM fallback path or prompt error. Check the backend's AI/post-processing logic and ensure there's a safe fallback message rather than returning raw input.

## 📂 Important files

- `download_data.py` — download ARGO NetCDF files
- `load_data.py` — parse NetCDF and insert into PostgreSQL
- `build_vectordb_v2.py` — create embeddings and populate ChromaDB
- `backend.py` — FastAPI backend and LLM/SQL agent
- `frontend.py` — Streamlit app

## 🧾 Conclusion

FloatChat provides an end-to-end, reproducible workflow for working with ARGO float data: from automated download and ingestion through semantic indexing and an interactive conversational UI for analysis and visualization. The project is intended as a research and demo platform — it is modular, easy to extend, and designed to be a starting point for more advanced oceanographic tools (e.g., adding more variables, supporting additional LLM providers, or deploying via Docker).


