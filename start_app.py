#!/usr/bin/env python3
"""
Startup script for FloatChat application.
This script helps you start both the backend and frontend services.
"""

import subprocess
import sys
import time
import requests
import os
from pathlib import Path

def check_dependencies():
    """Check if required dependencies are installed."""
    try:
        import streamlit
        import fastapi
        import uvicorn
        import pandas
        import plotly
        print("✅ All required dependencies are installed")
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Please install requirements: pip install -r requirements.txt")
        return False

def check_env_file():
    """Check if .env file exists and has required variables."""
    env_file = Path(".env")
    if not env_file.exists():
        print("⚠️  .env file not found. Creating a template...")
        with open(".env", "w") as f:
            f.write("""# FloatChat Environment Variables
# Add your Google API key here
GOOGLE_API_KEY=your_google_api_key_here

# Database configuration
DB_PASSWORD=postgres

# Optional: Add other configuration variables here
""")
        print("📝 Created .env file. Please add your Google API key.")
        return False
    
    # Check if GOOGLE_API_KEY is set
    with open(".env", "r") as f:
        content = f.read()
        if "your_google_api_key_here" in content or "GOOGLE_API_KEY=" not in content:
            print("⚠️  Please set your GOOGLE_API_KEY in the .env file")
            return False
    
    print("✅ .env file configured")
    return True

def start_backend():
    """Start the backend server."""
    print("🚀 Starting backend server...")
    try:
        # Start backend in a separate process
        backend_process = subprocess.Popen([
            sys.executable, "backend.py"
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Wait a bit for the server to start
        time.sleep(3)
        
        # Check if backend is running
        try:
            response = requests.get("http://localhost:8000/health", timeout=5)
            if response.status_code == 200:
                print("✅ Backend server is running on http://localhost:8000")
                return backend_process
        except:
            pass
        
        print("⚠️  Backend may not have started properly. Check the terminal for errors.")
        return backend_process
        
    except Exception as e:
        print(f"❌ Failed to start backend: {e}")
        return None

def start_frontend():
    """Start the frontend server."""
    print("🌊 Starting frontend server...")
    try:
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", "frontend.py",
            "--server.port", "8501",
            "--server.address", "localhost"
        ])
    except KeyboardInterrupt:
        print("\n👋 Shutting down...")
    except Exception as e:
        print(f"❌ Failed to start frontend: {e}")

def main():
    """Main startup function."""
    print("🌊 FloatChat Startup Script")
    print("=" * 40)
    
    # Check dependencies
    if not check_dependencies():
        return
    
    # Check environment
    env_ok = check_env_file()
    if not env_ok:
        print("\n⚠️  Please configure your .env file before continuing.")
        print("You can still run the app, but some features may not work.")
        input("Press Enter to continue anyway, or Ctrl+C to exit...")
    
    # Start backend
    backend_process = start_backend()
    
    if backend_process is None:
        print("❌ Could not start backend. Exiting.")
        return
    
    try:
        # Start frontend (this will block)
        start_frontend()
    finally:
        # Cleanup: kill backend process
        if backend_process:
            print("🛑 Stopping backend server...")
            backend_process.terminate()
            backend_process.wait()

if __name__ == "__main__":
    main()
