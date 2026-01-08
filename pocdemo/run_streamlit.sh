#!/bin/bash

# Streamlit Dashboard Runner Script

echo "=========================================="
echo "Starting Streamlit Dashboard"
echo "=========================================="
echo ""

# Check if Streamlit is installed
if ! command -v streamlit &> /dev/null; then
    echo "Streamlit is not installed. Installing..."
    pip3 install streamlit plotly
fi

# Check if required packages are installed
echo "Checking dependencies..."
python3 -c "import pandas, numpy, plotly" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Installing required packages..."
    pip3 install -r requirements.txt
fi

# Run Streamlit
echo ""
echo "Starting dashboard on http://localhost:8501"
echo "Press Ctrl+C to stop"
echo ""
streamlit run streamlit_dashboard.py
