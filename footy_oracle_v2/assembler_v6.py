import pandas as pd
import json
from pathlib import Path

MASTER = Path("C:/Users/Danny/FootballData/master_data")

FIXTURES = MASTER / "fixtures" / "fixtures_index.csv"
CARDS = MASTER / "cards" / "cards_dataset.csv"
CORNERS = MASTER / "corners" / "corners_dataset.csv"
STATS_DIR = MASTER / "match_stats_full"

OUTPUT = MASTER / "training_datasets" / "global_training_dataset_v26_fixed.csv"

def load_stats(match_id: str):
    stats_path = STATS_DIR / f"{match_id}.json"
    if not stats_path.exists():
        return {}
    try:
        data = json.loads(stats_path.read_text())
        if not data.get("response"):
            return {}
        stats = {}
        for team_data in data["response"]:
            team_name = team_data["team"]["name"]
            for s in team_data["statistics"]:
                key = s["type"].replace(" ", "_").lower()
                val = s.get("value")
                stats[f"{team_name}_{key}"] = val
        return stats
    except:
        return {}

def main():
    print("Loading fixtures...")
    df = pd.read_csv(FIXTURES)

    print("Merging cards + corners...")
    if CARDS.exists():
        df = df.merge(pd.read_csv(CARDS), on=["fixture_id"], how="left")
    if CORNERS.exists():
        df = df.merge(pd.read_csv(CORNERS), on=["fixture_id"], how="left")

    print("Attaching match stats...")
    all_stats = []
    for _, row in df.iterrows():
        match_id = str(row["fixture_id"])
        s = load_stats(match_id)
        all_stats.append(s)

    stats_df = pd.DataFrame(all_stats)
    print("Stats columns:", len(stats_df.columns))

    full = pd.concat([df, stats_df], axis=1)
    print("Final rows:", len(full))

    print("Saving dataset:", OUTPUT)
    full.to_csv(OUTPUT, index=False)

if __name__ == "__main__":
    main()
