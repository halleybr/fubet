import pandas as pd

path = r'C:\Users\Danny\football-betting-ai-system\betopia_v2\raw\fixtures\fixtures_index.csv'

df = pd.read_csv(path)

print('COLUMNS FOUND:')
print(df.columns.tolist())

print('\nFIRST 5 ROWS:')
print(df.head())
