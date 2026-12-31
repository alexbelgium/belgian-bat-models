"""Shared by both models: the 17 outputs, how labels become training targets, the loss, and reading the file list.

A label says that a bat is somewhere in a recording, not in which window. So the windows of one recording (one "bag")
are pooled into one score, and only that score is compared with the label.
"""
import collections, csv, os
import numpy as np

SPECIES_IN = ['Barbastella barbastellus', 'Eptesicus serotinus', 'Myotis bechsteinii', 'Myotis brandtii', 'Myotis dasycneme',
              'Myotis daubentonii', 'Myotis emarginatus', 'Myotis myotis', 'Myotis mystacinus', 'Myotis nattereri',
              'Nyctalus leisleri', 'Nyctalus noctula', 'Pipistrellus kuhlii', 'Pipistrellus nathusii',
              'Pipistrellus pipistrellus', 'Pipistrellus pygmaeus', 'Plecotus auritus', 'Plecotus austriacus',
              'Rhinolophus ferrumequinum', 'Rhinolophus hipposideros', 'Vespertilio murinus']
GROUPS = {'Myotis sp.': [s for s in SPECIES_IN if s.startswith('Myotis')],
          'Nyctaloid': ['Nyctalus leisleri', 'Nyctalus noctula', 'Eptesicus serotinus', 'Vespertilio murinus']}

# To tune the model to another area, start here.
MERGE = {'Myotis mystacinus/brandtii': ('Myotis mystacinus', 'Myotis brandtii')}  # one shared output
DROP = {'Myotis bechsteinii': 'Myotis sp.', 'Myotis dasycneme': 'Myotis sp.', 'Vespertilio murinus': 'Nyctaloid'}  # train as a group

MEMBER_OF = {s: out for out, members in MERGE.items() for s in members}
SPECIES = [MEMBER_OF.get(s, s) for s in SPECIES_IN if s not in DROP and (s not in MEMBER_OF or s == MERGE[MEMBER_OF[s]][0])]
K = len(SPECIES) + 1   # 17 bats + noise
NOISE = K - 1
OTHER_SPECIES_WEIGHT = 0.3   # "no" for the other species counts less: a second bat may be present
LOOSE_GROUPS = {'Myotis sp.', 'Nyctaloid', 'Myotis/Plecotus'}   # may hold a species that is not an output
LOOSE_GROUP_WEIGHT = 0.5
SHARPNESS = 5.0              # pooling: high = the strongest window decides
CV_ROLES = ['cv0', 'cv1', 'cv2', 'cv3']                 # scored in that fold, trained on in the other folds
TRAIN_ROLES = ['train'] + CV_ROLES + ['x' + r for r in CV_ROLES]   # xcvN: never scored, left out of training in fold N

COMMON_NAMES = {'Barbastella barbastellus': 'Western barbastelle', 'Eptesicus serotinus': 'Serotine',
                'Myotis daubentonii': "Daubenton's bat", 'Myotis emarginatus': "Geoffroy's bat",
                'Myotis myotis': 'Greater mouse-eared bat', 'Myotis mystacinus/brandtii': "Whiskered or Brandt's bat",
                'Myotis nattereri': "Natterer's bat", 'Nyctalus leisleri': 'Lesser noctule', 'Nyctalus noctula': 'Common noctule',
                'Pipistrellus kuhlii': "Kuhl's pipistrelle", 'Pipistrellus nathusii': "Nathusius' pipistrelle",
                'Pipistrellus pipistrellus': 'Common pipistrelle', 'Pipistrellus pygmaeus': 'Soprano pipistrelle',
                'Plecotus auritus': 'Brown long-eared bat', 'Plecotus austriacus': 'Grey long-eared bat',
                'Rhinolophus ferrumequinum': 'Greater horseshoe bat', 'Rhinolophus hipposideros': 'Lesser horseshoe bat'}


def label_lines():
    """BirdNET-Go label file: 'Genus species_Common name', without '/' because it ends up in file paths."""
    return [f"{s.split('/')[0]}_{COMMON_NAMES[s]}" for s in SPECIES]


# ---------------------------------------------------------------- file list
def _outputs(species):
    """The outputs a species stands for once MERGE and DROP are applied."""
    if species in MEMBER_OF: return [MEMBER_OF[species]]
    if species in DROP: return list(dict.fromkeys(o for c in GROUPS[DROP[species]] if c not in DROP for o in _outputs(c)))
    if species in SPECIES: return [species]
    raise SystemExit(f'{species!r} is not a known species')


def read_index(path):
    """Rows of index.csv with MERGE and DROP applied. label0 keeps the original label."""
    rows = []
    for r in csv.DictReader(open(path, encoding='utf-8', newline='')):
        r['label0'] = r['label']; cands = [c for c in r['cands'].split('|') if c]
        if r['kind'] == 'species':
            if r['label'] in DROP:
                r['kind'] = 'group'; r['cands'] = '|'.join(_outputs(r['label'])); r['label'] = DROP[r['label']]
            else:
                r['label'] = r['cands'] = _outputs(r['label'])[0]
        elif r['kind'] == 'multi':   # several species, all present: 'a|b;c' = (a or b) and c
            parts = [list(dict.fromkeys(o for c in p.split('|') for o in _outputs(c))) for p in r['parts'].split(';')]
            r['parts'] = ';'.join('|'.join(p) for p in parts); r['cands'] = '|'.join(dict.fromkeys(o for p in parts for o in p))
        elif r['kind'] == 'group' and cands:
            outs = list(dict.fromkeys(o for c in cands for o in _outputs(c))); r['cands'] = '|'.join(outs)
            if all(c in MEMBER_OF for c in cands) and len(outs) == 1: r['kind'] = 'species'; r['label'] = outs[0]
        rows.append(r)
    return rows


