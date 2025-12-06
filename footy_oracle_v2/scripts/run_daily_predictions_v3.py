import json
import math
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import load as joblib_load


# ============================================================
# PATHS & CONSTANTS
# ============================================================

SCRIPTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPTS_DIR.parent.parent

ML_ROOT = PROJECT_ROOT / "footy_oracle_v2"
BETOPIA_ROOT = PROJECT_ROOT / "betopia_v2"

MODELS_DIR = ML_ROOT / "models"
FEATURES_CONFIG = BETOPIA_ROOT / "models" / "features_used_v26_strict.json"

PRED_FEATURES_CSV = BETOPIA_ROOT / "derived" / "prediction" / "todays_features_v27.csv"

APP_OUTPUT_DIR = Path(r"C:\Users\Danny\Documents\GitHub\footy-oracle-v2\shared\ml_outputs")
APP_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

PREDICTIONS_JSON = APP_OUTPUT_DIR / "predictions.json"
GOLDEN_BETS_JSON = APP_OUTPUT_DIR / "golden_bets.json"
VALUE_BETS_JSON = APP_OUTPUT_DIR / "value_bets.json"
BETBUILDER_JSON = APP_OUTPUT_DIR / "betbuilder.json"

RUN_DATE = datetime.utcnow().date().isoformat()

MARKETS = ["over25", "btts", "corners_over95", "cards_over35"]

MODEL_FILES = {
    "over25": "over25_v27_anti_leak.pkl",
    "btts": "btts_v27_anti_leak.pkl",
    "corners_over95": "corners_over95_v27_anti_leak.pkl",
    "cards_over35": "cards_over35_v27_anti_leak.pkl",
}

# GOLDEN BET RULES
GOLDEN_STRONG_MIN = 0.80
GOLDEN_RELAXED_MIN = 0.75
DIVERSITY_EPS = 0.03

# VALUE BET RULES
VALUE_MIN_EDGE = 0.40
MAX_VALUE_BETS = 3

# BETBUILDER
BETBUILDER_COMPONENT_MIN = 0.75
BETBUILDER_MIN_COMBINED_PROB = 0.40


# ============================================================
# HELPERS
# ============================================================

def load_feature_list(path: Path) -> list:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "features" in data:
        return data["features"]
    if isinstance(data, list):
        return data
    raise ValueError("Invalid features file format.")


def load_models() -> dict:
    """
    FIXED MODEL LOADER:
    Your .pkl files contain a dict { 'model': <xgb> }
    This extracts the correct subkey.
    """
    models = {}
    for key, filename in MODEL_FILES.items():
        model_path = MODELS_DIR / filename
        loaded = joblib_load(model_path)

        if isinstance(loaded, dict):
            models[key] = loaded["model"]
        else:
            models[key] = loaded

    return models


def safe_prob(model, X: pd.DataFrame) -> np.ndarray:
    """ Calls predict_proba safely """
    if X.empty:
        return np.array([])
    proba = model.predict_proba(X)
    return proba[:, 1]


def compute_golden_per_match(df: pd.DataFrame) -> pd.DataFrame:
    probs_cols = [
        "prob_over25",
        "prob_btts",
        "prob_corners_over95",
        "prob_cards_over35",
    ]
    probs_matrix = df[probs_cols].to_numpy()
    idx_max = np.argmax(probs_matrix, axis=1)
    market_names = np.array(["over25", "btts", "corners_over95", "cards_over35"])

    df["golden_market"] = market_names[idx_max]
    df["golden_prob"] = probs_matrix[np.arange(len(df)), idx_max]
    return df


