import streamlit as st
import os
import google.generativeai as genai
from dotenv import load_dotenv
import pandas as pd
from sqlalchemy import create_engine
import chromadb
from sentence_transformers import SentenceTransformer
from pandasai import SmartDataframe
from pandasai.llm import GoogleGemini
import plotly.express as px

# --- 1. SETUP AND CONFIGURATION ---
st.set_page_config(page_title="FloatChat", page_icon="🌊", layout="wide")
load_dotenv()

# Load Google API Key
api_key = os.getenv("GOOGLE_API_KEY")
if not api_key:
    st.error("Google API key not found. Please set it in your .env file.")
    st.stop()
genai.configure(api_key=api_key)

# --- 2. SIDEBAR NAVIGATION ---
with st.sidebar:
    st.title("FloatChat 🌊")
    st.caption("Ocean Analytics")
    st.button("Dashboard", use_container_width=True)
    st.button("Chat History", use_container_width=True)
    st.button("Analytics", use_container_width=True)
    st.button("Profile", use_container_width=True)
    st.button("Settings", use_container_width=True)

# --- 3. INITIALIZE CONNECTIONS (with caching) ---
@st.cache_resource
def get_connections():
    """Initializes all necessary connections and models."""
    print("Initializing connections and loading models...")
    db_engine = create_engine(f"postgresql+psycopg2://postgres:{os.getenv('DB_PASSWORD', 'postgres')}@localhost/argo_data")
    embedding_model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
    chroma_client = chromadb.PersistentClient(path="argo_vectordb")
    vector_collection = chroma_client.get_collection("argo_profiles_minilm")
    
    # THIS IS THE FIX: Explicitly set the model to a current, working version.
    llm = GoogleGemini(api_key=api_key, model="gemini-1.5-flash")
    
    print("Initialization complete.")
    return db_engine, embedding_model, vector_collection, llm

engine, embedding_model, collection, llm = get_connections()

# --- 4. DASHBOARD KPIs ---
@st.cache_data(ttl=3600) # Cache data for 1 hour
def get_kpi_data():
    """Fetches key performance indicators from the database."""
    try:
        avg_temp_query = "SELECT AVG(temperature) as avg_temp FROM float_data;"
        active_floats_query = "SELECT COUNT(DISTINCT latitude, longitude) as float_count FROM float_data;"
        
        avg_temp = pd.read_sql(avg_temp_query, engine)['avg_temp'].iloc[0]
        float_count = pd.read_sql(active_floats_query, engine)['float_count'].iloc[0]
        return f"{avg_temp:.1f}°C", f"{float_count:,}"
    except Exception as e:
        print(f"Error fetching KPI data: {e}")
        return "N/A", "N/A"

avg_temp_val, float_count_val = get_kpi_data()

st.header("Dashboard")
st.caption("Analyze oceanographic data with natural language queries")

col1, col2, col3, col4 = st.columns(4)
col1.metric("Avg SST", avg_temp_val)
col2.metric("Active Floats", float_count_val)
col3.metric("Anomalies", "12") # Placeholder
col4.metric("Regions", "8") # Placeholder

# --- 5. PANDASAI AND VISUALIZATION TOOLS ---
@st.cache_data
def load_dataframe(query="SELECT * FROM float_data LIMIT 20000;"):
    return pd.read_sql(query, engine)

df = load_dataframe()
sdf = SmartDataframe(df, config={"llm": llm, "verbose": True, "enable_cache": False})

def generate_plotly_viz(df_viz, prompt):
    """Generates an interactive Plotly visualization based on a prompt."""
    viz_prompt = f"""
    Based on the user's request, generate Python code for a Plotly Express visualization using the provided pandas DataFrame named `df_viz`.
    The user wants to: '{prompt}'
    - Use plotly.express.
    - For maps, use `px.scatter_mapbox`. Set `mapbox_style='open-street-map'`.
    - For other charts (histogram, scatter plot, line chart), choose the best one.
    - Return only the Python code. Do not add any explanation or markdown formatting.
    Example for a map: `fig = px.scatter_mapbox(df_viz, lat='latitude', lon='longitude', hover_name='timestamp', mapbox_style='open-street-map')`
    """
    model = genai.GenerativeModel('gemini-1.5-flash')
    response = model.generate_content(viz_prompt)
    code_to_execute = response.text.strip().replace("```python", "").replace("```", "")
    
    try:
        # Execute the generated code
        local_scope = {"px": px, "df_viz": df_viz}
        exec(code_to_execute, local_scope)
        return local_scope.get("fig")
    except Exception as e:
        return f"Error generating visualization: {e}\nGenerated code was:\n{code_to_execute}"

# --- 6. MAIN CHAT INTERFACE ---
st.markdown("---")
st.subheader("Chat Panel")

if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content": "Welcome to FloatChat! Ask me about sea surface temperature, salinity patterns, or request a map of float locations."}]

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        # Check if the content is a Plotly figure
        if hasattr(msg["content"], 'show'):
            st.plotly_chart(msg["content"], use_container_width=True)
        else:
            st.markdown(msg["content"])

if prompt := st.chat_input("Ask about ocean data, trends, or regions..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    st.chat_message("user").write(prompt)

    # Gemini Router: Decide the user's intent
    tool_selection_prompt = f"""
    Based on the user's query, what is the primary intent?
    Query: "{prompt}"
    Options:
    1. 'visualization': User explicitly asks for a "plot", "map", "chart", "graph", or "show me".
    2. 'analysis': User asks for a calculation, a number, a summary, or a factual answer (e.g., "what is the average...", "how many...", "tell me about...").
    Respond with only 'visualization' or 'analysis'.
    """
    
    model = genai.GenerativeModel('gemini-1.5-flash')
    response = model.generate_content(tool_selection_prompt)
    tool_choice = response.text.strip().lower()

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            if "visualization" in tool_choice:
                st.write("Generating visualization...")
                fig = generate_plotly_viz(df, prompt)
                if fig:
                    st.plotly_chart(fig, use_container_width=True)
                    st.session_state.messages.append({"role": "assistant", "content": fig})
                else:
                    st.write("Sorry, I couldn't create a visualization for that.")
                    st.session_state.messages.append({"role": "assistant", "content": "Sorry, I couldn't create a visualization for that."})
            else: # Default to analysis
                st.write("Analyzing data...")
                response_text = sdf.chat(prompt)
                st.markdown(str(response_text))
                st.session_state.messages.append({"role": "assistant", "content": str(response_text)})