import json

seeds = [0, 42, 100, 2026, 9999]
total = 0
for s in seeds:
    with open(f"log_seed_{s}.jsonl", encoding="utf-8") as f:
        for idx, line in enumerate(f):
            t = json.loads(line)
            if t.get("feasible") and not t.get("deal"):
                total += 1
                tr = t.get("transcript", [])
                print(f"\n==========================================")
                print(f"Seed {s} Neg #{idx} ID={t.get('id')}: buyer={t.get('buyer')}, ended={t.get('ended')}, rounds={t.get('rounds')}")
                # Print last 3 turns
                for turn in tr[-3:]:
                    print(f"  [{turn.get('from')} r{turn.get('round')} {turn.get('type')}]: {turn.get('text')}")
                    if turn.get('items'):
                        print(f"      items: {turn.get('items')}")

print(f"\nTOTAL MISSED FEASIBLE DEALS: {total}")
