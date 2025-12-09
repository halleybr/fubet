from fastapi import FastAPI
import joblib
import pandas as pd
import numpy as np
from pathlib import Path

app = FastAPI()

BASE = Path(__file__).resolve().parents[0]
MODELS = BASE.parents[0] / "football-betting-ai-system" / "footy_oracle_v2" / "models"

MODEL_OVER25 = joblib.load(MODELS / "over25_v27_anti_leak.pkl")
MODEL_BTTS = joblib.load(MODELS / "btts_v27_anti_leak.pkl")
MODEL_CORNERS = joblib.load(MODELS / "corners_over95_v27_anti_leak.pkl")
MODEL_CARDS = joblib.load(MODELS / "cards_over35_v27_anti_leak.pkl")

@app.get("/health")
def health():
    return {"status": "ok", "models_loaded": True}

@app.get("/predictions")
def predictions(date: str):
    return {"success": True, "date": date, "predictions": []}

@app.get("/golden-bets")
def golden_bets(date: str):
    return {"success": True, "date": date, "data": []}

@app.get("/value-bets")
def value_bets(date: str):
    return {"success": True, "date": date, "data": []}

@app.get("/bet-builder")
def bet_builder(date: str):
    return {"success": True, "data": None}
