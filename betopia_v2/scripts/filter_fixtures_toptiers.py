import json
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parents[1] / "raw"
TODO_PATH = RAW_DIR / "fixtures_download_todo.json"
OUT_PATH = RAW_DIR / "fixtures_download_todo_toptiers.json"

# UK Tier 1–5
UK_TIERS = [
    "premier league",
    "championship",
    "league one",
    "league two",
    "national league"
]

UK_COUNTRIES = {"England", "Scotland", "Wales", "Northern Ireland"}

# Europe Tier 1 & Tier 2
EURO_T1_PATTERNS = [
    "la liga", "bundesliga", "serie a", "ligue 1", "eredivisie", "primeira liga",
    "super league", "superliga", "allsvenskan", "eliteserien", "ekstraklasa",
    "super lig", "pro league", "premiership", "premier division"
]

EURO_T2_PATTERNS = [
    "la liga 2", "segunda división", "2. bundesliga", "serie b", "ligue 2",
    "eerste divisie", "liga portugal 2", "superettan", "obos-ligaen",
    "challenge league", "i liga", "national league"
]

EURO_COUNTRIES = {
    "Spain", "Germany", "Italy", "France", "Netherlands", "Portugal",
    "Belgium", "Austria", "Switzerland", "Turkey", "Greece", "Sweden",
    "Norway", "Denmark", "Poland", "Croatia", "Czech Republic", "Czechia",
    "Romania", "Serbia", "Ireland", "Republic of Ireland", "Finland",
    "Ukraine", "Russia", "Bosnia and Herzegovina", "Slovenia", "Slovakia",
    "Bulgaria", "Hungary"
}

# World Tier 1 patterns
WORLD_T1_PATTERNS = [
    "mls", "liga mx", "liga 1", "j1 league", "k league 1", "a-league",
    "super league", "pro league", "serie a", "primera división", "primera division",
    "csl", "saudi pro league", "premier league"
]

# Cups
CUP_KEYWORDS = [
    "cup", "pokal", "copa", "taça", "beker", "trophy", "open cup", "emperor",
    "kings cup", "king's cup", "fa cup", "efl cup"
]

# Super Cups
SUPER_CUP_KEYWORDS = [
    "super cup", "supercopa", "supercoppa", "trophée des champions",
    "dfb-supercup", "uefa super cup"
]

# Exclusions
YOUTH_KEYWORDS = ["u21", "u20", "u19", "u18", "u17", "u23", "youth", "junior", "academy"]
WOMEN_KEYWORDS = ["women", "fem", "ladies"]
RESERVE_KEYWORDS = ["reserve", "reserves", "b team", "b-team", "ii"]
FUTSAL_KEYWORDS = ["futsal"]
FRIENDLY_KEYWORDS = ["friendly"]

def contains(name, patterns):
    n = name.lower()
    return any(p in n for p in patterns)

def is_uk_tier_1_5(country, league_name):
    return country in UK_COUNTRIES and contains(league_name, UK_TIERS)

def is_euro_tier_1_or_2(country, league_name):
    if country not in EURO_COUNTRIES:
        return False
    name = league_name.lower()
    return contains(name, EURO_T1_PATTERNS) or contains(name, EURO_T2_PATTERNS)

def is_world_tier_1(country, league_name):
    return contains(league_name, WORLD_T1_PATTERNS)

def is_top_cup(league_name):
    return contains(league_name, CUP_KEYWORDS)

def is_super_cup(league_name):
    return contains(league_name, SUPER_CUP_KEYWORDS)

def is_excluded(name):
    n = name.lower()
    return (
        contains(n, YOUTH_KEYWORDS)
        or contains(n, WOMEN_KEYWORDS)
        or contains(n, RESERVE_KEYWORDS)
        or contains(n, FUTSAL_KEYWORDS)
        or contains(n, FRIENDLY_KEYWORDS)
    )

def keep(item):
    name = (item.get("league_name") or "").lower()
    country = (item.get("country") or "").strip()

    if not name or not country:
        return False

    if is_excluded(name):
        return False

    if is_uk_tier_1_5(country, name):
        return True

    if is_euro_tier_1_or_2(country, name):
        return True

    if is_world_tier_1(country, name):
        return True

    if is_top_cup(name):
        return True

    if is_super_cup(name):
        return True

    return False

def main():
    with open(TODO_PATH, "r", encoding="utf8") as f:
        items = json.load(f)

    kept = [i for i in items if keep(i)]

    with open(OUT_PATH, "w", encoding="utf8") as f:
        json.dump(kept, f, indent=2, ensure_ascii=False)

    print(f"Original items: {len(items)}")
    print(f"Kept: {len(kept)}")
    print(f"Saved → {OUT_PATH}")

if __name__ == "__main__":
    main()
