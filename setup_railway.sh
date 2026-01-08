#!/bin/bash

# Quick setup script for Railway.app deployment

echo "🚂 Setting up your dashboard for Railway.app deployment..."
echo ""

# Check if git is initialized
if [ ! -d ".git" ]; then
    echo "📦 Initializing git repository..."
    git init
    echo "✓ Git repository initialized"
else
    echo "✓ Git repository already exists"
fi

# Check for Railway configuration files
echo ""
echo "📋 Checking Railway configuration files..."

if [ -f "Procfile" ]; then
    echo "✓ Procfile found"
    echo "  Content: $(cat Procfile)"
else
    echo "❌ Procfile not found!"
fi

if [ -f "railway.json" ]; then
    echo "✓ railway.json found"
else
    echo "⚠️  railway.json not found (optional)"
fi

if [ -f "requirements.txt" ]; then
    echo "✓ requirements.txt found"
else
    echo "❌ requirements.txt not found!"
fi

# Check if data files exist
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

missing_files=0
for file in "${data_files[@]}"; do
    if [ -f "$file" ]; then
        echo "✓ $file"
    else
        echo "❌ Missing: $file"
        missing_files=$((missing_files + 1))
    fi
done

echo ""
if [ $missing_files -eq 0 ]; then
    echo "✅ All data files present!"
else
    echo "⚠️  Warning: $missing_files data file(s) missing"
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ Setup check complete!"
echo ""
echo "📋 Next steps to deploy on Railway:"
echo ""
echo "1. Commit your code:"
echo "   git add ."
echo "   git commit -m 'Ready for Railway deployment'"
echo ""
echo "2. Create GitHub repository (if not done):"
echo "   - Go to https://github.com/new"
echo "   - Create a new repository"
echo "   - Don't initialize with README"
echo ""
echo "3. Push to GitHub:"
echo "   git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git"
echo "   git branch -M main"
echo "   git push -u origin main"
echo ""
echo "4. Deploy on Railway:"
echo "   - Go to https://railway.app"
echo "   - Sign in with GitHub"
echo "   - Click 'New Project' → 'Deploy from GitHub repo'"
echo "   - Select your repository"
echo "   - Railway will auto-deploy!"
echo ""
echo "5. Get your public URL:"
echo "   - Go to your service → Settings → Domains"
echo "   - Click 'Generate Domain'"
echo ""
echo "📖 For detailed instructions, see: RAILWAY_DEPLOYMENT.md"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

