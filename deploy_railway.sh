#!/bin/bash

# Railway CLI Deployment Script (No Git Required)

echo "🚂 Railway.app Deployment Script"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check if Railway CLI is installed
if ! command -v railway &> /dev/null; then
    echo "❌ Railway CLI not found!"
    echo ""
    echo "📦 Installing Railway CLI..."
    echo ""
    echo "Please run one of these commands:"
    echo ""
    echo "Option 1 (Linux/Mac):"
    echo "  curl -fsSL https://railway.app/install.sh | sh"
    echo ""
    echo "Option 2 (with npm):"
    echo "  npm install -g @railway/cli"
    echo ""
    echo "Then run this script again."
    exit 1
fi

echo "✓ Railway CLI found: $(railway --version)"
echo ""

# Check if logged in
if ! railway whoami &> /dev/null; then
    echo "🔐 Not logged in to Railway"
    echo "   Running: railway login"
    echo ""
    railway login
    echo ""
else
    echo "✓ Logged in to Railway"
    railway whoami
    echo ""
fi

# Check for required files
echo "📋 Checking required files..."

missing_files=0

if [ ! -f "Procfile" ]; then
    echo "❌ Procfile not found!"
    missing_files=$((missing_files + 1))
else
    echo "✓ Procfile found"
fi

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

echo ""

if [ $missing_files -gt 0 ]; then
    echo "❌ Missing required files. Please fix and try again."
    exit 1
fi

# Check if railway project is initialized
if [ ! -f "railway.toml" ] && [ ! -f ".railway" ]; then
    echo "📦 Initializing Railway project..."
    echo "   This will create a new project on Railway"
    echo ""
    railway init
    echo ""
else
    echo "✓ Railway project already initialized"
    echo ""
fi

# Deploy
echo "🚀 Deploying to Railway..."
echo "   This may take a few minutes..."
echo ""
railway up

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ Deployment complete!"
echo ""
echo "📱 Get your public URL:"
echo "   railway domain"
echo ""
echo "📊 View logs:"
echo "   railway logs"
echo ""
echo "🌐 Open dashboard:"
echo "   railway open"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

