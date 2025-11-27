# ⚽ FlashScore-Style Football Betting AI System

**Complete fixture database + AI evaluation layer**

---

## 🎯 System Overview

Your system now works exactly like FlashScore with AI predictions on top:

### **Two-Layer Architecture**

```
┌─────────────────────────────────────────────────────────┐
│  LAYER 1: Persistent Fixture Database (Like FlashScore) │
│  - ALL leagues worldwide                                 │
│  - Past results (3 days)                                 │
│  - Live scores                                           │
│  - Upcoming fixtures (7 days)                            │
│  - Updates every 2 hours                                 │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│  LAYER 2: Daily AI Evaluation                           │
│  - Runs on today's fixtures                              │
│  - ML predictions for each match                         │
│  - Golden bets                                           │
│  - Value bets                                            │
│  - Daily betbuilder                                      │
│  - Runs once daily at 8am Sofia time                     │
└─────────────────────────────────────────────────────────┘
```

---

## 📊 Data Structure (FlashScore Style)

### Fixture Database Format

```json
{
  "fixtures_by_date": {
    "2025-11-27": {
      "England": {
        "Premier League": {
          "league_id": 39,
          "country": "England",
          "logo": "https://...",
          "flag": "https://...",
          "fixtures": [
            {
              "fixture_id": 12345,
              "date": "2025-11-27T20:00:00+00:00",
              "timestamp": 1732737600,
              "status": {
                "short": "NS",  // NS=Not Started, FT=Finished, LIVE=In Progress
                "long": "Not Started",
                "elapsed": null
              },
              "venue": {
                "name": "Old Trafford",
                "city": "Manchester"
              },
              "home_team": {
                "id": 33,
                "name": "Manchester United",
                "logo": "https://..."
              },
              "away_team": {
                "id": 34,
                "name": "Newcastle United",
                "logo": "https://..."
              },
              "goals": {
                "home": null,  // null for upcoming, number for finished
                "away": null
              },
              "score": {
                "halftime": {"home": null, "away": null},
                "fulltime": {"home": null, "away": null}
              }
            }
          ]
        },
        "Championship": { ... },
        "League Two": { ... }
      },
      "Spain": {
        "La Liga": { ... }
      },
      "Germany": {
        "Bundesliga": { ... }
      },
      "Argentina": {
        "Torneo Betano": { ... }
      },
      "Asia": {
        "AFC Champions League 2": { ... }
      }
      // ... ALL countries and leagues
    }
  }
}
```

### AI Evaluation Output Format

```json
{
  "ai_predictions.json": {
    "generated_at": "2025-11-27T08:00:00",
    "date": "2025-11-27",
    "total_predictions": 150,
    "predictions": [
      {
        "fixture_id": 12345,
        "home_team": "Manchester United",
        "away_team": "Newcastle United",
        "kickoff": "2025-11-27T20:00:00+00:00",
        "league": "Premier League",
        "country": "England",
        "status": "NS",
        "predicted_outcome": "home_win",
        "probabilities": {
          "home_win": 0.52,
          "draw": 0.28,
          "away_win": 0.20,
          "over25": 0.68,
          "btts": 0.55,
          "corners_over95": 0.62,
          "cards_over35": 0.45
        },
        "confidence": 0.58
      }
    ]
  }
}
```

---

## 🔄 Automation Schedule

| Task | Frequency | Time (Sofia) | Time (UTC) | Purpose |
|------|-----------|--------------|------------|---------|
| **Update Fixture Database** | Every 2 hours | All day | All day | Keep fixtures fresh (like FlashScore) |
| **Daily AI Evaluation** | Once daily | 8:00 AM | 6:00 AM | Generate predictions for today |
| **Model Training** | Weekly | 5:00 AM Sunday | 3:00 AM Sunday | Retrain ML models |

---

## 📁 File Structure

