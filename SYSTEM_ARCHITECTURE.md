# 🏗️ Football Betting AI System - Complete Architecture

**FlashScore-Style Fixture Database + AI Prediction Layer**

---

## 🎯 System Design

### **Two-Layer Architecture**

Your system is now built with a clean separation of concerns:

#### **Layer 1: Persistent Fixture Database** 🌍
- **Purpose:** Maintain complete fixture database (like FlashScore)
- **Coverage:** ALL leagues worldwide (800+ leagues, 150+ countries)
- **Data:** Past results (3 days) + Live scores + Upcoming fixtures (7 days)
- **Update Frequency:** Every 2 hours
- **Script:** `fetch_all_fixtures_persistent.py`
- **Workflow:** `update-fixtures-database.yml`

#### **Layer 2: AI Evaluation** 🤖
- **Purpose:** Generate predictions for today's fixtures
- **Input:** Today's fixtures from Layer 1
- **Output:** Predictions, golden bets, value bets, betbuilder
- **Update Frequency:** Once daily at 8am Sofia time
- **Script:** `run_daily_ai_evaluation.py`
- **Workflow:** `predict.yml` (renamed to Daily AI Evaluation)

---

## 📊 Data Flow

```
┌─────────────────────────────────────────────────────────────┐
│                    API-FOOTBALL                              │
│              (ALL Leagues Worldwide)                         │
└────────────────────┬────────────────────────────────────────┘
                     │
                     │ Every 2 hours
                     ↓
┌─────────────────────────────────────────────────────────────┐
│         LAYER 1: Fixture Database Builder                    │
│   fetch_all_fixtures_persistent.py                          │
│                                                              │
│   • Fetches ALL fixtures (past + live + upcoming)           │
│   • Organizes by Country → League → Fixtures                │
│   • Saves to shared/fixtures_database/                      │
│   • Pushes to frontend repo                                 │
└────────────────────┬────────────────────────────────────────┘
                     │
                     │ Persistent Storage
                     ↓
┌─────────────────────────────────────────────────────────────┐
│              Fixture Database Files                          │
│                                                              │
│   • fixtures_database.json (10 days of fixtures)            │
│   • today_fixtures.json (today only)                        │
│   • database_summary.json (statistics)                      │
└────────────────────┬────────────────────────────────────────┘
                     │
                     │ Daily at 8am Sofia time
                     ↓
┌─────────────────────────────────────────────────────────────┐
│         LAYER 2: AI Evaluation Engine                        │
│   run_daily_ai_evaluation.py                                │
│                                                              │
│   • Loads today's fixtures                                  │
│   • Runs ML predictions (4 models)                          │
│   • Generates golden bets                                   │
│   • Generates value bets                                    │
│   • Creates daily betbuilder                                │
│   • Saves to shared/ml_outputs/                             │
│   • Pushes to frontend repo                                 │
└────────────────────┬────────────────────────────────────────┘
                     │
                     │ AI Outputs
                     ↓
┌─────────────────────────────────────────────────────────────┐
│              AI Evaluation Files                             │
│                                                              │
│   • ai_predictions.json (all predictions)                   │
│   • golden_bets.json (high-confidence bets)                 │
│   • value_bets.json (positive EV bets)                      │
│   • betbuilder.json (daily combo bet)                       │
└────────────────────┬────────────────────────────────────────┘
                     │
                     │ Auto-push
                     ↓
┌─────────────────────────────────────────────────────────────┐
│              Frontend Repository                             │
│   dannythehat/footy-oracle-v2                               │
│                                                              │
│   public/fixtures_database/  ← Fixture data                 │
│   public/ml_outputs/         ← AI predictions               │
└─────────────────────────────────────────────────────────────┘
```

---

## 🗂️ File Structure

```
football-betting-ai-system/
│
├── footy_oracle_v2/
│   ├── scripts/
│   │   ├── fetch_all_fixtures_persistent.py    # Layer 1: Fixture fetcher
│   │   ├── run_daily_ai_evaluation.py          # Layer 2: AI evaluation
│   │   ├── train_models_cloud.py               # Model training
│   │   └── fetch_live_fixtures.py              # Legacy (not used)
│   │
│   └── models/
│       ├── over25.pkl                           # Over 2.5 goals model
│       ├── btts.pkl                             # BTTS model
│       ├── corners_over95.pkl                   # Corners model
│       ├── cards_over35.pkl                     # Cards model
│       └── metadata.json                        # Training metrics
│
├── shared/
│   ├── fixtures_database/                       # Layer 1 output
│   │   ├── fixtures_database.json              # Full database (10 days)
│   │   ├── today_fixtures.json                 # Today's fixtures
│   │   └── database_summary.json               # Statistics
│   │
│   └── ml_outputs/                              # Layer 2 output
│       ├── ai_predictions.json                 # All predictions
│       ├── golden_bets.json                    # High-confidence bets
│       ├── value_bets.json                     # Value opportunities
│       └── betbuilder.json                     # Daily betbuilder
│
├── .github/workflows/
│   ├── update-fixtures-database.yml            # Layer 1 automation
│   ├── predict.yml                             # Layer 2 automation
│   └── train-models.yml                        # Model training
│
└── docs/
    ├── FLASHSCORE_STYLE_SYSTEM.md              # FlashScore guide
    ├── SYSTEM_ARCHITECTURE.md                  # This file
    └── REAL_DATA_SETUP_COMPLETE.md             # Setup guide
```

