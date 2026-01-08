#!/bin/bash

# Setup script for Streamlit Community Cloud deployment

echo "☁️  Streamlit Community Cloud Setup"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "This will help you deploy to Streamlit Community Cloud"
echo "(100% free, no credit card, unlimited apps)"
echo ""

# Check if git is initialized
if [ ! -d ".git" ]; then
    echo "📦 Initializing git repository..."
    git init
    echo "✓ Git repository initialized"
else
    echo "✓ Git repository already exists"
fi

# Check for required files
echo ""
echo "📋 Checking required files..."

missing_files=0

if [ ! -f "requirements.txt" ]; then
    echo "❌ requirements.txt not found!"
    missing_files=$((missing_files + 1))
else
    echo "✓ requirements.txt found"
fi

if [ ! -f "pocdemo/streamlit_dashboard.py" ]; then
    echo "❌ pocdemo/streamlit_dashboard.py not found!"
    missing_files=$((missing_files + 1))
else
    echo "✓ streamlit_dashboard.py found"
fi

# Check data files
echo ""
echo "📊 Checking data files..."
data_files=(
    "pocdemo/heartrate_data_nov2025.csv"
    "pocdemo/work_records_nov2025.csv"
    "pocdemo/step_data_nov2025.csv"
    "pocdemo/temperature_data_nov2025.csv"
    "pocdemo/humidity_data_nov2025.csv"
    "pocdemo/noise_data_nov2025.csv"
    "pocdemo/synthetic_sleep_intervals_nov2025_multisegment.csv"
)

missing_data=0
for file in "${data_files[@]}"; do
    if [ ! -f "$file" ]; then
        echo "❌ Missing: $file"
        missing_data=$((missing_data + 1))
    fi
done

if [ $missing_data -eq 0 ]; then
    echo "✓ All data files present"
else
    echo "⚠️  Warning: $missing_data data file(s) missing"
fi

if [ $missing_files -gt 0 ]; then
    echo ""
    echo "❌ Missing required files. Please fix and try again."
    exit 1
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ Setup check complete!"
echo ""
echo "📋 Next steps:"
echo ""
echo "1. Add and commit your files:"
echo "   git add ."
echo "   git commit -m 'Ready for Streamlit Cloud deployment'"
echo ""
echo "2. Create GitHub repository:"
echo "   - Go to https://github.com/new"
echo "   - Repository name: seafarer-dashboard (or any name)"
echo "   - Make it PUBLIC (required for free Streamlit Cloud)"
echo "   - DO NOT initialize with README, .gitignore, or license"
echo "   - Click 'Create repository'"
echo ""
echo "3. Push to GitHub:"
echo "   git remote add origin https://github.com/YOUR_USERNAME/seafarer-dashboard.git"
echo "   git branch -M main"
echo "   git push -u origin main"
echo ""
echo "4. Deploy on Streamlit Cloud:"
echo "   - Go to https://share.streamlit.io/"
echo "   - Sign in with GitHub"
echo "   - Click 'New app'"
echo "   - Select your repository: seafarer-dashboard"
echo "   - Main file path: pocdemo/streamlit_dashboard.py"
echo "   - Click 'Deploy'"
echo ""
echo "5. Your dashboard will be live at:"
echo "   https://YOUR_APP_NAME.streamlit.app"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "💡 Tips:"
echo "   - Repository must be PUBLIC for free tier"
echo "   - Updates: Just push to GitHub, auto-deploys!"
echo "   - No credit card required"
echo "   - Unlimited apps and deployments"
echo ""