```
shared/
├── fixtures_database/              # Persistent fixture database
│   ├── fixtures_database.json     # Full database (10 days)
│   ├── today_fixtures.json        # Today's fixtures (quick access)
│   └── database_summary.json      # Statistics
│
└── ml_outputs/                     # Daily AI evaluation
    ├── ai_predictions.json         # All predictions
    ├── golden_bets.json           # High-confidence bets
    ├── value_bets.json            # Value opportunities
    └── betbuilder.json            # Daily betbuilder

footy_oracle_v2/
├── scripts/
│   ├── fetch_all_fixtures_persistent.py    # Fetch ALL fixtures
│   ├── run_daily_ai_evaluation.py          # AI evaluation layer
│   └── train_models_cloud.py               # Model training
│
└── models/
    ├── over25.pkl                  # Over 2.5 goals model
    ├── btts.pkl                    # BTTS model
    ├── corners_over95.pkl          # Corners model
    ├── cards_over35.pkl            # Cards model
    └── metadata.json               # Training metrics
```

---

## 🌍 Coverage

### **ALL Leagues Worldwide**

The system fetches fixtures from **EVERY league** that API-Football covers:

- ✅ **Europe:** Premier League, La Liga, Serie A, Bundesliga, Ligue 1, Championship, Eredivisie, Primeira Liga, etc.
- ✅ **South America:** Copa Libertadores, Brasileirão, Argentine Primera, etc.
- ✅ **Asia:** AFC Champions League, J-League, K-League, Chinese Super League, etc.
- ✅ **Africa:** CAF Champions League, Egyptian Premier League, etc.
- ✅ **North America:** MLS, Liga MX, etc.
- ✅ **International:** World Cup, Euro, Copa America, Nations League, etc.
- ✅ **Lower Leagues:** League Two, National League, Regional leagues, etc.

**Total:** 800+ leagues from 150+ countries

---

## 🚀 How It Works

### **Step 1: Fixture Database Updates (Every 2 Hours)**

```bash
# Runs automatically via GitHub Actions
python footy_oracle_v2/scripts/fetch_all_fixtures_persistent.py
```

**What it does:**
1. Fetches ALL fixtures from API-Football
2. Organizes by country → league → fixtures
3. Includes past 3 days (results) + today + next 7 days
4. Saves to `shared/fixtures_database/`
5. Pushes to frontend repo

**Output:**
- `fixtures_database.json` - Complete database
- `today_fixtures.json` - Today's fixtures only
- `database_summary.json` - Statistics

### **Step 2: Daily AI Evaluation (8am Sofia Time)**

```bash
# Runs automatically via GitHub Actions
python footy_oracle_v2/scripts/run_daily_ai_evaluation.py
```

**What it does:**
1. Loads today's fixtures from database
2. Runs ML predictions on upcoming matches
3. Generates golden bets (high confidence)
4. Generates value bets (positive EV)
5. Creates daily betbuilder (if applicable)
6. Saves to `shared/ml_outputs/`
7. Pushes to frontend repo

**Output:**
- `ai_predictions.json` - All predictions
- `golden_bets.json` - Top bets
- `value_bets.json` - Value opportunities
- `betbuilder.json` - Daily combo bet

---

## 🎨 Frontend Integration (FlashScore Style)

### **Fixture Display**

Your frontend should display fixtures grouped by:

1. **Date tabs** (Yesterday, Today, Tomorrow, etc.)
2. **Country sections** (England, Spain, Germany, etc.)
3. **League subsections** (Premier League, Championship, etc.)
4. **Individual fixtures** with:
   - Team names and logos
   - Kickoff time
   - Live score (if in progress)
   - Final score (if finished)
   - **AI prediction badge** (if available)

### **Example UI Structure**

```
┌─────────────────────────────────────────────┐
│  [MON] [TUE] [WED] [TODAY] [FRI] [SAT] [SUN]│
├─────────────────────────────────────────────┤
│  All games                          6    135 │
├─────────────────────────────────────────────┤
│  FAVOURITE COMPETITIONS                      │
│  🏴 England - Premier League            12   │
│  🇪🇺 Europe - Champions League          8    │
├─────────────────────────────────────────────┤
│  OTHER COMPETITIONS [A-Z]                    │
│  🇦🇩 Andorra - Primera Divisió          1    │
│  🇦🇷 Argentina - Torneo Betano          1    │
│  🇦🇷 Argentina - Reserve League         1    │
│  🌏 Asia - AFC Champions League 2       6    │
│  🇦🇹 Austria - Wien                     1    │
│  🇦🇿 Azerbaijan - I Liqa                3    │
│  🇧🇴 Bolivia - Copa Pacena              2    │
│                                              │
│  [Click league to see fixtures]              │
└─────────────────────────────────────────────┘
```

