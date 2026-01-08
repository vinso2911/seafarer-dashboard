#!/bin/bash

# Seafarer Employee Data Analysis - Run Script

echo "=========================================="
echo "Seafarer Employee Data Analysis POC"
echo "=========================================="
echo ""

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed"
    exit 1
fi

# Check if required packages are installed
echo "Checking dependencies..."
python3 -c "import pandas, numpy, matplotlib, seaborn, sklearn, scipy" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Installing required packages..."
    pip3 install -r requirements.txt
fi

# Create output directory
mkdir -p analysis_output

# Run analysis
echo ""
echo "Starting analysis..."
echo ""
python3 main_analysis.py

echo ""
echo "=========================================="
echo "Analysis complete! Check 'analysis_output' directory for results."
echo "=========================================="

