"""BattyBirdNET-Belgium, step 3. Train the small classifier on the BirdNET numbers. No graphics card needed.

  python batty_train.py cv    --index work/b10/index.csv --work work/b10    four-fold cross-validation -> work/b10/oof.npz
  python batty_train.py final --index work/b10/index.csv --work work/b10    train on everything -> work/b10/model.pkl

Score of a window = (mean of six small neural networks + one linear classifier) / 2, before the sigmoid.
- Networks: 1,024 inputs, 256 hidden units. A bat file gives one bag of selected windows; a noise file gives one bag of ALL
  its windows, so training concentrates on the noise that most resembles a bat.
- Linear classifier: one example per selected window, files with one species or noise only, no source weights.
The settings below were chosen by cross-validation on earlier builds.
"""
import argparse, collections, os, pickle, time
import numpy as np, torch
import batlib as B

HIDDEN = 256; DROPOUT = 0.5; WEIGHT_DECAY = 1e-3; EPOCHS = 20; BATCH = 256; LINEAR_C = 0.0003
SEEDS_CV = [500, 510, 520, 530, 540, 550]; SEEDS_FINAL = [1000, 1001, 1002, 1003, 1004, 1005]


class Net(torch.nn.Module):
    def __init__(s):
        super().__init__(); s.drop_in = torch.nn.Dropout(min(DROPOUT, 0.2))
        s.net = torch.nn.Sequential(torch.nn.Linear(1024, HIDDEN), torch.nn.ReLU(), torch.nn.Dropout(DROPOUT), torch.nn.Linear(HIDDEN, B.K))
    def forward(s, x): return s.net(s.drop_in(x))


def load(rows, folder, want):
    """Windows of the wanted files: numbers, file row, version (1 = reduced to 192 kHz)."""
    X, wf, wv = [], [], []
    for i in want:
        p = B.cache_path(folder, rows[i]['sha256'])
        if not os.path.exists(p): continue   # only with --allow-missing
        z = np.load(p); keep = np.ones(len(z['emb']), bool)
        if rows[i]['source'] == 'batspot':   # only windows that hold an annotated call
            calls = B.batspot_calls(rows[i]['annotation'])
            keep = np.array([any(b < (s + 144000) / 256000 and e > s / 256000 for b, e in calls) for s in z['start']])
        X.append(z['emb'][keep]); wf += [i] * int(keep.sum()); wv += z['variant'][keep].tolist()
    if not X: raise SystemExit(f'nothing to load from {folder}')
    return np.concatenate(X), np.array(wf), np.array(wv)


def fit_net(X, wf, wv, rows, files, seed, mean, sd, epochs=EPOCHS):
    torch.manual_seed(seed); rng = np.random.default_rng(seed); T, M, A, group_w, file_w = B.targets(rows, files)
    by = collections.defaultdict(list)
    for j in np.flatnonzero(np.isin(wf, files)): by[(wf[j], wv[j])].append(j)
    bags = [np.array(b) for b in by.values()]; bf = np.array([f for f, _ in by]); per_file = collections.Counter(bf.tolist())
    w = np.array([file_w[f] / per_file[f] for f in bf], np.float32); w *= len(w) / w.sum()
    T, M, A, group_w, w = (torch.from_numpy(x) for x in (T[bf], M[bf], A[bf], group_w[bf], w))
    net = Net(); opt = torch.optim.AdamW(net.parameters(), 1e-3, weight_decay=WEIGHT_DECAY)
    with torch.no_grad(): net.net[-1].bias.fill_(-3.0)
    sch = torch.optim.lr_scheduler.OneCycleLR(opt, 2e-3, total_steps=epochs * int(np.ceil(len(bags) / BATCH))); net.train()
    for _ in range(epochs):
        for bi in torch.from_numpy(rng.permutation(len(bags))).split(BATCH):
            bb = [bags[i] for i in bi.tolist()]; n = np.array([len(b) for b in bb]); width = int(n.max())
            z = net(torch.from_numpy((X[np.concatenate(bb)].astype(np.float32) - mean) / sd))
            pos = torch.from_numpy(np.concatenate([np.arange(k) + i * width for i, k in enumerate(n)]))
            z = torch.full((len(bb) * width, B.K), -1e4).index_copy(0, pos, z).view(len(bb), width, B.K)
            loss = (B.pooled_loss(z, torch.from_numpy(n).float(), T[bi], M[bi], A[bi], group_w[bi]) * w[bi]).sum() / len(bi)
            opt.zero_grad(); loss.backward(); opt.step(); sch.step()
    return net.eval()


