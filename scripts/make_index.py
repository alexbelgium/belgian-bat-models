"""Step 1. Match your downloaded files with data/recordings.csv and write the list used by the other scripts.

  python make_index.py --model b10    --audio /path/to/audio --out work/b10/index.csv
  python make_index.py --model bsg_v2 --audio /path/to/audio --out work/bsg/index.csv [--extra my_recordings.csv]

Files are recognised by their SHA-256 checksum, so folders and names do not matter. A file that was converted or
re-encoded after publication is not recognised. BatSpot recordings need their Raven table ('<name>.Table.1.selections.txt')
in the same folder, as in the Zenodo deposit.

--extra adds your own recordings. Columns: path, label, kind (species, group, multi, noise, negative), cands (possible species,
separated by '|'), parts (multi only), weight, group (month or site), role, night (YYYYMMDD). They get the source name 'own',
which the BSG-BAT training uses for its recorder background.

Roles: 'train' is always used for training; 'cv0' to 'cv3' are scored in that fold and used for training in the others;
'xcv0' to 'xcv3' are never scored, and left out of training in that fold (for example, more files of a site that is scored there).
Examples:  label                     kind     cands                                              parts
           Eptesicus serotinus       species  Eptesicus serotinus
           Nyctalus sp.              group    Nyctalus leisleri|Nyctalus noctula
           Myotis sp. + Eptesicus serotinus   multi   (empty)    Myotis daubentonii|Myotis nattereri;Eptesicus serotinus
           noise                     noise
"""
import argparse, collections, csv, hashlib, os
import batlib as B

FIELDS = ['sha256', 'path', 'source', 'label', 'kind', 'cands', 'parts', 'weight', 'group', 'role', 'annotation', 'night', 'chirovox']


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''): h.update(block)
    return h.hexdigest()


def check_extra(r):
    """Stop on a line of the --extra file that would be trained wrongly or ignored."""
    names = [c for c in r['cands'].split('|') if c] + [c for p in r['parts'].split(';') for c in p.split('|') if c]; weight = float(r['weight'])
    problem = ('unknown role' if r['role'] not in B.TRAIN_ROLES else 'no group' if not r['group'] else
               'weight must be above 0' if not 0 < weight < float('inf') else
               'unknown kind' if r['kind'] not in ('species', 'group', 'multi', 'noise', 'negative') else
               'unknown species in cands or parts' if any(c not in B.SPECIES_IN for c in names) else
               'cands must repeat the label' if r['kind'] == 'species' and r['cands'] != r['label'] else
               'cands is empty' if r['kind'] == 'group' and not r['cands'] and r['label'] != 'Chiroptera sp.' else
               'label and parts do not match' if r['kind'] == 'multi' and (not r['parts'] or len(r['parts'].split(';')) != len(r['label'].split(' + '))) else '')
    if problem: raise SystemExit(f"--extra, {r['path']}: {problem}")


def check_groups(rows):
    """All files of a site or month must be in the same fold, or the scores are too good."""
    folds = collections.defaultdict(set)
    for r in rows: folds[r['group']].add(r['role'].lstrip('x'))
    bad = [g for g, f in folds.items() if len(f) > 1]
    if bad: raise SystemExit(f'{len(bad)} groups are in several folds, for example {bad[0]!r}: {sorted(folds[bad[0]])}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--model', choices=['b10', 'bsg_v2'], required=True); ap.add_argument('--audio', required=True)
    ap.add_argument('--out', required=True); ap.add_argument('--extra')
    ap.add_argument('--recordings', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'recordings.csv'))
    a = ap.parse_args(); m = a.model
    public = {r['sha256']: r for r in csv.DictReader(open(a.recordings, encoding='utf-8', newline=''))}
    wanted = {h: r for h, r in public.items() if r[f'{m}_role'] in B.TRAIN_ROLES}   # not the test files or the disputed ones
    raven_table = lambda path: os.path.splitext(path)[0] + '.Table.1.selections.txt'
    found = {}
    for folder, _, names in os.walk(a.audio):
        for name in names:
            if name.lower().endswith(('.txt', '.csv', '.zip', '.json', '.md')): continue
            p = os.path.join(folder, name); h = sha256(p)
            if h not in wanted: continue
            if h not in found or (wanted[h]['source'] == 'batspot' and not os.path.exists(raven_table(found[h]))): found[h] = p
    rows = []; no_table = 0
    for h, r in wanted.items():
        if h not in found: continue
        table = ''
        if r['source'] == 'batspot':
            table = raven_table(found[h])
            if not os.path.exists(table): no_table += 1; continue
        rows.append(dict(sha256=h, path=found[h], source=r['source'], label=r[f'{m}_label'], kind=r[f'{m}_label_type'],
                         cands=r[f'{m}_candidates'], parts=r[f'{m}_parts'], weight=r[f'{m}_weight'], group=r['split_group'],
                         role=r[f'{m}_role'], annotation=table, night='', chirovox=int('chirovox.org' in r['url_or_id'])))
    if a.extra:
        have = set()
        for r in csv.DictReader(open(a.extra, encoding='utf-8-sig', newline='')):
            h = sha256(r['path'])
            if h in public or h in have: print('ignored, already in the public list or given twice:', r['path']); continue
            have.add(h); r = {**{k: r.get(k) or '' for k in FIELDS}, 'sha256': h, 'source': 'own', 'weight': r.get('weight') or 1, 'chirovox': 0}
            check_extra(r); rows.append(r)
    if not rows: raise SystemExit('No recording found: check --audio')
    check_groups(rows)
    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    with open(a.out, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, FIELDS); w.writeheader(); w.writerows(rows)
    want = collections.Counter(r['source'] for r in wanted.values()); got = collections.Counter(r['source'] for r in rows)
    for s in sorted(want | got): print(f'{s:12s} {got[s]:6d} found of {want[s]} public files')
    if no_table: print(f'{no_table} BatSpot recordings skipped: Raven table missing')
    print(f'{len(rows)} files written to {a.out}')


if __name__ == '__main__': main()
