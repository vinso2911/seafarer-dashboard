# Railway.app Deployment Without Git

Deploy your Streamlit dashboard directly to Railway using Railway CLI - **no git required!**

## Prerequisites

1. A Railway account (free at https://railway.app)
2. Railway CLI installed on your machine

## Step 1: Install Railway CLI

### Linux/Mac:
```bash
curl -fsSL https://railway.app/install.sh | sh
```

### Or using npm (if you have Node.js):
```bash
npm install -g @railway/cli
```

### Verify installation:
```bash
railway --version
```

## Step 2: Login to Railway

```bash
railway login
```

This will open your browser to authenticate with Railway.

## Step 3: Create a New Project

```bash
cd /home/thinkpalm/Documents/pocdemoJan7
railway init
```

This will:
- Create a new Railway project
- Link your local directory to Railway
- Generate a `railway.toml` config file

## Step 4: Deploy Your Dashboard

```bash
railway up
```

This command will:
- Package your application
- Upload it to Railway
- Deploy it automatically
- Show you the deployment URL

## Step 5: Get Your Public URL

After deployment, Railway will provide a URL. To get it anytime:

```bash
railway domain
```

Or check in Railway dashboard:
1. Go to https://railway.app
2. Select your project
3. Go to Settings → Domains
4. Click "Generate Domain"

## Configuration

Your project already has:
- ✅ `Procfile` - Start command for Streamlit
- ✅ `railway.json` - Railway configuration
- ✅ `requirements.txt` - Python dependencies

## Environment Variables (Optional)

If you need to set environment variables (like OpenAI API key):

```bash
railway variables set OPENAI_API_KEY=your_key_here
```

Or use the Railway dashboard:
1. Go to your project → Variables tab
2. Add your variables

## Updating Your App

Simply run:
```bash
railway up
```

This will redeploy your app with the latest changes.

## View Logs

```bash
railway logs
```

## Other Useful Commands

```bash
# Check status
railway status

# Open dashboard in browser
railway open

# View project info
railway whoami
```

## Advantages of CLI Deployment

✅ **No git required** - Deploy directly from local
✅ **Fast deployment** - No need to push to GitHub
✅ **Easy updates** - Just run `railway up`
✅ **Full control** - All Railway features available

## Troubleshooting

### Railway CLI not found
- Make sure it's installed: `railway --version`
- Add to PATH if needed

### Deployment fails
- Check logs: `railway logs`
- Verify `Procfile` is correct
- Ensure all dependencies in `requirements.txt`

### Port errors
- Railway automatically handles ports
- The `Procfile` uses `$PORT` which Railway sets automatically

## Cost

- **Free tier**: $5 credit per month
- **Pay-as-you-go**: After free credit
- Monitor usage in Railway dashboard

---

## Quick Start Commands

```bash
# 1. Install Railway CLI
curl -fsSL https://railway.app/install.sh | sh

# 2. Login
railway login

# 3. Initialize project
cd /home/thinkpalm/Documents/pocdemoJan7
railway init

# 4. Deploy
railway up

# 5. Get URL
railway domain
```

That's it! Your dashboard is live! 🚀

