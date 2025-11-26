import pandas as pd

fixtures_path = r'C:\Users\Danny\football-betting-ai-system\betopia_v2\raw\fixtures\fixtures_index.csv'
downloaded_path = r'C:\Users\Danny\football-betting-ai-system\THE_FOOTY_ORACLE_v2\raw\downloaded_stats_ids_clean.txt'
output_missing = r'C:\Users\Danny\football-betting-ai-system\THE_FOOTY_ORACLE_v2\raw\missing_stats_ids.txt'

print('Loading fixtures…')
df = pd.read_csv(fixtures_path)
all_ids = set(df['match_id'].astype(str))

print('Loading downloaded stats…')
with open(downloaded_path, encoding='utf-8') as f:
    downloaded = set(line.strip() for line in f)

missing = sorted(all_ids - downloaded)

print(f'Fixtures total: {len(all_ids)}')
print(f'Stats downloaded: {len(downloaded)}')
print(f'Missing stats: {len(missing)}')

print('Writing missing stats list…')
with open(output_missing, 'w', encoding='utf-8') as f:
    for m in missing:
        f.write(m + '\\n')

print('Done. Missing stats saved to:')
print(output_missing)