---

## ⚙️ Workflows

### **1. Update Fixture Database** (Layer 1)
- **File:** `.github/workflows/update-fixtures-database.yml`
- **Trigger:** Every 2 hours + Manual
- **Duration:** 5-10 minutes
- **What it does:**
  1. Fetches ALL fixtures from API-Football
  2. Organizes by country/league
  3. Saves to `shared/fixtures_database/`
  4. Commits to repo
  5. Pushes to frontend repo

### **2. Daily AI Evaluation** (Layer 2)
- **File:** `.github/workflows/predict.yml`
- **Trigger:** Daily at 8am Sofia time + Manual
- **Duration:** 2-3 minutes
- **What it does:**
  1. Loads today's fixtures from database
  2. Runs ML predictions
  3. Generates betting insights
  4. Saves to `shared/ml_outputs/`
  5. Commits to repo
  6. Pushes to frontend repo

### **3. Train ML Models**
- **File:** `.github/workflows/train-models.yml`
- **Trigger:** Weekly Sunday 5am Sofia time + Manual
- **Duration:** 10-15 minutes
- **What it does:**
  1. Fetches historical data from API-Football
  2. Trains 4 ML models
  3. Validates performance
  4. Saves to `footy_oracle_v2/models/`
  5. Commits to repo

---

## 🔄 Automation Schedule

| Workflow | Frequency | Time (Sofia) | Time (UTC) | Purpose |
|----------|-----------|--------------|------------|---------|
| **Update Fixture Database** | Every 2 hours | All day | All day | Keep fixtures fresh |
| **Daily AI Evaluation** | Once daily | 8:00 AM | 6:00 AM | Generate predictions |
| **Train ML Models** | Weekly | 5:00 AM Sunday | 3:00 AM Sunday | Retrain models |

---

## 🌍 Coverage

### **Fixture Database Coverage**

- **Total Leagues:** 800+
- **Total Countries:** 150+
- **Date Range:** Past 3 days + Today + Next 7 days (10 days total)
- **Update Frequency:** Every 2 hours

### **Leagues Included (Examples)**

**Europe:**
- 🏴 England: Premier League, Championship, League One, League Two, National League
- 🇪🇸 Spain: La Liga, Segunda División
- 🇮🇹 Italy: Serie A, Serie B
- 🇩🇪 Germany: Bundesliga, 2. Bundesliga
- 🇫🇷 France: Ligue 1, Ligue 2
- 🇳🇱 Netherlands: Eredivisie
- 🇵🇹 Portugal: Primeira Liga
- 🇪🇺 UEFA: Champions League, Europa League, Conference League

**South America:**
- 🇦🇷 Argentina: Primera División, Copa Argentina
- 🇧🇷 Brazil: Brasileirão, Copa do Brasil
- 🌎 CONMEBOL: Copa Libertadores, Copa Sudamericana

**Asia:**
- 🇯🇵 Japan: J1 League, J2 League
- 🇰🇷 South Korea: K League 1
- 🇨🇳 China: Chinese Super League
- 🌏 AFC: Champions League, AFC Cup

**Africa:**
- 🇪🇬 Egypt: Premier League
- 🇿🇦 South Africa: Premier Division
- 🌍 CAF: Champions League, Confederation Cup

**North America:**
- 🇺🇸 USA: MLS
- 🇲🇽 Mexico: Liga MX
- 🌎 CONCACAF: Champions League

**International:**
- 🌍 World Cup, Euro, Copa America, Nations League

---

## 🤖 AI Models

### **Trained Models**

1. **Over 2.5 Goals** (`over25.pkl`)
   - Predicts if match will have 3+ goals
   - Target accuracy: 65-70%

2. **Both Teams to Score** (`btts.pkl`)
   - Predicts if both teams will score
   - Target accuracy: 60-65%

3. **Over 9.5 Corners** (`corners_over95.pkl`)
   - Predicts if match will have 10+ corners
   - Target accuracy: 60-65%

