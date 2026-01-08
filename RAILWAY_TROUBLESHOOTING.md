# Railway Dashboard Empty - Troubleshooting Guide

If your dashboard is showing empty or errors, follow these steps:

## Step 1: Check Railway Logs

View the deployment logs to see what's happening:

```bash
railway logs
```

Or in Railway dashboard:
1. Go to your project
2. Click on your service
3. Go to "Deployments" tab
4. Click on the latest deployment
5. View "Build Logs" and "Deploy Logs"

## Step 2: Verify Files Are Uploaded

Railway should upload all files in your project directory. Check:

1. **Are CSV files in the repository?**
   - All data files should be in `pocdemo/` directory
   - Files needed:
     - `heartrate_data_nov2025.csv`
     - `work_records_nov2025.csv`
     - `step_data_nov2025.csv`
     - `temperature_data_nov2025.csv`
     - `humidity_data_nov2025.csv`
     - `noise_data_nov2025.csv`
     - `synthetic_sleep_intervals_nov2025_multisegment.csv`

2. **Check .railwayignore**
   - Make sure CSV files are NOT in `.railwayignore`
   - The file I created excludes unnecessary files but keeps CSV files

## Step 3: Check Error Messages

The dashboard now has improved error handling. When you open it, you should see:
- Current directory path
- Script directory path
- Which directories were checked
- What files were found

This will help identify the issue.

## Step 4: Verify Procfile

Make sure your `Procfile` is correct:

```
web: streamlit run pocdemo/streamlit_dashboard.py --server.port $PORT --server.address 0.0.0.0
```

## Step 5: Common Issues & Solutions

### Issue: "Data files not found" error

**Solution 1: Files not uploaded**
- Railway CLI might not upload all files
- Try redeploying: `railway up`
- Check file sizes - very large files might timeout

**Solution 2: Wrong working directory**
- The dashboard now tries multiple paths automatically
- Check the error message to see which paths were tried

**Solution 3: Files in wrong location**
- All CSV files should be in `pocdemo/` directory
- The dashboard looks for files relative to `streamlit_dashboard.py`

### Issue: Dashboard loads but shows no data

**Check:**
1. Are there errors in the browser console? (F12 → Console)
2. Check Railway logs for Python errors
3. Verify data files are readable (not corrupted)

### Issue: "Module not found" errors

**Solution:**
- Check `requirements.txt` has all dependencies
- Railway installs from `requirements.txt` automatically
- Check build logs to see if installation succeeded

## Step 6: Manual Verification

Create a test file to verify files are accessible:

```python
# test_files.py
import os

print("Current directory:", os.getcwd())
print("\nFiles in current directory:")
for f in os.listdir('.'):
    print(f"  - {f}")

print("\nFiles in pocdemo/ directory:")
if os.path.exists('pocdemo'):
    for f in os.listdir('pocdemo'):
        if f.endswith('.csv'):
            size = os.path.getsize(f'pocdemo/{f}')
            print(f"  - {f} ({size:,} bytes)")
```

Add this to your dashboard temporarily to debug.

## Step 7: Redeploy

After making changes:

```bash
railway up
```

## Step 8: Check File Sizes

Very large CSV files might cause issues:
- Check file sizes: `ls -lh pocdemo/*.csv`
- If files are very large (>100MB), consider:
  - Compressing them
  - Using a database instead
  - Loading data from external storage

## Still Not Working?

1. **Check Railway Status**: https://status.railway.app
2. **View Detailed Logs**: `railway logs --tail 100`
3. **Try a fresh deployment**: 
   ```bash
   railway service delete
   railway init
   railway up
   ```

## Quick Debug Commands

```bash
# View logs
railway logs

# Check service status
railway status

# View variables
railway variables

# Open dashboard
railway open
```

## Contact Support

If nothing works:
- Railway Discord: https://discord.gg/railway
- Railway Docs: https://docs.railway.app
- Check the error message in the dashboard - it now shows detailed debug info!

