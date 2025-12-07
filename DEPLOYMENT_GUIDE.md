# 🚀 ML API Deployment Guide

## Overview
This guide covers deploying the Football Betting AI System ML API to Render and connecting it to the footy-oracle-v2 frontend.

## Prerequisites
- GitHub account with access to `football-betting-ai-system` repo
- Render account (free tier works)
- Access to `footy-oracle-v2` backend for environment variables

## Step 1: Deploy ML API to Render

### Option A: Using Blueprint (Recommended)
1. Go to [Render Dashboard](https://dashboard.render.com/)
2. Click **"New +"** → **"Blueprint"**
3. Connect to GitHub repository: `dannythehat/football-betting-ai-system`
4. Render will auto-detect `render.yaml` and create the service
5. Click **"Apply"** to deploy

### Option B: Manual Deployment
1. Go to [Render Dashboard](https://dashboard.render.com/)
2. Click **"New +"** → **"Web Service"**
3. Connect GitHub repository: `dannythehat/football-betting-ai-system`
4. Configure:
   - **Name**: `football-ml-api`
   - **Region**: Oregon (US West)
   - **Branch**: `main`
   - **Root Directory**: `user-api`
   - **Runtime**: Python 3
   - **Build Command**: `cd .. && pip install -r requirements.txt`
   - **Start Command**: `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Click **"Create Web Service"**

## Step 2: Verify Deployment

Once deployed, your ML API will be available at:
```
https://football-ml-api.onrender.com
```

### Test Endpoints

**Health Check:**
```bash
curl https://football-ml-api.onrender.com/api/health
```

Expected response:
```json
{
  "status": "healthy",
  "smart_bets_loaded": true
}
```

**Root Endpoint:**
```bash
curl https://football-ml-api.onrender.com/
```

Expected response:
```json
{
  "message": "Football Betting AI System API",
  "version": "1.0.0",
  "endpoints": {
    "health": "/api/health",
    "smart_bets": "/api/smart-bets/predict",
    "golden_bets": "/api/v1/predictions/golden-bets",
    "golden_bets_config": "/api/v1/predictions/golden-bets/config",
    "value_bets": "/api/v1/predictions/value-bets",
    "value_bets_config": "/api/v1/predictions/value-bets/config"
  }
}
```

## Step 3: Connect to footy-oracle-v2

### Update Backend Environment Variable

1. Go to footy-oracle-v2 backend deployment (Render)
2. Navigate to **Environment** tab
3. Add/Update environment variable:
   ```
   ML_API_URL=https://football-ml-api.onrender.com
   ```
4. Save and redeploy

### Verify Integration

The footy-oracle-v2 backend will now call the ML API for:
- **Golden Bets**: `GET /api/golden-bets/today`
- **Value Bets**: `GET /api/value-bets/today`

## API Endpoints

### Golden Bets
**POST** `/api/v1/predictions/golden-bets`

Request:
```json
{
  "matches": [
    {
      "id": "12345",
      "home_team": "Team A",
      "away_team": "Team B",
      "date": "2025-12-07T14:00:00Z",
      "stats": {
        "home_goals_avg": 1.5,
        "away_goals_avg": 1.2
      },
      "odds": {
        "goals_over_2_5": 1.85
      }
    }
  ]
}
```

Response:
```json
{
  "golden_bets": [...],
  "total_candidates": 15,
  "selected_count": 3
}
```

### Value Bets
**POST** `/api/v1/predictions/value-bets`

Same request format as Golden Bets.

Response:
```json
{
  "value_bets": [...],
  "total_analyzed": 15,
  "value_bets_found": 5
}
```

## Troubleshooting

### Build Fails
- Check `requirements.txt` has all dependencies
- Verify Python version (3.11.0)
- Check build logs in Render dashboard

### Health Check Fails
- Ensure `/api/health` endpoint is accessible
- Check start command is correct
- Verify port binding to `$PORT`

### Integration Issues
- Verify `ML_API_URL` is set correctly in footy-oracle-v2
- Check CORS is enabled (already configured)
- Test endpoints manually with curl/Postman

## Next Steps

1. ✅ Deploy ML API to Render
2. ✅ Verify health check passes
3. ✅ Update footy-oracle-v2 environment variable
4. ✅ Test Golden Bets endpoint
5. ✅ Test Value Bets endpoint
6. 🎯 Monitor predictions and accuracy

## Support

For issues or questions:
- Check Render logs for errors
- Review GitHub issues in both repos
- Test endpoints individually before integration
