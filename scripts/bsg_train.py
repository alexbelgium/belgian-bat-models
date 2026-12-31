"""BSG-BAT Belgium, step 3. Retrain the BSG-BAT network. A graphics card is strongly advised.

Two stages, as for the published v2. BSG = folder with BSG-BAT v0.21 (doi:10.5281/zenodo.15495676).

  python bsg_train.py cv --stage last --name last --seed 0 --epochs-run 2   --index I --work W --bsg BSG
  python bsg_train.py cv --stage full --name full --seed 1 --init last/ep1 --background 0.5 --own-weight 2   --index I --work W --bsg BSG
  python evaluate.py --index I W/full/oof_ep3.npz        compare the epochs and choose one with a rule written beforehand
  python bsg_train.py final ...                          the same two stages on all files, stopped after the chosen epoch
                                                         (--epochs-run 2, then --epochs-run 4 for epoch 3, as in v2)

--stage last  trains the last two convolution layers and the dense layers; --stage full trains everything, with a much lower
              learning rate for the first layers. The learning-rate plan always covers 8 epochs, even if stopped earlier.
--background  share of suitable examples that get background noise of your own recorder mixed in (needs 'own' noise files, 192 kHz).
--own-weight  extra weight of your own recordings.

KNOWN ERROR, kept because the published v2 was made this way: in mix_background() the small constant 1e-6 inside both
spectrograms is added twice. It raises empty bands and makes the added noise weaker than intended.
"""
import argparse, collections, hashlib, json, os, time
import numpy as np, torch
import batlib as B, bsg_mel as M

NOISE_WINDOWS = 8       # windows drawn from each noise file at each pass
CHIROVOX_WEIGHT = 0.25  # extra factor for the 276 files that appear to come from ChiroVox
BATCH = 8; ACCUMULATE = 2; EPOCHS = 8; LR = 1e-3
LAYERS = {'fc3': ['fc3'], 'fc12': ['fc1', 'fc2'], 'c56': ['conv5', 'conv6'], 'c34': ['conv3', 'conv4'], 'c12': ['conv1', 'conv2']}


class BSG(torch.nn.Module):
    """The BSG-BAT v0.21 network: six convolution layers and three dense layers."""
    def __init__(s, n_out):
        super().__init__(); ch = [1, 32, 64, 128, 256, 512, 512]
        for i in range(6): setattr(s, f'conv{i + 1}', torch.nn.Conv2d(ch[i], ch[i + 1], 3, padding=1))
        s.fc1 = torch.nn.Linear(32768, 512); s.fc2 = torch.nn.Linear(512, 128); s.fc3 = torch.nn.Linear(128, n_out)
    def forward(s, x):
        for i in range(6): x = torch.nn.functional.max_pool2d(torch.relu(getattr(s, f'conv{i + 1}')(x)), (2, 2) if i < 4 else (2, 1))
        return s.fc3(torch.relu(s.fc2(torch.relu(s.fc1(x.flatten(1))))))


def start_network(folder):
    """Original weights; the last layer is replaced, copying what the original knows about shared species."""
    names = [l.split()[0].replace('_', ' ') for l in open(f'{folder}/models/species21bg') if l.strip()]
    net = BSG(len(names)); net.load_state_dict(torch.load(f'{folder}/models/model_v0.21_r1.pt', map_location='cpu', weights_only=True))
    old = net.fc3; net.fc3 = torch.nn.Linear(128, B.K)
    with torch.no_grad():
        net.fc3.bias.fill_(-3.0)
        for k, s in enumerate(B.SPECIES + ['Background']):
            if s in names: net.fc3.weight[k] = old.weight[names.index(s)]; net.fc3.bias[k] = old.bias[names.index(s)]
    return net


def make_bags(rows, mel):
    """[(file, version, windows, real frames if shorter than one window)]. Noise files keep all their windows."""
    bags, rate = [], {}
    for i, r in enumerate(rows):
        p = B.cache_path(mel, r['sha256'])
        if r['role'] not in B.TRAIN_ROLES or not os.path.exists(p): continue
        with np.load(p) as z:
            size = {v: len(z[v]) for v in ('full', 'cap192') if v in z.files}; real = int(z['real_frames']); rate[i] = float(z['rate'])
            pick = None if r['kind'] == 'noise' else M.select(r, z['full'])
        if pick == []: continue   # BatSpot file without an annotated call
        for v, n in size.items(): bags.append((i, v, pick or list(range(M.n_windows(n))), real if 0 < real < M.FRAMES else None))
    return bags, rate