def pick_top3_golden_with_diversity(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df

    strong = df[df["golden_prob"] >= GOLDEN_STRONG_MIN].copy()
    if len(strong) < 3:
        strong = df[df["golden_prob"] >= GOLDEN_RELAXED_MIN].copy()
    if strong.empty:
        strong = df.copy()

    strong = strong.sort_values("golden_prob", ascending=False).reset_index(drop=True)

    selected_rows = []
    used_markets = set()

    for idx, row in strong.iterrows():
        if len(selected_rows) == 0:
            selected_rows.append(row)
            used_markets.add(row["golden_market"])
            continue

        if len(selected_rows) >= 3:
            break

        current_market = row["golden_market"]
        current_prob = row["golden_prob"]

        if current_market in used_markets:
            alt_found = False
            for j in range(idx + 1, len(strong)):
                alt = strong.iloc[j]
                if alt["golden_market"] not in used_markets:
                    if abs(alt["golden_prob"] - current_prob) <= DIVERSITY_EPS:
                        selected_rows.append(alt)
                        used_markets.add(alt["golden_market"])
                        alt_found = True
                        break
            if alt_found:
                continue

            selected_rows.append(row)
            used_markets.add(current_market)
        else:
            selected_rows.append(row)
            used_markets.add(current_market)

    return pd.DataFrame(selected_rows)


def build_value_bets(df: pd.DataFrame) -> list:
    required = {
        "over25": "odds_over25",
        "btts": "odds_btts",
        "corners_over95": "odds_corners_over95",
        "cards_over35": "odds_cards_over35",
    }

    missing = [col for col in required.values() if col not in df.columns]
    if missing:
        return []

    candidates = []

    for _, row in df.iterrows():
        base = {
            "match_id": row["match_id"],
            "league": row["league"],
            "country": row["country"],
            "kickoff": row["kickoff"],
            "home_team": row["home_team"],
            "away_team": row["away_team"],
        }

        for market, odds_col in required.items():
            prob = float(row.get(f"prob_{market}", 0))
            odds = float(row.get(odds_col, 0))
            if odds <= 0:
                continue

            implied = 1.0 / odds
            value_score = prob - implied

            if value_score >= VALUE_MIN_EDGE:
                candidates.append({
                    **base,
                    "market": market,
                    "model_probability": prob,
                    "bookmaker_odds": odds,
                    "implied_probability": implied,
                    "value_score": value_score,
                    "run_date": RUN_DATE,
                })

    candidates.sort(key=lambda x: x["value_score"], reverse=True)
    return candidates[:MAX_VALUE_BETS]


def build_betbuilder_of_the_day(df: pd.DataFrame) -> dict | None:
    best = None

    for _, row in df.iterrows():
        probs = []
        markets = []
        for m in MARKETS:
            p = row.get(f"prob_{m}")
            if pd.isna(p):
                continue
            if p >= BETBUILDER_COMPONENT_MIN:
                probs.append(float(p))
                markets.append(m)

        if len(probs) < 2:
            continue

        combined_prob = float(np.prod(probs))
        if combined_prob < BETBUILDER_MIN_COMBINED_PROB:
            continue

        fair_odds = 1.0 / combined_prob

        bb_odds = row.get("betbuilder_odds")
        if pd.isna(bb_odds):
            bb_odds = None

        candidate = {
            "match_id": row["match_id"],
            "league": row["league"],
            "country": row["country"],
            "kickoff": row["kickoff"],
            "home_team": row["home_team"],
            "away_team": row["away_team"],
            "markets": [{"market": m, "prob": float(row[f"prob_{m}"])} for m in markets],
            "combined_prob": combined_prob,
            "fair_odds": fair_odds,
            "bookmaker_odds": bb_odds,
            "run_date": RUN_DATE
        }

        if best is None or candidate["combined_prob"] > best["combined_prob"]:
            best = candidate

    return best


def to_json_records(df: pd.DataFrame) -> list:
    out = []
    for _, row in df.iterrows():
        rec = {k: (float(v) if isinstance(v, (float, np.floating)) else v) for k, v in row.items()}
        out.append(rec)
    return out


# ============================================================
# MAIN FUNCTION
# ============================================================

def main():
    print(f"=== Footy Oracle V3 — 08:00 Daily Predictions ===")
    print(f"Reading features from: {PRED_FEATURES_CSV}")

    if not PRED_FEATURES_CSV.exists():
        raise FileNotFoundError(f"Missing features CSV: {PRED_FEATURES_CSV}")

    features = load_feature_list(FEATURES_CONFIG)
    models = load_models()

    df_in = pd.read_csv(PRED_FEATURES_CSV)

    # META COLUMNS
    meta_cols = ["match_id", "league", "country", "kickoff", "home_team", "away_team"]
    out = df_in[meta_cols].copy()

    # BUILD X MATRIX
    X = df_in[features].copy()

    # CRITICAL FIX: FORCE ALL COLUMNS TO FLOAT
    for col in X.columns:
        X[col] = pd.to_numeric(X[col], errors="coerce")

    # RUN MODELS
    for m in MARKETS:
        out[f"prob_{m}"] = safe_prob(models[m], X)

    # GOLDEN BETS
    out = compute_golden_per_match(out)
    out["golden_explanation"] = ""

    # SAVE predictions.json
    PREDICTIONS_JSON.write_text(json.dumps(to_json_records(out), indent=2), encoding="utf-8")

    # TOP 3 GOLDEN BETS
    top3 = pick_top3_golden_with_diversity(out)
    GOLDEN_BETS_JSON.write_text(json.dumps(to_json_records(top3), indent=2), encoding="utf-8")

    # VALUE BETS
    valuebets = build_value_bets(out)
    VALUE_BETS_JSON.write_text(json.dumps(valuebets, indent=2), encoding="utf-8")

    # BETBUILDER
    bb = build_betbuilder_of_the_day(out)
    if bb is None:
        BETBUILDER_JSON.write_text("null", encoding="utf-8")
    else:
        BETBUILDER_JSON.write_text(json.dumps(bb, indent=2), encoding="utf-8")

    print("=== Done. ===")


if __name__ == "__main__":
    main()