def fit_linear(X, wf, rows, files):
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    cls = {i: B.SPECIES.index(rows[i]['label']) if rows[i]['kind'] == 'species' else B.NOISE for i in files if rows[i]['kind'] in ('species', 'noise')}
    q = np.isin(wf, list(cls)); x = X[q].astype(np.float32); y = np.array([cls[i] for i in wf[q]]); sc = StandardScaler().fit(x)
    if len(set(y)) < 2: raise SystemExit('training needs noise files and at least one species')
    lin = LogisticRegression(C=LINEAR_C, max_iter=400, class_weight='balanced').fit(sc.transform(x), y); coef, intercept = lin.coef_, lin.intercept_
    if len(lin.classes_) == 2: coef, intercept = np.concatenate([0 * coef, coef]), np.concatenate([0 * intercept, intercept])   # one row per class
    return dict(mean=sc.mean_, scale=sc.scale_, coef=coef, intercept=intercept, classes=lin.classes_)


def train(rows, data, bags, files, seeds):
    X, wf, _ = data; x = X[np.isin(wf, files)].astype(np.float64); mean, sd = x.mean(0).astype(np.float32), (x.std(0) + 1e-6).astype(np.float32); del x
    nets = []
    for s in seeds: t = time.time(); nets.append(fit_net(*bags, rows, files, s, mean, sd)); print(f'  network {s} done in {time.time() - t:.0f} s', flush=True)
    return dict(nets=[{k: v.numpy() for k, v in n.state_dict().items()} for n in nets], mean=mean, sd=sd, linear=fit_linear(X, wf, rows, files))


LIMIT = float(np.log((1 - 1e-7) / 1e-7))


def predict(model, X):
    """Raw scores [windows, 18]. The linear part is a softmax, turned back into one raw score per output."""
    X = X.astype(np.float64); x = (X - model['mean']) / model['sd']; a = 0
    for n in model['nets']: a = a + np.maximum(x @ n['net.0.weight'].T + n['net.0.bias'], 0) @ n['net.3.weight'].T + n['net.3.bias']
    L = model['linear']; z = ((X - L['mean']) / L['scale']) @ L['coef'].T + L['intercept']; b = np.full((len(X), B.K), -LIMIT)
    for j, c in enumerate(L['classes']): b[:, c] = z[:, j] - np.logaddexp.reduce(np.delete(z, j, 1), 1)
    return (a / len(model['nets']) + np.clip(b, -LIMIT, LIMIT)) / 2


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mode', choices=['cv', 'final']); ap.add_argument('--index', required=True); ap.add_argument('--work', required=True)
    ap.add_argument('--threads', type=int, default=3); ap.add_argument('--allow-missing', action='store_true'); a = ap.parse_args(); torch.set_num_threads(a.threads)
    rows = B.read_index(a.index); role = np.array([r['role'] for r in rows]); noise = np.array([r['kind'] == 'noise' for r in rows])
    use = np.flatnonzero(np.isin(role, B.TRAIN_ROLES)); every = use[noise[use] | np.isin(role[use], B.CV_ROLES)]
    if not noise[use].any(): raise SystemExit('training needs noise files')
    B.require_files([rows[i] for i in use], f'{a.work}/selected', a.allow_missing); B.require_files([rows[i] for i in every], f'{a.work}/all', a.allow_missing)
    data = load(rows, f'{a.work}/selected', use); X, wf, wv = data
    XN, fN, vN = load(rows, f'{a.work}/all', use[noise[use]]); q = ~noise[wf]
    bags = np.concatenate([X[q], XN]), np.concatenate([wf[q], fN]), np.concatenate([wv[q], vN]); del XN
    files = np.unique(wf); lost = np.setdiff1d(files[noise[files]], fN)
    if len(lost): raise SystemExit(f'{len(lost)} noise files have no "all" windows: finish batty_embed.py first')
    if a.mode == 'final':
        with open(f'{a.work}/model.pkl', 'wb') as f: pickle.dump(train(rows, data, bags, files, SEEDS_FINAL), f)
        return print('written', f'{a.work}/model.pkl')
    out = []
    for k in range(4):
        held = f'cv{k}'; tr = files[~np.isin(role[files], [held, 'x' + held])]; te = np.flatnonzero(role == held)
        if not len(te): print(f'fold {k}: no file to score'); continue
        print(f'fold {k}: training on {len(tr)} files, scoring {len(te)}', flush=True)
        model = train(rows, data, bags, tr, [s + k for s in SEEDS_CV]); Xe, fe, ve = load(rows, f'{a.work}/all', te)
        out.append((predict(model, Xe).astype(np.float32), fe, ve))
    if not out: raise SystemExit('no file has a role cv0 to cv3')
    Z, f, v = (np.concatenate(x) for x in zip(*out)); u, fi = np.unique(f, return_inverse=True)
    B.save_npz(f'{a.work}/oof.npz', Z=Z, row=fi, variant=v, sha=np.array([rows[i]['sha256'] for i in u]), labels=np.array(B.SPECIES + ['noise']))
    print('written', f'{a.work}/oof.npz')


if __name__ == '__main__': main()
