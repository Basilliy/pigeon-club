import re, json, sys
src = open('/home/claude/pigeon-club/docs/02-plan.md', encoding='utf-8').read()
blocks = re.findall(r"```json\n(.*?)```", src, flags=re.S)
print(len(blocks), [len(b) for b in blocks])
fa = [json.loads(l) for l in blocks[0].strip().splitlines()]
late = json.loads(blocks[1])
fa_expected = json.loads(blocks[2])
season = json.loads(blocks[3])
season_expected = json.loads(blocks[4])
json.dump({"fa": fa, "late": late, "fa_expected": fa_expected, "season": season, "season_expected": season_expected}, open('/tmp/critic/fixtures.json','w'), ensure_ascii=False, indent=1)
from collections import Counter
print("FA", len(fa), Counter(e['type'] for e in fa))
print("season races", len(season['races']), "timers", [(t['timer_id'], len(t['timeline'])) for t in season['timers']])
