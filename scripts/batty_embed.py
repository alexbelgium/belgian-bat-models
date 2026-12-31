"""BattyBirdNET-Belgium, step 2. Turn each recording into BirdNET v2.4 numbers (1,024 per window).

  python batty_embed.py --index work/b10/index.csv --birdnet birdnet-v24-embeddings.onnx --out work/b10

Writes work/b10/selected (a few windows per file) and work/b10/all (every window of the noise and cross-validation files).
Files already done are skipped, so it can be stopped and restarted.

- The sound is resampled to 256 kHz and cut into windows of 144,000 samples (0.5625 s), one every 72,000.
- Files recorded above 192 kHz are used twice: 'full' as they are, and 'cap192' reduced to 192 kHz first.
- 'selected': for bats, the three loudest windows between 15 and 120 kHz that do not overlap; for BatSpot, up to six windows
  with the most annotated calls; for noise, the loudest and one at random. Each version gets a random gain (-10 to +6 dB).
- 'all': every window of the first 30 s, no gain change, as BirdNET-Go would hear it.
"""
import argparse, math, os, time
import numpy as np
import batlib as B

SR = 256000; WIN = 144000; HOP = 72000; GAIN_DB = (-10.0, 6.0); BAND = (15000, 120000)


def resample(x, a, b):
    from scipy.signal import resample_poly
    if a == b: return x
    g = math.gcd(int(a), int(b)); return resample_poly(x, int(b) // g, int(a) // g).astype(np.float32)


def loudness(x):
    """Per window: 95th percentile of the 15-120 kHz energy, in dB above the median of the file."""
    n = 1024; frames = len(x) // n
    spec = np.abs(np.fft.rfft(x[:frames * n].reshape(frames, n) * np.hanning(n), axis=1)) ** 2
    f = np.fft.rfftfreq(n, 1 / SR); e = 10 * np.log10(spec[:, (f >= BAND[0]) & (f <= BAND[1])].sum(1) + 1e-12); e -= np.median(e)
    return np.array([np.percentile(e[s // n:(s + WIN) // n + 1], 95) for s in range(0, len(x) - WIN + 1, HOP)])


def raven_begin_times(path):
    out = []
    for line in open(path, encoding='utf-8', errors='replace'):
        p = line.rstrip('\n').split('\t')
        if len(p) > 4 and p[1].startswith('Spectrogram'):
            try: out.append(float(p[3]))
            except ValueError: pass
    return out


def select(row, x, rng):
    if len(x) < WIN: return [0]
    score = loudness(x); n = len(score)
    if row['source'] == 'batspot':
        t = np.array(raven_begin_times(row['annotation'])) * SR
        count = np.array([((i * HOP <= t) & (t < i * HOP + WIN)).sum() for i in range(n)])
        order = [i for i in np.argsort(-count, kind='stable') if count[i] > 0]; k = 6
    else:
        order = list(np.argsort(-score, kind='stable')); k = 1 if row['kind'] == 'noise' else 3
    pick = []
    for i in order:
        if all(abs(i - j) > 1 for j in pick): pick.append(i)   # neighbouring windows overlap by half
        if len(pick) == k: break
    if row['kind'] == 'noise' and n > 1:
        rest = [i for i in range(n) if i not in pick]
        if rest: pick.append(int(rng.choice(rest)))
    return [i * HOP for i in pick] or [0]


def windows(row, every):
    """[(start, version, window)] of one file."""
    x, rate = B.read_audio(row['path']); rng = np.random.default_rng(int(row['sha256'][:12], 16)); full = resample(x, rate, SR)
    versions = [('full', full)]
    if rate > 192000: versions.append(('cap192', resample(resample(x, rate, 192000), 192000, SR)))
    starts = range(0, max(1, len(full) - WIN + HOP), HOP) if every else select(row, full, rng); out = []
    for name, y in versions:
        gain = 0.0 if every else rng.uniform(*GAIN_DB)
        y = np.clip(np.round(y * 10 ** (gain / 20) * 32767), -32768, 32767).astype(np.float32) / 32768   # 16-bit, as in BirdNET-Go
        for s in starts: w = y[s:s + WIN]; out.append((s, name, np.pad(w, (0, WIN - len(w)))))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--index', required=True); ap.add_argument('--birdnet', required=True, help='BirdNET v2.4 embedding model (ONNX)')
    ap.add_argument('--out', required=True); ap.add_argument('--threads', type=int, default=3); a = ap.parse_args()
    import onnxruntime as ort
    so = ort.SessionOptions(); so.intra_op_num_threads = a.threads; net = ort.InferenceSession(a.birdnet, so, providers=['CPUExecutionProvider'])
    name = next(o.name for o in net.get_outputs() if o.shape[-1] == 1024); inp = net.get_inputs()[0].name
    rows = [r for r in B.read_index(a.index) if r['role'] in B.TRAIN_ROLES]
    jobs = [('selected', r) for r in rows] + [('all', r) for r in rows if r['kind'] == 'noise' or r['role'] in B.CV_ROLES]
    jobs = [(m, r) for m, r in jobs if not os.path.exists(B.cache_path(f'{a.out}/{m}', r['sha256']))]
    print(len(jobs), 'files to do', flush=True); t0 = time.time(); failed = 0
    for n, (mode, r) in enumerate(jobs, 1):
        try: W = windows(r, mode == 'all')
        except Exception as ex: failed += 1; print('FAILED', r['path'], ex, flush=True); continue
        X = np.stack([w for *_, w in W]); emb = np.concatenate([net.run([name], {inp: X[j:j + 8]})[0] for j in range(0, len(X), 8)])
        B.save_npz(B.cache_path(f'{a.out}/{mode}', r['sha256']), emb=emb.astype(np.float16), start=np.array([s for s, *_ in W]),
                   variant=np.array([int(v == 'cap192') for _, v, _ in W]))
        if n % 200 == 0: print(f'{n}/{len(jobs)}, {(len(jobs) - n) * (time.time() - t0) / n / 3600:.1f} h left', flush=True)
    print(f'done, {failed} files failed')


if __name__ == '__main__': main()
