#!/bin/bash

# Setup script for deploying Streamlit dashboard to free hosting

echo "🚀 Setting up your dashboard for free hosting..."
echo ""

# Check if git is initialized
if [ ! -d ".git" ]; then
    echo "📦 Initializing git repository..."
    git init
    echo "✓ Git repository initialized"
else
    echo "✓ Git repository already exists"
fi

# Check if requirements.txt exists at root
if [ -f "requirements.txt" ]; then
    echo "✓ requirements.txt found at root"
else
    echo "⚠️  Warning: requirements.txt not found at root"
fi

# Check if .gitignore exists
if [ -f ".gitignore" ]; then
    echo "✓ .gitignore found"
else
    echo "⚠️  Warning: .gitignore not found"
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "📋 Next steps:"
echo "1. Review files to be committed: git status"
echo "2. Add all files: git add ."
echo "3. Commit: git commit -m 'Initial commit: Streamlit dashboard'"
echo "4. Create a GitHub repository at https://github.com/new"
echo "5. Push your code:"
echo "   git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git"
echo "   git branch -M main"
echo "   git push -u origin main"
echo "6. Deploy on Streamlit Community Cloud: https://share.streamlit.io/"
echo "   - Main file path: pocdemo/streamlit_dashboard.py"
echo ""
echo "📖 For detailed instructions, see DEPLOYMENT.md"

