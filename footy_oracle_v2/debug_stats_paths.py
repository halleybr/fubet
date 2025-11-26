import os
from pathlib import Path

BASE = Path('C:/Users/Danny/football-betting-ai-system/footy_oracle_v2')
STATS = BASE / 'raw' / 'stats'

print('Checking first 200 stat paths...')

count = 0
for root, dirs, files in os.walk(STATS):
    for file in files:
        if 'stats' in file:
            if count < 200:
                print(file)
            count += 1

print(f'FOUND TOTAL STATS FILES: {count}')
