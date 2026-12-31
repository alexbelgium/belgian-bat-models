"""BSG-BAT Belgium, step 2. Compute the spectrogram of each recording, in the same way as BirdNET-Go.

  python bsg_mel.py --index work/bsg/index.csv --out work/bsg/mel [--procs 3]

The sound is resampled to 384 kHz; a frame is 1,024 samples, every 768; 128 bands on the Slaney mel scale from 9 to 150 kHz;
power on a log10 scale. Files recorded above 192 kHz also get a 'cap192' version, with everything above 96 kHz removed.
Expect about 40 GB for the full list. Files already done are skipped.
Also holds the window functions used in training: 512 frames (1.02 s), a new window every 250 frames (0.5 s).
"""
import argparse, os, time
import numpy as np
import batlib as B

SR = 384000; NFFT = 1024; HOP = 768; BANDS = 128; FMIN, FMAX = 9000, 150000
FRAMES = 512; STEP = 250; CLIP = (FRAMES - 1) * HOP + NFFT


def _hz_to_mel(f): f = np.asarray(f, float); return np.where(f >= 1000, 15 + np.log(np.maximum(f, 1e-9) / 1000) / (np.log(6.4) / 27), f / (200 / 3))
def _mel_to_hz(m): m = np.asarray(m, float); return np.where(m >= 15, 1000 * np.exp(np.log(6.4) / 27 * (m - 15)), m * 200 / 3)


def mel_filters():
    pts = _mel_to_hz(np.linspace(_hz_to_mel(FMIN), _hz_to_mel(FMAX), BANDS + 2)); f = np.linspace(0, SR / 2, NFFT // 2 + 1)
    d = np.diff(pts); r = pts[:, None] - f[None]; w = np.maximum(0, np.minimum(-r[:-2] / d[:-1, None], r[2:] / d[1:, None]))
    return (w * (2 / (pts[2:] - pts[:-2]))[:, None]).astype(np.float32)


MEL = mel_filters(); HANN = np.hanning(NFFT + 1)[:-1].astype(np.float32)
_centres = _mel_to_hz(np.linspace(_hz_to_mel(FMIN), _hz_to_mel(FMAX), BANDS)); LOUD_BANDS = (_centres >= 15000) & (_centres <= 120000)


def resample(x, a, b, cut=None):
    """FFT resampling, as in BirdNET-Go. cut (Hz): remove everything above."""
    if a == b and cut is None: return x
    m = int(round(len(x) * b / a)); X = np.fft.rfft(x.astype(np.float64)); Y = np.zeros(m // 2 + 1, complex); n = min(len(Y), len(X))
    if cut is not None: n = min(n, int(np.floor(cut * len(x) / a)) + 1)
    Y[:n] = X[:n]; return (np.fft.irfft(Y, m) * m / len(x)).astype(np.float32)


def log_mel(y):
    if len(y) < CLIP: y = np.pad(y, (0, CLIP - len(y)))
    n = (len(y) - NFFT) // HOP + 1; out = np.empty((n, BANDS), np.float16)
    for a in range(0, n, 2048):
        f = np.lib.stride_tricks.sliding_window_view(y, NFFT)[a * HOP:(min(n, a + 2048) - 1) * HOP + 1:HOP]
        out[a:a + len(f)] = np.log10((np.abs(np.fft.rfft(f * HANN, axis=1)) ** 2).astype(np.float32) @ MEL.T + 1e-6)
    return out


# ---------------------------------------------------------------- windows
def n_windows(frames): return max(1, (frames - FRAMES) // STEP + 1)


def raw_window(lm, i, real=None, shift=0):
    """Window i. real: number of real frames of a clip shorter than one window, which is then repeated."""
    if real: return np.resize(lm[:real].astype(np.float32), (FRAMES, BANDS))
    s = min(max(0, i * STEP + shift), max(0, len(lm) - FRAMES)); return lm[s:s + FRAMES].astype(np.float32)


def normalise(m):
    """As BirdNET-Go: remove the mean and spread, then the typical level of each band, keep 0 to 6."""
    sd = m.std()
    if sd == 0: return np.zeros_like(m)
    m = (m - m.mean()) / sd; return np.clip(m - np.median(m, 0, keepdims=True), 0, 6)


def select(row, lm):
    """Windows used in training: up to three loud ones, or up to six with annotated calls (BatSpot)."""
    n = n_windows(len(lm))
    if row['source'] == 'batspot':
        calls = B.batspot_calls(row['annotation']); s = np.arange(n) * STEP * HOP / SR
        count = np.array([sum(b < t + CLIP / SR and e > t for b, e in calls) for t in s]); k = 6
        order = [i for i in np.argsort(-count, kind='stable') if count[i] > 0]
    else:
        e = 10 * np.log10((10.0 ** lm[:, LOUD_BANDS].astype(np.float32)).sum(1) + 1e-12); e -= np.median(e); k = 3
        order = np.argsort(-np.array([np.percentile(e[i * STEP:i * STEP + FRAMES], 95) for i in range(n)]), kind='stable')
    pick = []
    for i in order:
        if all(abs(i - j) > 1 for j in pick): pick.append(int(i))
        if len(pick) == k: break
    return pick


def work(job):
    row, out = job
    try:
        x, rate = B.read_audio(row['path']); full = resample(x, rate, SR); d = {'full': log_mel(full)}
        if rate > 192000: d['cap192'] = log_mel(resample(x, rate, SR, cut=96000))
        B.save_npz(out, rate=rate, real_frames=0 if len(full) < NFFT else (len(full) - NFFT) // HOP + 1, **d); return None
    except Exception as ex: return f"{row['path']}: {ex}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--index', required=True); ap.add_argument('--out', required=True); ap.add_argument('--procs', type=int, default=3); a = ap.parse_args()
    from multiprocessing import Pool
    jobs = [(r, B.cache_path(a.out, r['sha256'])) for r in B.read_index(a.index)]; jobs = [j for j in jobs if not os.path.exists(j[1])]
    print(len(jobs), 'files to do', flush=True); t0 = time.time(); failed = 0
    with Pool(a.procs) as pool:
        for n, err in enumerate(pool.imap_unordered(work, jobs, chunksize=4), 1):
            if err: failed += 1; print('FAILED', err, flush=True)
            if n % 500 == 0: print(f'{n}/{len(jobs)}, {(len(jobs) - n) * (time.time() - t0) / n / 3600:.1f} h left', flush=True)
    print(f'done, {failed} files failed')


if __name__ == '__main__': main()
