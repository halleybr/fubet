import pandas as pd

df = pd.read_csv("betopia_v2/derived/training/global_training_dataset.csv")

print("Total rows:", len(df))
print()

print("Missing values:")
print(df[["goals_home","goals_away","corners_total","cards_total"]].isna().sum())
print()

print("Corners -1 count:", (df["corners_total"] < 0).sum())
print("Cards -1 count:", (df["cards_total"] < 0).sum())
print()

print(df[["goals_home","goals_away","corners_total","cards_total"]].describe())
