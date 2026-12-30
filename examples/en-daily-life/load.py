import json,glob
from collections import Counter,defaultdict
P={p['idx']:p for p in map(json.loads,open('personas/en-daily-life.jsonl'))}
D=[json.loads(l) for f in sorted(glob.glob('diary/batch*.jsonl')) for l in open(f) if l.strip()]
