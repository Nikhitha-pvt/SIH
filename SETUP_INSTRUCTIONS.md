# 🌊 FloatChat Setup Instructions

## Quick Start

### Option 1: Using the startup script (Recommended)

```bash
python start_app.py
```

### Option 2: Manual startup

1. **Start the backend:**

   ```bash
   python backend.py
   ```

2. **Start the frontend (in a new terminal):**
   ```bash
   streamlit run frontend.py
   ```

## Prerequisites

### 1. Environment Setup

- Make sure you have Python 3.8+ installed
- Create a `.env` file with your Google API key:
  ```
  GOOGLE_API_KEY=your_actual_api_key_here
  DB_PASSWORD=postgres
  ```

### 2. Database Setup

- Install PostgreSQL
- Create a database named `argo_data`
- Update the `DB_PASSWORD` in your `.env` file if needed

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

## What FloatChat Can Do

### 🔍 **Analytical Queries**

- "What is the average temperature in the Bay of Bengal in 2020?"
- "Show me all floats in the Southern Ocean"
- "Find the deepest measurements in the Pacific"

### 📊 **Visualizations**

- Interactive maps showing float locations
- Temperature vs depth profiles
- Data tables with filtering

### 🧠 **AI-Powered Insights**

- Natural language summaries of your data
- Intelligent query routing (SQL vs Vector search)
- Contextual responses based on your questions

## Troubleshooting

### Backend Connection Issues

- Make sure the backend is running on port 8000
- Check the terminal for error messages
- Verify your `.env` file has the correct API key

### Database Issues

- Ensure PostgreSQL is running
- Check your database credentials
- Verify the `argo_data` database exists

### Missing Dependencies

```bash
pip install -r requirements.txt
```

## Features

✅ **Real-time Backend Status** - See which services are running  
✅ **Error Handling** - Clear error messages and troubleshooting tips  
✅ **Health Monitoring** - Check database, AI, and vector DB status  
✅ **Interactive Visualizations** - Maps, charts, and data tables  
✅ **AI Summaries** - Get insights from your data automatically

## Need Help?

If you encounter issues:

1. Check the terminal for error messages
2. Verify all services are running (backend status is shown in the UI)
3. Make sure your `.env` file is properly configured
4. Ensure all dependencies are installed

Happy exploring! 🌊
