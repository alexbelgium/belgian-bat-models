"""BSG-BAT Belgium, step 4. Write the ONNX model and label file for BirdNET-Go, and check that they give the same scores.

  python bsg_export.py --checkpoint work/bsg/final_full/final0_ep3.pt --mel work/bsg/mel --out work/bsg/export

Input 'spectrogram': [batch, 1, 512, 128], already normalised as in bsg_mel.normalise. Output 'logits': 17 bats, then Background.
"""
import argparse, glob, os
import numpy as np, torch
import batlib as B, bsg_mel as M
from bsg_train import BSG


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--checkpoint', required=True); ap.add_argument('--mel', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--name', default='BSG-BAT-MyArea'); a = ap.parse_args(); import onnxruntime as ort
    net = BSG(B.K); net.load_state_dict(torch.load(a.checkpoint, map_location='cpu', weights_only=True)); net.eval()
    os.makedirs(a.out, exist_ok=True); path = f'{a.out}/{a.name}_fp32.onnx'
    torch.onnx.export(net, torch.zeros(1, 1, M.FRAMES, M.BANDS), path, input_names=['spectrogram'], output_names=['logits'], opset_version=17,
                      dynamic_axes={'spectrogram': {0: 'batch'}, 'logits': {0: 'batch'}}, dynamo=False)
    X = np.stack([M.normalise(M.raw_window(np.load(p)['full'], 0)) for p in sorted(glob.glob(f'{a.mel}/*/*.npz'))[:200]])[:, None].astype(np.float32)
    sess = ort.InferenceSession(path, providers=['CPUExecutionProvider']); got = np.concatenate([sess.run(None, {'spectrogram': X[i:i + 8]})[0] for i in range(0, len(X), 8)])
    with torch.no_grad(): ref = torch.cat([net(torch.from_numpy(X[i:i + 8])) for i in range(0, len(X), 8)]).numpy()
    diff = np.abs(got - ref).max(); print(f'{len(X)} windows: largest difference {diff:.1e}')
    if not diff <= 1e-4: raise SystemExit('the ONNX file does not match the trained model')
    with open(f'{a.out}/{a.name}_fp32_Labels.txt', 'w', encoding='utf-8', newline='\n') as f: f.write('\n'.join(B.label_lines() + ['Background']) + '\n')
    print('written', path)


if __name__ == '__main__': main()
