# Betopia – V2 Data & Training Pipeline

_Last updated: 16 Nov 2025_

This document describes how Betopia’s **V2 AI engine** builds data, trains models, and makes daily predictions for:

- Over 2.5 Goals
- BTTS
- Over 9.5 Corners
- Over 3.5 Cards

It is the “source of truth” so we can always rebuild the system even after machine restarts.

---

## 1. High-Level Architecture

There are **three main flows**:

1. **Historical Backfill Pipeline (V2 training data)**
   - Build `training_data_v2` with all features + labels from past matches.
   - Train 4 models (one per bet type) and save them to disk.

2. **Daily Prediction Pipeline**
   - Every morning:
     - Fetch today’s fixtures
     - Build feature rows for each fixture
     - Run all 4 models
     - Store probabilities for Goals / BTTS / Corners / Cards
     - Select Smart, Golden, and candidate Value Bets

3. **Explanation & Odds Refresh**
   - Use model outputs + stats to generate AI reasoning (via LLM).
   - Refresh odds a few times per day to update Value Bets.

---

## 2. Data Sources

We assume:

- **API-Football** (core football data)
  - Fixtures (past + upcoming)
  - Match statistics (shots, corners, cards, etc.)
  - Match events (cards, goals, substitutions)
  - Teams, leagues, standings
  - Referee and lineups (when available)
  - Later: odds

- **Weather API** (e.g., OpenWeather)
  - Historical weather (approximate) for training
  - Forecasts for upcoming fixtures

---

## 3. V2 Training Dataset (Historical)

Target file: `data/training_data_v2.csv` (or `.parquet`)

**One row = one historical match**  
**Columns = features + labels.**

### 3.1 ID & Meta Columns

- `match_id`
- `date`
- `league_id`, `league_name`, `season`
- `home_team_id`, `home_team_name`
- `away_team_id`, `away_team_name`
- `referee_name`
- `stadium` (optional)

### 3.2 Raw Outcomes (for reference and labels)

- `fulltime_home_goals`
- `fulltime_away_goals`
- `total_corners`
- `total_yellow_cards`
- `total_red_cards`
- `total_cards_index`  
  (e.g. `yellow=1`, `second_yellow=1`, `red=1.5` → used for over/under line)

### 3.3 Labels (Bet Outcomes)

These are the targets for our models:

- `label_over25_goals` (0/1)
- `label_btts` (0/1)
- `label_over95_corners` (0/1)
- `label_over35_cards` (0/1)

---

## 4. Feature Groups (Inputs to Models)

All features must be computed using **information available before the match**.

### 4.1 Team Attacking & Defensive Form

Home team:

- `home_avg_goals_for_last5`
- `home_avg_goals_against_last5`
- `home_avg_xg_for_last5`
- `home_avg_xg_against_last5`
- `home_avg_shots_last5`
- `home_avg_shots_on_target_last5`
- `home_avg_shots_against_last5`
- `home_btts_rate_last10`
- `home_over25_rate_last10`

Away team:

- `away_avg_goals_for_last5`
- `away_avg_goals_against_last5`
- `away_avg_xg_for_last5`
- `away_avg_xg_against_last5`
- `away_avg_shots_last5`
- `away_avg_shots_on_target_last5`
- `away_avg_shots_against_last5`
- `away_btts_rate_last10`
- `away_over25_rate_last10`

### 4.2 Corners Profile

Home:

- `home_avg_corners_for_last5`
- `home_avg_corners_against_last5`
- `home_corners_over95_rate_last10`
- `home_avg_crosses_last5` (if available)
- `home_avg_shots_blocked_last5`

Away:

- `away_avg_corners_for_last5`
- `away_avg_corners_against_last5`
- `away_corners_over95_rate_last10`
- `away_avg_crosses_last5`
- `away_avg_shots_blocked_last5`

### 4.3 Cards & Discipline Profile

Home:

- `home_avg_yellow_cards_last5`
- `home_avg_red_cards_last5`
- `home_avg_fouls_committed_last5`
- `home_avg_fouls_suffered_last5`
- `home_cards_over35_rate_last10`

Away:

- `away_avg_yellow_cards_last5`
- `away_avg_red_cards_last5`
- `away_avg_fouls_committed_last5`
- `away_avg_fouls_suffered_last5`
- `away_cards_over35_rate_last10`

### 4.4 League & Environment Context

- `league_avg_goals`
- `league_avg_corners`
- `league_avg_cards`
- `league_btts_rate`
- `league_over25_rate`

### 4.5 Referee Features

Stats aggregated across that referee’s historical matches:

- `ref_avg_cards_per_match`
- `ref_avg_yellows_per_match`
- `ref_avg_reds_per_match`
- `ref_league_avg_cards_diff` (ref vs league mean)
- `ref_match_count`
- Optionally: `ref_cards_home_bias`