class Bags(torch.utils.data.Dataset):
    def __init__(s, rows, bags, rate, mel, seed, background, p):
        s.rows, s.bags, s.rate, s.mel, s.seed, s.background, s.p, s.epoch, s.rng = rows, bags, rate, mel, seed, background, p, 0, np.random.default_rng(seed)
    def __len__(s): return len(s.bags)
    def spectrogram(s, i, v):
        with np.load(B.cache_path(s.mel, s.rows[i]['sha256'])) as z: return z[v]
    def __getitem__(s, j):
        i, v, ws, real = s.bags[j]; lm = s.spectrogram(i, v)
        if len(ws) > NOISE_WINDOWS: ws = sorted(s.rng.choice(ws, NOISE_WINDOWS, replace=False).tolist())
        like_recorder = v == 'cap192' or 0 < s.rate[i] <= 192000
        if s.background and s.rows[i]['source'] not in ('own', 'batspot') and like_recorder and s.rng.random() < s.p:
            return j, s.mix_background(lm, ws, real)
        return j, np.stack([M.normalise(M.raw_window(lm, w, real)) for w in ws]).astype(np.float32)
    def mix_background(s, lm, ws, real):
        """Add noise of the user's own recorder, 3 dB below to 9 dB above the background of the recording. Frequencies are never moved."""
        rng = s.rng; night = lambda bag: s.rows[bag[0]]['night'] or s.rows[bag[0]]['group']
        def draw(pool): bag = pool[rng.integers(len(pool))]; return bag, s.spectrogram(bag[0], 'full').astype(np.float32)
        def piece(drawn): (_, _, windows, real_), sound = drawn; return M.raw_window(sound, int(rng.choice(windows)), real_, int(rng.integers(-125, 126)))
        one = two = draw(s.background)
        if len(s.background) > 1: two = draw([b for b in s.background if night(b) != night(one[0])] or s.background)   # another night if there is one
        tilt = (rng.uniform(-3, 3) * np.linspace(-0.5, 0.5, M.BANDS) + np.interp(np.arange(M.BANDS), np.linspace(0, M.BANDS - 1, 6), rng.uniform(-1.5, 1.5, 6))) / 10
        out = []
        for w in ws:
            call = M.raw_window(lm, w, real); n = piece(one); u = rng.random()
            if u < 0.25: cut = int(rng.integers(M.FRAMES // 4, 3 * M.FRAMES // 4)); n = np.concatenate([n[:cut], piece(two)[cut:]])   # two nights, one after the other
            elif u < 0.45: n = np.log10(10 ** n + 10 ** (piece(two) - rng.uniform(0, 6) / 10))                                      # two nights together
            n = n + tilt; level = np.median(call) - np.median(n) + rng.uniform(-3, 9) / 10
            out.append(M.normalise(np.log10(10 ** call + 10 ** (n + level)).astype(np.float32)))   # see KNOWN ERROR above
        return np.stack(out).astype(np.float32)


def _worker(n): ds = torch.utils.data.get_worker_info().dataset; ds.rng = np.random.default_rng([ds.seed, ds.epoch, n])
def _collate(items): return [j for j, _ in items], torch.from_numpy(np.stack([x for _, x in items]))


def batches(bags, idx, rng):
    """Batches of bags with the same number of windows, about 24 windows each."""
    by = collections.defaultdict(list)
    for j in idx: by[min(len(bags[j][2]), NOISE_WINDOWS)].append(j)
    out = []
    for n, js in sorted(by.items()):
        js = rng.permutation(js).tolist(); size = max(1, BATCH * 3 // n) if n > 3 else BATCH; out += [js[a:a + size] for a in range(0, len(js), size)]
    return [out[k] for k in rng.permutation(len(out))]


def predict(net, rows, files, mel, device):
    """Raw scores of every window of the held-out files, both versions."""
    net.eval(); Z, wf, wv = [], [], []
    for i in files:
        p = B.cache_path(mel, rows[i]['sha256'])
        if not os.path.exists(p): continue
        with np.load(p) as z:
            for v in ('full', 'cap192'):
                if v not in z.files: continue
                lm = z[v]; X = torch.from_numpy(np.stack([M.normalise(M.raw_window(lm, w)) for w in range(M.n_windows(len(lm)))]))[:, None]
                with torch.no_grad(): Z.append(net(X.to(device)).cpu().numpy())
                wf += [i] * len(X); wv += [int(v == 'cap192')] * len(X)
    net.train(); return np.concatenate(Z), np.array(wf), np.array(wv)


def run_fold(a, rows, bags, rate, train_files, held, k, device):
    seed = a.seed + k; torch.manual_seed(seed); rng = np.random.default_rng(seed); T, W, A, group_w, file_w = B.targets(rows, train_files)
    file_w = file_w * np.array([(CHIROVOX_WEIGHT if r['chirovox'] == '1' else 1) * (a.own_weight if r['source'] == 'own' else 1) for r in rows])
    tr = set(train_files.tolist()); idx = [j for j, b in enumerate(bags) if b[0] in tr]; per_file = collections.Counter(bags[j][0] for j in idx)
    w = {j: file_w[bags[j][0]] / per_file[bags[j][0]] for j in idx}; scale = len(idx) / sum(w.values())
    per_epoch = len(batches(bags, idx, np.random.default_rng(0))); mean_bags = len(idx) / per_epoch; steps = int(np.ceil(per_epoch / ACCUMULATE))
    net = start_network(a.bsg); init = ''
    if a.init:
        d, ep = a.init.rsplit('/', 1); init = f'{a.work}/{d}/{a.mode}{k}_{ep}.pt'
        net.load_state_dict(torch.load(init, map_location='cpu', weights_only=True))
    net.to(device); rates = {'fc3': a.lr_last or LR, 'fc12': LR / 10, 'c56': LR / 10, 'c34': LR / 30, 'c12': LR / 100}
    use = ['fc3', 'fc12', 'c56'] if a.stage == 'last' else list(LAYERS)
    for n, p in net.named_parameters(): p.requires_grad = any(n.split('.')[0] in LAYERS[g] for g in use)
    opt = torch.optim.AdamW([{'params': [p for n, p in net.named_parameters() if n.split('.')[0] in LAYERS[g]], 'lr': rates[g]} for g in use], weight_decay=1e-4)
    total = EPOCHS * steps   # one epoch of warm-up, then a cosine decrease
    sch = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: (s + 1) / steps if s < steps else 0.5 * (1 + np.cos(np.pi * (s - steps) / max(1, total - steps))))
    background = [b for b in bags if b[0] in tr and rows[b[0]]['source'] == 'own' and rows[b[0]]['kind'] == 'noise' and b[1] == 'full' and rate[b[0]] == 192000] if a.background else []
    if a.background and not background: raise SystemExit("--background needs noise files of your own recorder (source 'own', 192 kHz) in the training folds")
    ds = Bags(rows, bags, rate, f'{a.work}/mel', seed, background, a.background); folder = f'{a.work}/{a.name}'; os.makedirs(folder, exist_ok=True)
    print(f'{a.mode} {k}: {len(tr)} files, {len(idx)} bags, {len(background)} background files', flush=True)
    state = f'{folder}/{a.mode}{k}_state.pt'; first = 0; now = settings(a, [bags[j] for j in idx], init)
    if os.path.exists(state):   # continue after the last finished epoch
        s = torch.load(state, map_location='cpu', weights_only=False)
        if s['settings'] != now: raise SystemExit(f'{state} was made with other settings or recordings: use another --name')
        net.load_state_dict(s['net']); opt.load_state_dict(s['opt']); sch.load_state_dict(s['sch']); rng.bit_generator.state = s['rng']; first = s['epoch'] + 1
    for ep in range(first, a.epochs_run):
        net.train(); ds.epoch = ep; ds.rng = np.random.default_rng([seed, ep, 0]); t0 = time.time(); todo = batches(bags, idx, rng); opt.zero_grad(); loss_sum = 0
        for st, (js, X) in enumerate(torch.utils.data.DataLoader(ds, batch_sampler=todo, collate_fn=_collate, num_workers=a.workers, worker_init_fn=_worker)):
            f = np.array([bags[j][0] for j in js]); b, n = X.shape[:2]; t = lambda x: torch.as_tensor(x[f], device=device)
            z = net(X.reshape(b * n, 1, M.FRAMES, M.BANDS).to(device)).view(b, n, B.K); block = min(ACCUMULATE, len(todo) - st // ACCUMULATE * ACCUMULATE)
            bw = torch.tensor([w[j] * scale for j in js], device=device, dtype=torch.float32)
            loss = (B.pooled_loss(z, torch.full((b,), float(n), device=device), t(T), t(W), t(A), t(group_w)) * bw).sum(); loss_sum += loss.item()
            if not torch.isfinite(loss): raise SystemExit('the loss is no longer a number: training stopped')
            (loss / (mean_bags * block)).backward()   # a constant divisor: batches do not all hold the same number of bags
            if (st + 1) % ACCUMULATE == 0 or st + 1 == len(todo):
                torch.nn.utils.clip_grad_norm_([p for p in net.parameters() if p.requires_grad], 1.0); opt.step(); sch.step(); opt.zero_grad()
        torch.save(net.state_dict(), f'{folder}/{a.mode}{k}_ep{ep}.pt')
        if len(held): Z, wf, wv = predict(net, rows, held, f'{a.work}/mel', device); B.save_npz(f'{folder}/cv{k}_ep{ep}.npz', Z=Z, wf=wf, wv=wv)
        torch.save(dict(net=net.state_dict(), opt=opt.state_dict(), sch=sch.state_dict(), rng=rng.bit_generator.state, epoch=ep, settings=now), state + '.tmp'); os.replace(state + '.tmp', state)
        print(f'  epoch {ep}: loss {loss_sum / len(idx):.4f}, {(time.time() - t0) / 60:.0f} min', flush=True)


def settings(a, bags, init):
    """Everything that must stay the same for a stopped run to continue."""
    h = hashlib.sha256(repr(bags).encode())
    for p in filter(None, (a.index, init)): h.update(open(p, 'rb').read())
    return json.dumps({**{k: getattr(a, k) for k in ('mode', 'stage', 'seed', 'background', 'own_weight', 'lr_last', 'workers')}, 'data': h.hexdigest()}, sort_keys=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mode', choices=['cv', 'final']); ap.add_argument('--stage', choices=['last', 'full'], required=True); ap.add_argument('--name', required=True)
    ap.add_argument('--index', required=True); ap.add_argument('--work', required=True); ap.add_argument('--bsg', required=True)
    ap.add_argument('--init', default='', help='<name>/ep<N> of the earlier stage'); ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--epochs-run', type=int, default=EPOCHS); ap.add_argument('--background', type=float, default=0.0); ap.add_argument('--own-weight', type=float, default=1.0)
    ap.add_argument('--workers', type=int, default=3); ap.add_argument('--allow-missing', action='store_true')
    ap.add_argument('--device', default='cuda' if torch.cuda.is_available() else 'cpu'); a = ap.parse_args()
    a.lr_last = 3e-4 if a.stage == 'full' else None
    rows = B.read_index(a.index); B.require_files([r for r in rows if r['role'] in B.TRAIN_ROLES], f'{a.work}/mel', a.allow_missing); bags, rate = make_bags(rows, f'{a.work}/mel'); role = np.array([r['role'] for r in rows]); have = np.unique([b[0] for b in bags])
    if not len(have): raise SystemExit('no recording to train on')
    if a.mode == 'final': return run_fold(a, rows, bags, rate, have, [], 0, a.device)
    folds = [k for k in range(4) if (role[have] == f'cv{k}').any()]
    if not folds: raise SystemExit('no file has a role cv0 to cv3')
    for k in folds: run_fold(a, rows, bags, rate, have[~np.isin(role[have], [f'cv{k}', f'xcv{k}'])], have[role[have] == f'cv{k}'], k, a.device)
    for ep in range(a.epochs_run):
        parts = [np.load(f'{a.work}/{a.name}/cv{k}_ep{ep}.npz') for k in folds]; Z, wf, wv = (np.concatenate([p[x] for p in parts]) for x in ('Z', 'wf', 'wv'))
        u, fi = np.unique(wf, return_inverse=True)
        B.save_npz(f'{a.work}/{a.name}/oof_ep{ep}.npz', Z=Z, row=fi, variant=wv, sha=np.array([rows[i]['sha256'] for i in u]), labels=np.array(B.SPECIES + ['noise']))


if __name__ == '__main__': main()
