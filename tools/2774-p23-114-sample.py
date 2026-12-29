#!/usr/bin/env python3
"""Draw a reproducible proportional sample, without consulting other labels."""
import collections
import csv
import pathlib
import random

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv'

def sample():
    with SOURCE.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    families = {r['Family'] for r in rows if r['depth'] == '1'}
    groups = collections.defaultdict(list)
    for row in rows:
        if row['Family'] in families and row['example_fr'].strip():
            groups[row['Family']].append(row)
    assert sum(map(len, groups.values())) == 1400
    assert len({r['PK'] for g in groups.values() for r in g}) == 1400
    total = sum(map(len, groups.values()))
    quotas = {name: 300 * len(group) // total for name, group in groups.items()}
    order = sorted(groups, key=lambda n: (-(300 * len(groups[n]) % total), n))
    for name in order[:300-sum(quotas.values())]:
        quotas[name] += 1
    rng = random.Random(42)
    chosen = []
    for name in sorted(groups):
        chosen.extend(rng.sample(sorted(groups[name], key=lambda r: int(r['PK'])), quotas[name]))
    assert len(chosen) == 300 and len({r['PK'] for r in chosen}) == 300
    return sorted(chosen, key=lambda r: int(r['PK']))

if __name__ == '__main__':
    import sys
    writer = csv.DictWriter(sys.stdout, fieldnames=['PK', 'text_fr', 'desc_fr', 'example_fr'], lineterminator='\n')
    writer.writeheader()
    writer.writerows({k: r[k] for k in writer.fieldnames} for r in sample())
