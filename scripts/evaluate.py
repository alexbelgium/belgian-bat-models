"""Score cross-validation results. Works for both models.

  python evaluate.py --index work/b10/index.csv work/b10/oof.npz [--compare other_oof.npz] [--noise all|own]

A file's score is the highest over its windows, in the simulated 192 kHz version when there is one.
Thresholds: 0.5, and "nested" ones. For the files of one fold, the nested threshold is the lowest that keeps false alarms
within 5 % or 3 % on the noise files of the OTHER folds. It is a target: the rate really obtained is printed. The models that
scored those other folds were trained partly on this one, so the threshold is not fully independent of it.
--compare gives the difference with a 95 % interval, redrawing whole sites and months.
"""
import argparse
import numpy as np
import batlib as B

MIN_FILES = 5   # species with fewer files are not scored
GRID = np.round(np.arange(0.01, 0.995, 0.01), 2)


def file_scores(path):
    z = np.load(path); assert [str(x) for x in z['labels']] == B.SPECIES + ['noise'], 'other list of outputs'
    p = 1 / (1 + np.exp(-z['Z'][:, :B.NOISE].astype(np.float64))); sha = [str(x) for x in z['sha']]; best = []
    for v in (0, 1):
        s = np.full((len(sha), B.NOISE), -1.0); q = z['variant'] == v; np.maximum.at(s, z['row'][q], p[q]); best.append(s)
    return dict(zip(sha, np.where(best[1][:, :1] >= 0, best[1], best[0])))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('oof'); ap.add_argument('--index', required=True); ap.add_argument('--compare')
    ap.add_argument('--noise', choices=['all', 'own'], default='all', help='noise files used to set the nested thresholds')
    ap.add_argument('--boot', type=int, default=1000); a = ap.parse_args()
    from sklearn.metrics import average_precision_score
    S = {'A': file_scores(a.oof)}
    if a.compare: S['B'] = file_scores(a.compare)
    rows = [r for r in B.read_index(a.index) if r['role'] in B.CV_ROLES and all(r['sha256'] in s for s in S.values())]
    col = lambda k: np.array([r[k] for r in rows])
    kind, label, fold, group, own = col('kind'), col('label'), col('role'), col('group'), col('source') == 'own'
    sp, noise, bat = kind == 'species', kind == 'noise', np.isin(kind, ('species', 'group', 'multi'))
    species = [s for s in B.SPECIES if (sp & (label == s)).sum() >= MIN_FILES]
    own_species = [s for s in species if (sp & own & (label == s)).sum() >= MIN_FILES]
    X = {h: np.stack([s[r['sha256']] for r in rows]) for h, s in S.items()}
    top = {h: x.max(1) for h, x in X.items()}; right = {h: sp & (np.array(B.SPECIES)[x.argmax(1)] == label) for h, x in X.items()}
    pool = noise & own if a.noise == 'own' else noise
    if not len(species): raise SystemExit(f'No species has {MIN_FILES} scored files')
    if any(not (pool & (fold != k)).any() for k in set(fold)): raise SystemExit(f'Not enough scored noise files to set thresholds (--noise {a.noise})')
    print(f'{len(rows)} files: {sp.sum()} with one species, {bat.sum()} bats, {noise.sum()} noise; {len(set(group))} sites or months')
    for h, x in X.items():
        m = sp | noise | (kind == 'negative')
        print(f'{h}: average precision {np.mean([average_precision_score((sp & (label == s))[m], x[m, B.SPECIES.index(s)]) for s in species]):.3f}')

    def threshold(h, budget, w):
        t = np.full(len(rows), 0.5)
        if budget:
            hit = top[h][:, None] >= GRID
            for k in B.CV_ROLES:
                q = pool & (fold != k); ok = GRID[(w[q] @ hit[q]) / max(w[q].sum(), 1e-9) <= budget]
                t[fold == k] = ok[0] if len(ok) else GRID[-1]
        return t

    def measure(h, budget, w):
        hit = top[h] >= threshold(h, budget, w); good = right[h] & hit
        rate = lambda x, m: (w[m] @ x[m]) / w[m].sum() if w[m].sum() else np.nan
        macro = lambda names, m: np.nanmean([rate(good, m & sp & (label == s)) for s in names]) if names else np.nan
        with np.errstate(all='ignore'):
            return np.array([macro(species, True), rate(hit, bat), rate(hit, noise), macro(own_species, own), rate(hit, bat & own), rate(hit, noise & own)]) * 100

    one = np.ones(len(rows)); sites, gi = np.unique(group, return_inverse=True); rng = np.random.default_rng(3)
    print(f"\n{'':22s} species score | bat detected | false alarms || own: species | detected | false alarms")
    for name, budget in (('threshold 0.5', None), ('5 % noise target', 0.05), ('3 % noise target', 0.03)):
        for h in X: print(f'{name:18s} {h}  ' + '  '.join(f'{v:9.1f} %' for v in measure(h, budget, one)))
        if a.compare:
            d = np.array([measure('B', budget, w) - measure('A', budget, w) for w in
                          (rng.multinomial(len(sites), np.full(len(sites), 1 / len(sites)))[gi].astype(float) for _ in range(a.boot))])
            print('   B minus A         ' + '  '.join(f'[{x:+.1f}, {y:+.1f}]' for x, y in np.nanpercentile(d, [2.5, 97.5], 0).T))
    print('\nRight species at the 5 % noise target')
    for s in species:
        q = sp & (label == s); print(f'  {s:28s} {q.sum():5d} files, {len(set(group[q])):3d} places  ' + '  '.join(f'{h} {(right[h] & (top[h] >= threshold(h, .05, one)))[q].mean():4.0%}' for h in X))
    print('\nThreshold to start from, using all these noise files (not checked on the final model):')
    for h in X:
        for b in (0.05, 0.03):
            ok = [t for t in GRID if (top[h][pool] >= t).mean() <= b]; print(f'  {h}: {b:.0%} target -> ' + (f'{ok[0]:.2f}' if ok else 'not reached by any threshold'))


if __name__ == '__main__': main()