### 4.6 Weather Features

At kickoff:

- `weather_temp_c`
- `weather_rain_flag`
- `weather_rain_intensity`
- `weather_wind_speed`
- `weather_wind_strong_flag`
- `weather_humidity`

### 4.7 Team Style & Intensity

Home:

- `home_pressing_index`
- `home_attacking_index`
- `home_defensive_stability_index`
- `home_direct_play_index`

Away:

- `away_pressing_index`
- `away_attacking_index`
- `away_defensive_stability_index`
- `away_direct_play_index`

### 4.8 Form, Momentum, Fixture Importance, Fatigue

- `home_points_last5`
- `away_points_last5`
- `home_win_rate_last10`
- `away_win_rate_last10`
- `home_unbeaten_streak_length`
- `away_unbeaten_streak_length`
- `home_days_since_last_match`
- `away_days_since_last_match`
- `home_matches_last14_days`
- `away_matches_last14_days`
- `fixture_importance_index` (0–2 for now)
- `is_derby`
- `is_cup_tie`

---

## 5. Historical Data Pipeline – Script Plan

These are logical components. They can be one script each or combined where sensible.

1. **`fetch_historical_fixtures.py`**
   - Input: league(s), seasons, date range.
   - Output: `data/raw/fixtures_{league}_{season}.json`

2. **`fetch_match_stats.py`**
   - For each historical fixture:
     - Call API-Football stats endpoint.
   - Output: `data/raw/stats_{league}_{season}.json`

3. **`fetch_match_events.py`**
   - For each fixture:
     - Call API-Football events endpoint.
     - Extract cards, goals, important events.
   - Output: `data/raw/events_{league}_{season}.json`

4. **`build_referee_stats.py`**
   - Input: events + fixtures.
   - Aggregate per referee:
     - avg cards, reds, bias, etc.
   - Output: `data/derived/referee_stats.csv`

5. **`build_team_form_features.py`**
   - Input: fixtures + stats.
   - For each team and match:
     - Compute rolling form (last 5/10 games).
   - Output: `data/derived/team_form_features.csv`

6. **`fetch_weather_history.py`** (optional / approximate)
   - Input: fixture dates + stadium/city.
   - Output: `data/derived/weather_history.csv`

7. **`assemble_training_data_v2.py`**
   - Join:
     - fixtures
     - stats (corners, shots, cards)
     - events (cards, goals)
     - referee_stats
     - team_form_features
     - weather_history
   - Compute labels, raw outcomes, and all V2 features.
   - Output: `data/training_data_v2.csv`

8. **`train_models_v2.py`**
   - Load `training_data_v2.csv`
   - Train 4 separate models (Goals, BTTS, Corners, Cards) with calibration.
   - Save to: `models/smart_bets_models_v2.pkl`

---

## 6. Daily Prediction Pipeline (Production Use)

Daily job (e.g. 05:00 each morning):

1. Fetch today’s fixtures.
2. For each fixture:
   - Get rolling team form (same logic as in training).
   - Get league context.
   - Get referee assignment + referee_stats.
   - Get weather forecast at kickoff time.
   - Build a single feature row (same columns as `training_data_v2`, minus labels).
3. Load `smart_bets_models_v2.pkl`.
4. For each fixture:
   - Predict:
     - `prob_over25_goals`
     - `prob_btts`
     - `prob_over95_corners`
     - `prob_over35_cards`
5. Store these in a `daily_predictions` table with fixture IDs.
6. Select:
   - **Smart Bet** per fixture → highest probability of 4.
   - **Candidate Golden Bets** → any bet with probability ≥ 0.85.
   - **Later:** combine with odds to get Value Bets.

---

## 7. Value Bets & Odds Refresh (Later Phase)

1. Add job `fetch_match_odds.py`:
   - Fetch odds for the 4 markets for each fixture.

2. Use `daily_predictions` + odds to compute:
   - Bookmaker implied probability.
   - `edge = model_prob - implied_prob`.

3. Choose:
   - Top 3 positive edge bets per day as **Value Bets**.
   - Only if edge and base probability exceed chosen thresholds.

4. Regenerate Value Bet reasoning when odds refresh (e.g., 3–4 times/day).

---

## 8. Explanation Engine Integration (LLM)

For each:

- Smart Bet
- Golden Bet
- Value Bet
- User-requested bet type per fixture

We send the LLM a **small JSON payload** containing:

- Fixture info (teams, league, date)
- Market (`goals_over25`, `btts`, `corners_over95`, `cards_over35`)
- Model probability
- Key summarised stats (form, xG, shots, ref, weather)
- Value edge (for Value Bets)

The LLM returns:

- Human-readable explanation
- Key reasons
- Risks/ caveats

These explanations are **cached in the database** and served to users without extra AI calls.

---