### **Fixture Card with AI**

```
┌─────────────────────────────────────────────┐
│  Premier League                              │
│  ─────────────────────────────────────────  │
│  20:00  Manchester United  [🤖 52%]          │
│         Newcastle United   [🤖 20%]          │
│         Draw: 28%                            │
│                                              │
│  🌟 Golden Bet: Home Win (High Confidence)   │
│  💎 Value: Over 2.5 Goals (68%)              │
└─────────────────────────────────────────────┘
```

---

## 📊 API Endpoints for Frontend

### **Get Today's Fixtures**
```
GET /fixtures_database/today_fixtures.json
```

### **Get Fixtures by Date**
```
GET /fixtures_database/fixtures_database.json
→ Filter by date in frontend
```

### **Get AI Predictions**
```
GET /ml_outputs/ai_predictions.json
```

### **Get Golden Bets**
```
GET /ml_outputs/golden_bets.json
```

### **Get Value Bets**
```
GET /ml_outputs/value_bets.json
```

### **Get Daily Betbuilder**
```
GET /ml_outputs/betbuilder.json
```

---

## 🔧 Manual Operations

### **Update Fixtures Now**
```bash
# Trigger workflow manually
Go to: Actions → Update Fixture Database → Run workflow
```

### **Run AI Evaluation Now**
```bash
# Trigger workflow manually
Go to: Actions → Daily AI Evaluation → Run workflow
```

### **Train Models**
```bash
# Trigger workflow manually
Go to: Actions → Train ML Models → Run workflow
```

---

## 📈 Statistics

After each fixture database update, you'll see:

```json
{
  "last_updated": "2025-11-27T10:00:00Z",
  "total_fixtures": 1247,
  "total_countries": 87,
  "total_leagues": 312,
  "date_range": {
    "start": "2025-11-24",
    "end": "2025-12-04"
  },
  "fixtures_by_date": {
    "2025-11-24": 156,
    "2025-11-25": 189,
    "2025-11-26": 203,
    "2025-11-27": 247,  // Today
    "2025-11-28": 178,
    "2025-11-29": 134,
    "2025-11-30": 140
  }
}
```

---

## ✅ Verification

### **Check Fixture Database**
```bash
cat shared/fixtures_database/database_summary.json
```

### **Check Today's Fixtures**
```bash
cat shared/fixtures_database/today_fixtures.json | head -100
```

### **Check AI Predictions**
```bash
cat shared/ml_outputs/ai_predictions.json | head -100
```

### **Check Golden Bets**
```bash
cat shared/ml_outputs/golden_bets.json
```

---

## 🎉 What You Get

1. ✅ **Complete fixture database** - ALL leagues, ALL countries
2. ✅ **Past results** - Last 3 days with scores
3. ✅ **Live updates** - Every 2 hours (like FlashScore)
4. ✅ **Upcoming fixtures** - Next 7 days
5. ✅ **AI predictions** - Daily evaluation at 8am
6. ✅ **Golden bets** - High-confidence picks
7. ✅ **Value bets** - Positive EV opportunities
8. ✅ **Daily betbuilder** - Premium combo bets
9. ✅ **Auto-push to frontend** - Seamless integration
10. ✅ **FlashScore-style organization** - Country → League → Fixtures

---

## 🚀 Next Steps

1. **Trigger initial fixture fetch:**
   - Go to Actions → Update Fixture Database → Run workflow
   - Wait 5-10 minutes for ALL fixtures to be fetched

2. **Verify database created:**
   - Check `shared/fixtures_database/` directory
   - Review `database_summary.json`

3. **Run AI evaluation:**
   - Go to Actions → Daily AI Evaluation → Run workflow
   - Wait 2-3 minutes for predictions

4. **Build frontend UI:**
   - Use FlashScore-style layout
   - Display fixtures grouped by country/league
   - Show AI predictions as badges/overlays
   - Highlight golden bets and value bets

5. **Monitor automation:**
   - Fixtures update every 2 hours automatically
   - AI evaluation runs daily at 8am Sofia time
   - Models retrain weekly on Sundays

---

**🎯 Your system is now a complete FlashScore clone with AI predictions!**