# ---------------------------------------------------------------- targets
def targets(rows, train_files):
    """What the model is taught for each file: (target, weight of each output, group members, group weight, file weight).

    species   that species yes; other species no at 0.3; noise no
    group     at least one member; nothing about which one; species outside it no at 0.3; noise no
    multi     every named species yes
    noise     no bat
    negative  a bat that is not an output: no output should respond
    """
    n = len(rows); T = np.zeros((n, K), np.float32); M = np.zeros((n, K), np.float32)
    A = np.zeros((n, K), bool); group_w = np.zeros(n, np.float32); bucket = []
    for i, r in enumerate(rows):
        kind = r['kind']; cands = [SPECIES.index(c) for c in r['cands'].split('|') if c]
        if kind in ('species', 'multi') or (kind == 'group' and cands): M[i, :NOISE] = OTHER_SPECIES_WEIGHT
        if kind in ('species', 'multi', 'group'): M[i, NOISE] = 1
        if kind == 'species':
            T[i, cands[0]] = M[i, cands[0]] = 1; bucket.append(r['label'])
        elif kind == 'group':
            if cands: M[i, cands] = 0; A[i, cands] = True; group_w[i] = LOOSE_GROUP_WEIGHT if r['label'] in LOOSE_GROUPS else 1
            bucket.append('group:' + r['label'])
        elif kind == 'multi':
            parts = [[SPECIES.index(c) for c in p.split('|')] for p in r['parts'].split(';')]; names = r['label0'].split(' + ')
            sure = {p[0] for p in parts if len(p) == 1}
            bucket.append(next((SPECIES[p[0]] for p in parts if len(p) == 1), 'group:' + names[0]))
            groups = [(p, nm) for p, nm in zip(parts, names) if len(p) > 1 and not sure & set(p)]
            if len(groups) > 1: raise SystemExit(f"{r['sha256']}: only one uncertain part per file is supported")
            for p, nm in groups: M[i, p] = 0; A[i, p] = True; group_w[i] = LOOSE_GROUP_WEIGHT if nm in LOOSE_GROUPS else 1
            for c in sure: T[i, c] = M[i, c] = 1
        elif kind == 'noise':
            M[i] = 1; T[i, NOISE] = 1; bucket.append('noise')
        elif kind == 'negative':
            M[i] = 1; bucket.append('negative')
        else: raise SystemExit(f"{r['sha256']}: unknown kind {kind!r}")
    # source weight x 1/sqrt(files of that class), counted on the training files only
    count = collections.Counter(bucket[int(i)] for i in train_files)
    file_w = np.array([float(r['weight']) for r in rows], np.float32)
    file_w = file_w * np.array([1 / np.sqrt(max(count[b], 1)) for b in bucket], np.float32); file_w *= n / file_w.sum()
    return T, M, A, group_w, file_w


def pooled_loss(z, n_windows, T, M, A, group_w):
    """Loss of each bag. z: [bags, windows, outputs], padded with a very low value; n_windows: real windows per bag."""
    import torch
    zp = (torch.logsumexp(SHARPNESS * z, 1) - torch.log(n_windows)[:, None]) / SHARPNESS
    loss = torch.nn.functional.binary_cross_entropy_with_logits(zp, T, weight=M, reduction='none').sum(1)
    if A.any():   # "at least one of the group": -log(1 - product of (1 - p))
        s = -(torch.nn.functional.softplus(zp) * A).sum(1); at_least_one = -torch.log(-torch.expm1(s.clamp(max=-1e-30)))
        loss = loss + group_w * torch.where(A.any(1), at_least_one, torch.zeros_like(at_least_one))
    return loss


# ---------------------------------------------------------------- audio
def read_audio(path, max_seconds=30.0):
    """First channel, real sampling rate, at most 30 s. A header below 100 kHz is ASSUMED to mean 10x time expansion."""
    import io, wave, soundfile as sf
    data = open(path, 'rb').read()   # from bytes: some files have a wrong extension
    try:
        x, header = sf.read(io.BytesIO(data), dtype='float32', always_2d=True); x = x[:, 0]
    except sf.LibsndfileError:       # some WAV files have a damaged ending that only the standard reader accepts
        with wave.open(io.BytesIO(data)) as w:
            if w.getsampwidth() != 2: raise
            header = w.getframerate(); ch = w.getnchannels()
            x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, ch)[:, 0].astype(np.float32) / 32768
    rate = header * 10 if header < 100000 else header
    return x[:int(max_seconds * rate)], rate


def batspot_calls(path):
    """(begin, end) in seconds of the annotated calls of a BatSpot recording (Raven selection table)."""
    lines = open(path, encoding='utf-8', errors='replace').read().splitlines(); head = lines[0].split('\t')
    b, e = head.index('Begin Time (s)'), head.index('End Time (s)')
    return [(float(p[b]), float(p[e])) for p in (l.split('\t') for l in lines[1:]) if len(p) > e and p[b]]


def save_npz(path, **arrays):
    """Write completely or not at all, so that an interrupted run can be resumed."""
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True); tmp = path + '.tmp.npz'; np.savez(tmp, **arrays); os.replace(tmp, path)


def require_files(rows, folder, allow_missing):
    """Stop when prepared files are missing, instead of quietly training on fewer recordings."""
    lost = [r['path'] for r in rows if not os.path.exists(cache_path(folder, r['sha256']))]
    if not lost: return
    print(f'{len(lost)} of {len(rows)} files are missing from {folder}, for example {lost[0]}', flush=True)
    if not allow_missing: raise SystemExit('Finish or repeat the previous step, or add --allow-missing to continue without them.')


def cache_path(folder, sha): return os.path.join(folder, sha[:2], sha + '.npz')
