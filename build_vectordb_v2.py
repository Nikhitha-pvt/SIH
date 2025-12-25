import os
import pandas as pd
from sqlalchemy import create_engine
import chromadb
from sentence_transformers import SentenceTransformer


# --- 2. CONNECT TO POSTGRESQL (Unchanged) ---
DB_USER = "postgres"
DB_PASSWORD = "your_password" 
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "argo_data"
TABLE_NAME = "float_data"
db_url = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
engine = create_engine(db_url)

print("Connecting to PostgreSQL to fetch metadata...")
try:
    query = f"""
    SELECT DISTINCT ON (latitude, longitude) latitude, longitude, timestamp
    FROM {TABLE_NAME}
    ORDER BY latitude, longitude, timestamp
    LIMIT 1000;
    """
    df = pd.read_sql(query, engine)
    print(f"Fetched {len(df)} unique float profiles from PostgreSQL.")
except Exception as e:
    print(f"Error connecting to or fetching from PostgreSQL: {e}")
    exit()

# --- 3. CREATE METADATA DOCUMENTS FOR SEMANTIC SEARCH (Unchanged) ---
documents = []
metadatas = []
ids = []
for index, row in df.iterrows():
    doc = (
        f"ARGO float profile recorded at latitude {row['latitude']:.2f}, "
        f"longitude {row['longitude']:.2f} on {row['timestamp'].date()}. "
        f"This float measures ocean temperature, pressure, and salinity."
    )
    documents.append(doc)
    
    metadatas.append({
        "latitude": row['latitude'],
        "longitude": row['longitude'],
        "timestamp": str(row['timestamp'].date())
    })
    
    ids.append(f"profile_{index}")

print(f"Created {len(documents)} metadata documents to be stored.")

# --- 4. EMBED DOCUMENTS AND STORE IN CHROMADB (Modified) ---
# Load the local Sentence Transformer model
model_name = 'sentence-transformers/all-MiniLM-L6-v2'
print(f"Loading local embedding model: '{model_name}'...")
model = SentenceTransformer(model_name)
print("Model loaded successfully.")

print("Initializing ChromaDB client...")
client = chromadb.PersistentClient(path="argo_vectordb")

# It's good practice to use a different collection name for a different model
collection_name = "argo_profiles_minilm" 
# This will delete the collection if it exists from a previous run
# and ensures you are starting fresh with the new model's embeddings.
if collection_name in [c.name for c in client.list_collections()]:
    client.delete_collection(name=collection_name)
    print(f"Deleted existing collection: '{collection_name}'")

collection = client.get_or_create_collection(name=collection_name)

print(f"Embedding documents and adding to the '{collection_name}' collection...")

# Process in batches for memory efficiency
batch_size = 128 # Can be larger for local models
for i in range(0, len(documents), batch_size):
    batch_docs = documents[i:i+batch_size]
    batch_ids = ids[i:i+batch_size]
    batch_metadatas = metadatas[i:i+batch_size]

    try:
        # Generate embeddings using the local SentenceTransformer model
        embeddings = model.encode(batch_docs).tolist()

        # Add the generated embeddings and documents to the ChromaDB collection
        collection.add(
            embeddings=embeddings,
            documents=batch_docs,
            metadatas=batch_metadatas,
            ids=batch_ids
        )
        print(f"   ... added batch {i//batch_size + 1} to the vector database.")

    except Exception as e:
        print(f"An error occurred during embedding or adding to ChromaDB: {e}")
        break
    
    # No time.sleep() is needed as this is a local process, not a rate-limited API.

print("\n✅ Vector database build complete!")
print(f"Total documents in collection: {collection.count()}")