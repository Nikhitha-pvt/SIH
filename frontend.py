import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import time

# --- 1. PAGE CONFIGURATION ---
st.set_page_config(
    page_title="FloatChat - ARGO Ocean Data",
    page_icon="🌊",
    layout="wide",
)

# --- 2. CUSTOM CSS FOR A POLISHED DARK THEME ---
st.markdown("""
<style>
    .stApp { background-color: #0E1117; }
    .main-header { font-size: 2.5rem; color: #00A3FF; text-align: center; }
</style>
""", unsafe_allow_html=True)

# --- 3. HELPER FUNCTIONS ---
def create_visualizations(df):
    """Dynamically creates visualizations based on the data columns."""
    if df.empty:
        st.info("The query returned no data to visualize.")
        return
        
    st.markdown("---")
    st.subheader("📊 Visualizations & Data")
    
    tab_list = ["📋 Data Table"]
    if 'latitude' in df.columns and 'longitude' in df.columns:
        tab_list.insert(0, "🗺️ Map")
    if 'pressure' in df.columns and 'temperature' in df.columns:
        tab_list.insert(1, "📈 Profile")

    tabs = st.tabs(tab_list)
    current_tab = 0

    # Map Tab
    if "🗺️ Map" in tab_list:
        with tabs[current_tab]:
            map_df = df.dropna(subset=['latitude', 'longitude'])
            fig = px.scatter_mapbox(
                map_df, lat='latitude', lon='longitude',
                color='temperature' if 'temperature' in map_df.columns else None,
                hover_data=['timestamp', 'salinity'] if 'salinity' in map_df.columns else ['timestamp'],
                color_continuous_scale=px.colors.cyclical.IceFire,
                mapbox_style="carto-darkmatter", zoom=2,
                title="ARGO Float Locations"
            )
            st.plotly_chart(fig, use_container_width=True)
        current_tab += 1

    # Profile Tab
    if "📈 Profile" in tab_list:
        with tabs[current_tab]:
            profile_df = df.dropna(subset=['pressure', 'temperature'])
            fig = px.scatter(
                profile_df, x='temperature', y='pressure',
                title='Temperature vs. Depth Profile',
                labels={'temperature': 'Temperature (°C)', 'pressure': 'Depth (dbar)'}
            )
            fig.update_yaxes(autorange="reversed") # Invert y-axis for depth
            fig.update_layout(template="plotly_dark")
            st.plotly_chart(fig, use_container_width=True)
        current_tab += 1

    # Data Table Tab
    with tabs[current_tab]:
        st.dataframe(df)

def check_backend_connection():
    """Check if backend is running and return status."""
    try:
        response = requests.get("http://localhost:8000/health", timeout=5)
        if response.status_code == 200:
            return True, response.json()
        return False, None
    except requests.exceptions.RequestException:
        return False, None

def generate_summary_from_data(query, data):
    """Uses Gemini to create a natural language summary of the DataFrame."""
    try:
        # Try to get summary from backend
        response = requests.post("http://localhost:8000/summarize", 
                               json={"query": query, "data": data}, 
                               timeout=10)
        if response.status_code == 200:
            return response.json().get("summary", "Data retrieved successfully.")
    except:
        pass
    
    # Fallback: simple data summary
    df = pd.DataFrame(data)
    if df.empty:
        return "No data found for your query."
    
    return f"Found {len(df)} records. Here's a preview of the data:"

def display_backend_status():
    """Display backend connection status."""
    is_connected, health_data = check_backend_connection()
    
    if is_connected:
        st.success("✅ Backend is running")
        if health_data:
            services = health_data.get("services", {})
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("AI Service", "✅" if services.get("llm") else "❌")
            with col2:
                st.metric("Database", "✅" if services.get("database") else "❌")
            with col3:
                st.metric("Vector DB", "✅" if services.get("vector_db") else "❌")
            with col4:
                st.metric("Embeddings", "✅" if services.get("embedding_model") else "❌")
    else:
        st.error("❌ Backend is not running. Please start the backend server.")
        st.info("To start the backend, run: `python backend.py` in your terminal.")
        return False
    return True

# --- 4. MAIN APP LAYOUT ---
st.markdown('<h1 class="main-header">🌊 FloatChat</h1>', unsafe_allow_html=True)

# Display backend status
if not display_backend_status():
    st.stop()

# Initialize chat history
if 'messages' not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content": "Hello! Ask me an analytical question or request a visualization of the ARGO data."}]

# Display chat messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("data"):
            create_visualizations(pd.DataFrame(message["data"]))

# Chat input and main logic
if prompt := st.chat_input("e.g., Map the floats in the Bay of Bengal in 2020"):
    # Add user message to state and display it
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Get response from the backend
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                response = requests.post("http://localhost:8000/chat", json={"query": prompt}, timeout=30)
                response.raise_for_status()
                result = response.json()
                
                ai_message = {"role": "assistant"}

                if result.get("type") == "sql_result":
                    data = result.get("data", [])
                    if data:
                        # Generate a summary if data is returned
                        summary = generate_summary_from_data(prompt, data)
                        ai_message["content"] = summary
                        ai_message["data"] = data
                    else:
                        # Handle queries that return no data
                        ai_message["content"] = "Your query ran successfully but returned no data."

                elif result.get("type") == "vector_result":
                    # Format documents from vector search
                    docs = "\n\n".join([f"- {doc}" for doc in result.get("documents", [])])
                    ai_message["content"] = f"I found some conceptually similar information:\n\n{docs}"
                
                elif result.get("type") == "error":
                    ai_message["content"] = f"❌ {result.get('message', 'An error occurred.')}"
                
                else:
                    ai_message["content"] = result.get("message", "Sorry, I encountered an unexpected issue.")

                # Display the results and add to history
                st.markdown(ai_message["content"])
                if ai_message.get("data"):
                    create_visualizations(pd.DataFrame(ai_message["data"]))
                st.session_state.messages.append(ai_message)

            except requests.exceptions.Timeout:
                st.error("⏰ Request timed out. The backend might be overloaded or taking too long to respond.")
            except requests.exceptions.ConnectionError:
                st.error("🔌 Connection error. Please make sure the backend server is running.")
                st.info("Run `python backend.py` in your terminal to start the backend.")
            except requests.exceptions.RequestException as e:
                st.error(f"❌ Error connecting to backend: {e}")
            except Exception as e:
                st.error(f"❌ Unexpected error: {e}")