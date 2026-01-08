# Free Hosting Deployment Guide

This guide will help you deploy your Streamlit dashboard for free using **Streamlit Community Cloud**.

## Option 1: Streamlit Community Cloud (Recommended - Easiest & Free)

### Prerequisites
1. A GitHub account (free)
2. Your code pushed to a GitHub repository

### Steps to Deploy

#### 1. Initialize Git Repository (if not already done)
```bash
cd /home/thinkpalm/Documents/pocdemoJan7
git init
git add .
git commit -m "Initial commit: Streamlit dashboard"
```

#### 2. Create GitHub Repository
1. Go to https://github.com/new
2. Create a new repository (e.g., `seafarer-dashboard`)
3. **DO NOT** initialize with README, .gitignore, or license (we already have these)

#### 3. Push Code to GitHub
```bash
# Add your GitHub repository as remote
git remote add origin https://github.com/YOUR_USERNAME/seafarer-dashboard.git

# Push your code
git branch -M main
git push -u origin main
```

#### 4. Deploy on Streamlit Community Cloud
1. Go to https://share.streamlit.io/
2. Sign in with your GitHub account
3. Click "New app"
4. Select your repository: `YOUR_USERNAME/seafarer-dashboard`
5. **Main file path**: `pocdemo/streamlit_dashboard.py`
6. Click "Deploy"

Your dashboard will be live at: `https://YOUR_APP_NAME.streamlit.app`

### Important Notes for Streamlit Cloud
- ✅ All data files (CSV files) must be in the repository
- ✅ `requirements.txt` must be at the root or in the same directory as the dashboard
- ✅ The app will automatically install dependencies from `requirements.txt`
- ✅ Free tier includes unlimited apps and deployments
- ✅ Apps sleep after 1 week of inactivity (wake up on first visit)

---

## Option 2: Render (Alternative Free Hosting)

### Steps
1. Go to https://render.com
2. Sign up with GitHub
3. Create a new "Web Service"
4. Connect your GitHub repository
5. Configure:
   - **Build Command**: `pip install -r pocdemo/requirements.txt`
   - **Start Command**: `streamlit run pocdemo/streamlit_dashboard.py --server.port $PORT --server.address 0.0.0.0`
   - **Environment**: Python 3

---

## Option 3: Railway (Alternative Free Hosting) ⭐ RECOMMENDED

**See detailed guide: [RAILWAY_DEPLOYMENT.md](RAILWAY_DEPLOYMENT.md)**

### Quick Steps
1. Go to https://railway.app
2. Sign up with GitHub
3. Create a new project from GitHub repo
4. Select your repository
5. Railway will automatically detect and deploy using the `Procfile`
6. Get your public URL from Settings → Domains

**Configuration files already created:**
- ✅ `Procfile` - Start command configured
- ✅ `railway.json` - Railway configuration
- ✅ `requirements.txt` - Dependencies listed

---

## Troubleshooting

### If data files are not found:
- Make sure all CSV files are committed to git
- Check that the `data_dir` parameter in `SeafarerDataAnalyzer()` points to the correct directory

### If dependencies fail to install:
- Check `requirements.txt` is in the correct location
- Verify all package versions are compatible

### If the app is slow:
- Streamlit Community Cloud provides limited resources on free tier
- Consider optimizing data loading with caching (already implemented)

---

## Security Notes

⚠️ **Important**: If your dashboard uses OpenAI API keys:
- Use Streamlit's secrets management: https://docs.streamlit.io/streamlit-community-cloud/deploy-your-app/secrets-management
- Never commit API keys to your repository
- Add `.streamlit/secrets.toml` to `.gitignore` (already done)

---

## Quick Start Commands

```bash
# Initialize git (if needed)
git init
git add .
git commit -m "Ready for deployment"

# Connect to GitHub (replace with your repo URL)
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git branch -M main
git push -u origin main
```

Then deploy on Streamlit Community Cloud following steps above!

