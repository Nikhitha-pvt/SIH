import os
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import create_engine
import chromadb
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv
import google.generativeai as genai
import numpy as np
from datetime import datetime, date
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- 1. INITIALIZATION AND CONFIGURATION ---
load_dotenv()
app = FastAPI(title="FloatChat RAG API v2")

# Allow frontend to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

# --- 2. CONNECT TO DATABASES AND LOAD MODELS ---
# Initialize variables
llm = None
embedding_model = None
engine = None
collection = None

def initialize_services():
    """Initialize all required services with proper error handling."""
    global llm, embedding_model, engine, collection
    
    try:
        # Configure Gemini API
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            logger.warning("GOOGLE_API_KEY not found in .env file - some features may not work")
            llm = None
        else:
            genai.configure(api_key=api_key)
            llm = genai.GenerativeModel('gemini-1.5-flash')
            logger.info("✅ Gemini API configured successfully")

        # Load local model for embedding text
        try:
            embedding_model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
            logger.info("✅ Embedding model loaded successfully")
        except Exception as e:
            logger.warning(f"Could not load embedding model: {e}")
            embedding_model = None

        # Connect to PostgreSQL
        try:
            DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")
            db_url = f"postgresql+psycopg2://postgres:{DB_PASSWORD}@localhost/argo_data"
            engine = create_engine(db_url)
            # Test connection
            with engine.connect() as conn:
                from sqlalchemy import text
                conn.execute(text("SELECT 1"))
            logger.info("✅ PostgreSQL database connected successfully")
        except Exception as e:
            logger.warning(f"Could not connect to PostgreSQL: {e}")
            engine = None

        # Connect to ChromaDB
        try:
            chroma_client = chromadb.PersistentClient(path="argo_vectordb")
            collection = chroma_client.get_collection(name="argo_profiles_minilm")
            logger.info("✅ ChromaDB connected successfully")
        except Exception as e:
            logger.warning(f"Could not connect to ChromaDB: {e}")
            collection = None

    except Exception as e:
        logger.error(f"Error during initialization: {e}")

# Initialize services
initialize_services()

# --- 3. PROMPT TEMPLATES ---
ROUTER_PROMPT = """
Your task is to analyze the user's query and determine the best tool to use.
You have two tools: 'vector_search' and 'sql_database'.
- 'vector_search' is best for conceptual, descriptive, or general knowledge questions. Examples: "What is an ARGO float?", "Tell me about floats in the Southern Ocean."
- 'sql_database' is best for specific, analytical questions that require exact data, calculations, filtering, or visualizations. Examples: "What is the average temperature in the Bay of Bengal in 2020?", "Plot a map of the floats."

User Query: "{query}"
Based on the query, respond with only the word 'vector_search' or 'sql_database'.
"""

SQL_GENERATION_PROMPT = """
You are an expert PostgreSQL data analyst specializing in oceanographic data.
Given the table schema and a user's question, write a precise SQL query to retrieve the necessary information.
Table: `float_data`
Columns: `pressure` (dbar), `temperature` (Celsius), `salinity` (PSU), `latitude`, `longitude`, `timestamp`.
- The 'timestamp' column is of type TIMESTAMP. Use proper date functions for time-based queries. For example, to filter for the year 2020, use: `WHERE EXTRACT(YEAR FROM timestamp) = 2020`.
- The 'pressure' column represents depth in decibars (dbar), which is roughly equivalent to meters.
- For geographical queries, use standard latitude and longitude ranges. For example, the Bay of Bengal is approximately latitude 5 to 25 and longitude 80 to 100.

User Question: "{query}"
Return only the SQL query and nothing else.
"""

# --- 4. API MODELS ---
class ChatQuery(BaseModel):
    query: str

# --- 5. API ENDPOINT ---
@app.post("/chat")
async def chat(chat_query: ChatQuery):
    user_query = chat_query.query
    
    try:
        # Check if services are available
        if not llm:
            return {
                "type": "error", 
                "message": "AI service is not available. Please check your GOOGLE_API_KEY in the .env file."
            }
        
        # Step 1: Route the query
        router_response = llm.generate_content(ROUTER_PROMPT.format(query=user_query))
        tool_choice = router_response.text.strip().lower()

        if "sql_database" in tool_choice:
            if not engine:
                return {
                    "type": "error", 
                    "message": "Database is not available. Please check your PostgreSQL connection."
                }
            
            # Step 2a: Generate SQL Query
            sql_response = llm.generate_content(SQL_GENERATION_PROMPT.format(query=user_query))
            sql_query = sql_response.text.strip().replace("```sql", "").replace("```", "")
            
            # Step 3a: Execute Query
            df = pd.read_sql(sql_query, engine)
            
            # Convert DataFrame to a JSON-serializable format
            df = df.replace({np.nan: None})
            for col in df.select_dtypes(include=['datetime64[ns]']).columns:
                df[col] = df[col].astype(str)
            
            return {
                "type": "sql_result",
                "sql_query": sql_query,
                "data": df.to_dict(orient='records')
            }

        elif "vector_search" in tool_choice:
            if not embedding_model or not collection:
                return {
                    "type": "error", 
                    "message": "Vector search is not available. Please check your ChromaDB setup."
                }
            
            # Step 2b: Search ChromaDB
            query_embedding = embedding_model.encode(user_query).tolist()
            results = collection.query(query_embeddings=[query_embedding], n_results=3)
            
            return {
                "type": "vector_result",
                "documents": results['documents'][0]
            }
        else:
             # Fallback if the router is unsure
             return {"type": "error", "message": "Could not determine the best tool for your query."}

    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=f"An error occurred in the RAG pipeline: {e}")

@app.get("/health")
async def health_check():
    """Health check endpoint to verify service status."""
    return {
        "status": "healthy",
        "services": {
            "llm": llm is not None,
            "embedding_model": embedding_model is not None,
            "database": engine is not None,
            "vector_db": collection is not None
        }
    }

class SummarizeRequest(BaseModel):
    query: str
    data: list

@app.post("/summarize")
async def summarize_data(request: SummarizeRequest):
    """Generate a summary of the data using AI."""
    if not llm:
        return {"summary": "AI service is not available for summarization."}
    
    try:
        df = pd.DataFrame(request.data)
        prompt = f"""
        The user asked: "{request.query}"
        
        Here's the data that was retrieved:
        {df.to_string()}
        
        Please provide a concise, natural language summary of this data that directly answers the user's question.
        Focus on key insights, patterns, or statistics that are relevant to their query.
        """
        
        response = llm.generate_content(prompt)
        return {"summary": response.text}
    except Exception as e:
        logger.error(f"Error in summarization: {e}")
        return {"summary": "Data retrieved successfully, but could not generate AI summary."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)