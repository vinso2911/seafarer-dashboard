# Railway.app Deployment Guide

Complete guide to deploy your Streamlit dashboard on Railway.app for free.

## 🚀 Two Deployment Options

### Option 1: Railway CLI (No Git Required) ⭐ RECOMMENDED FOR YOU
**See: [RAILWAY_CLI_DEPLOYMENT.md](RAILWAY_CLI_DEPLOYMENT.md)**

Deploy directly from your local machine without using git or GitHub.

### Option 2: GitHub Integration (Below)
Deploy by connecting to a GitHub repository.

## Prerequisites

1. A GitHub account (free)
2. A Railway account (free at https://railway.app)
3. Your code pushed to a GitHub repository

## Step-by-Step Deployment

### Step 1: Prepare Your Code

Your project is already configured with:
- ✅ `Procfile` - Tells Railway how to start your app
- ✅ `railway.json` - Railway configuration
- ✅ `requirements.txt` - Python dependencies
- ✅ `.gitignore` - Excludes unnecessary files

### Step 2: Initialize Git (if not already done)

```bash
cd /home/thinkpalm/Documents/pocdemoJan7

# Initialize git repository
git init

# Add all files
git add .

# Commit
git commit -m "Initial commit: Streamlit dashboard for Railway"
```

### Step 3: Create GitHub Repository

1. Go to https://github.com/new
2. Create a new repository (e.g., `seafarer-dashboard`)
3. **DO NOT** initialize with README, .gitignore, or license
4. Copy the repository URL

### Step 4: Push Code to GitHub

```bash
# Add GitHub remote (replace with your repository URL)
git remote add origin https://github.com/YOUR_USERNAME/seafarer-dashboard.git

# Push to GitHub
git branch -M main
git push -u origin main
```

### Step 5: Deploy on Railway

1. **Sign up/Login to Railway**
   - Go to https://railway.app
   - Click "Start a New Project"
   - Sign in with GitHub

2. **Create New Project**
   - Click "New Project"
   - Select "Deploy from GitHub repo"
   - Authorize Railway to access your GitHub (if first time)
   - Select your repository: `seafarer-dashboard`

3. **Configure Deployment**
   - Railway will automatically detect it's a Python project
   - It will use the `Procfile` to start your app
   - The build will start automatically

4. **Wait for Deployment**
   - Railway will install dependencies from `requirements.txt`
   - Then start your Streamlit app
   - This takes 2-5 minutes

5. **Get Your Public URL**
   - Once deployed, click on your service
   - Go to "Settings" tab
   - Under "Domains", click "Generate Domain"
   - Your dashboard will be live at: `https://YOUR_APP_NAME.up.railway.app`

### Step 6: Configure Environment Variables (Optional)

If you use OpenAI API keys:

1. Go to your service in Railway
2. Click "Variables" tab
3. Add variable:
   - **Name**: `OPENAI_API_KEY`
   - **Value**: Your OpenAI API key
4. Click "Add"

The app will automatically use this environment variable.

## Railway Free Tier Limits

- ✅ **$5 free credit per month** (usually enough for small apps)
- ✅ **Automatic deployments** on git push
- ✅ **Custom domains** support
- ✅ **HTTPS** enabled by default
- ⚠️ **Apps sleep after inactivity** (wake up on first request)
- ⚠️ **No persistent storage** (use external storage for data)

## Updating Your App

Simply push changes to GitHub:

```bash
git add .
git commit -m "Update dashboard"
git push
```

Railway will automatically detect the change and redeploy your app!

## Monitoring

- **Logs**: Click on your service → "Deployments" → Click on a deployment → View logs
- **Metrics**: View CPU, Memory, and Network usage in the dashboard
- **Status**: Check deployment status and health

## Troubleshooting

### App won't start
- Check logs in Railway dashboard
- Verify `Procfile` is correct
- Ensure `requirements.txt` has all dependencies

### Port errors
- Railway automatically sets `$PORT` environment variable
- The `Procfile` uses this: `--server.port $PORT`
- This should work automatically

### Data files not found
- Make sure all CSV files are committed to git
- Check that data files are in the `pocdemo/` directory
- The dashboard auto-detects the data directory

### Build fails
- Check Railway logs for error messages
- Verify all packages in `requirements.txt` are valid
- Some packages might need system dependencies (Railway handles this automatically)

### App is slow
- Railway free tier has resource limits
- Consider upgrading if you need more resources
- Optimize data loading (caching is already implemented)

## Cost Management

Railway charges based on usage:
- **Free tier**: $5 credit/month
- **Pricing**: Pay-as-you-go after free credit
- **Monitor usage**: Check "Usage" tab in Railway dashboard
- **Set spending limits**: Go to Project Settings → Usage Limits

## Custom Domain (Optional)

1. Go to your service → Settings → Domains
2. Click "Custom Domain"
3. Enter your domain name
4. Follow DNS configuration instructions
5. Railway will provision SSL certificate automatically

## Support

- Railway Docs: https://docs.railway.app
- Railway Discord: https://discord.gg/railway
- Railway Status: https://status.railway.app

---

## Quick Reference

**Files needed for Railway:**
- `Procfile` - Start command
- `railway.json` - Configuration (optional)
- `requirements.txt` - Dependencies
- All data files (CSV) in repository

**Deployment URL format:**
`https://YOUR_APP_NAME.up.railway.app`

**Update command:**
```bash
git push
```

That's it! Your dashboard is now live on Railway! 🚀

