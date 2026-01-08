#!/bin/bash
# Run Streamlit with file watching disabled to avoid inotify issues

# Kill any existing Streamlit processes on port 8501
echo "Checking for existing Streamlit processes..."
lsof -ti:8501 | xargs kill -9 2>/dev/null && echo "✓ Killed existing process on port 8501" || echo "✓ Port 8501 is free"
pkill -f "streamlit run" 2>/dev/null && sleep 1 || true

# Set environment variable to use polling instead of inotify
export STREAMLIT_SERVER_FILE_WATCHER_TYPE=poll

# Ensure the virtual environment is activated
if [ -d "venv" ]; then
    source venv/bin/activate
elif [ -d ".venv" ]; then
    source .venv/bin/activate
fi

echo "Starting Streamlit with polling file watcher (avoids inotify limit issues)..."
streamlit run streamlit_dashboard.py --server.port 8501 --server.address 0.0.0.0