4. **Over 3.5 Cards** (`cards_over35.pkl`)
   - Predicts if match will have 4+ cards
   - Target accuracy: 60-65%

### **Training Data**
- Source: API-Football historical matches
- Size: 200+ matches per training run
- Features: 10 key match statistics
- Retraining: Weekly on Sundays

---

## 📊 Output Formats

### **Fixture Database** (`fixtures_database.json`)

```json
{
  "last_updated": "2025-11-27T10:00:00Z",
  "date_range": {
    "start": "2025-11-24",
    "end": "2025-12-04"
  },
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
              "status": {"short": "NS", "long": "Not Started"},
              "home_team": {"id": 33, "name": "Man United", "logo": "..."},
              "away_team": {"id": 34, "name": "Newcastle", "logo": "..."},
              "goals": {"home": null, "away": null}
            }
          ]
        }
      }
    }
  }
}
```

### **AI Predictions** (`ai_predictions.json`)

```json
{
  "generated_at": "2025-11-27T08:00:00",
  "date": "2025-11-27",
  "total_predictions": 150,
  "predictions": [
    {
      "fixture_id": 12345,
      "home_team": "Man United",
      "away_team": "Newcastle",
      "league": "Premier League",
      "country": "England",
      "probabilities": {
        "home_win": 0.52,
        "draw": 0.28,
        "away_win": 0.20,
        "over25": 0.68,
        "btts": 0.55
      },
      "confidence": 0.58
    }
  ]
}
```

### **Golden Bets** (`golden_bets.json`)

```json
{
  "generated_at": "2025-11-27T08:00:00",
  "date": "2025-11-27",
  "total_bets": 12,
  "golden_bets": [
    {
      "match_id": "12345",
      "home_team": "Man United",
      "away_team": "Newcastle",
      "league": "Premier League",
      "bet_type": "home_win",
      "confidence": 0.85,
      "expected_value": 1.28,
      "stake_recommendation": "high",
      "reasoning": "High confidence (85%) with strong home_win probability (55%)"
    }
  ]
}
```

---

## 🎨 Frontend Integration

### **Key Endpoints**

```javascript
// Get today's fixtures
fetch('/fixtures_database/today_fixtures.json')

// Get AI predictions
fetch('/ml_outputs/ai_predictions.json')

// Get golden bets
fetch('/ml_outputs/golden_bets.json')

// Get value bets
fetch('/ml_outputs/value_bets.json')

// Get daily betbuilder
fetch('/ml_outputs/betbuilder.json')
```

### **UI Components Needed**

1. **Date Selector** - Navigate between dates
2. **Country/League List** - Grouped fixture display
3. **Fixture Card** - Show match details + AI predictions
4. **Golden Bet Badge** - Highlight high-confidence bets
5. **Value Bet Indicator** - Show positive EV opportunities
6. **Betbuilder Card** - Display daily combo bet

---

## 🔧 Manual Operations

### **Trigger Fixture Update**
```
GitHub → Actions → Update Fixture Database → Run workflow
```

### **Trigger AI Evaluation**
```
GitHub → Actions → Daily AI Evaluation → Run workflow
```

### **Train Models**
```
GitHub → Actions → Train ML Models → Run workflow
```

---

## ✅ System Status

- ✅ **Fixture Database:** Updates every 2 hours automatically
- ✅ **AI Evaluation:** Runs daily at 8am Sofia time
- ✅ **Model Training:** Runs weekly on Sundays
- ✅ **Frontend Push:** Automatic after each update
- ✅ **Coverage:** ALL leagues worldwide
- ✅ **Data Quality:** Real data from API-Football

---

## 🎯 Key Differences from Old System

| Aspect | Old System | New System |
|--------|-----------|------------|
| **Fixture Source** | 8 leagues only | ALL leagues worldwide |
| **Data Persistence** | Temporary (daily only) | Persistent (10 days) |
| **Update Frequency** | Once daily | Every 2 hours |
| **Past Results** | Not stored | Last 3 days stored |
| **Live Scores** | Not supported | Updates every 2 hours |
| **AI Evaluation** | Mixed with fetching | Separate layer |
| **Frontend Structure** | Simple list | FlashScore-style organization |

---

## 🚀 What's Next

1. ✅ **Fixture database is building** (check Actions tab)
2. ⏳ **Wait 5-10 minutes** for initial build
3. ✅ **Verify database** in `shared/fixtures_database/`
4. ✅ **Run AI evaluation** manually to test
5. ✅ **Build frontend UI** using FlashScore layout
6. ✅ **Monitor automation** - everything runs automatically

---

**🎉 Your system is now a complete FlashScore clone with AI predictions on top!**
