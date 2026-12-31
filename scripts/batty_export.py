"""BattyBirdNET-Belgium, step 4. Write the ONNX model and label file for BirdNET-Go, and check that they give the same scores.

  python batty_export.py --work work/b10 --out work/b10/export

Input: [batch, 1024] BirdNET v2.4 numbers. Output: 17 raw scores; BirdNET-Go applies the sigmoid. The noise output is only
used in training and is left out, which does not change the others.
"""
import argparse, glob, os, pickle
import numpy as np
import batlib as B
from batty_train import LIMIT, predict


def write_onnx(model, path, n_out=B.NOISE):
    import onnx
    from onnx import TensorProto, helper, numpy_helper
    # the networks are merged into one: hidden units side by side, scaling folded into the first layer
    W1, b1, W2, b2, n = [], [], [], 0, len(model['nets'])
    for net in model['nets']:
        w = net['net.0.weight'].T; W1.append(w / model['sd'][:, None]); b1.append(net['net.0.bias'] - (model['mean'] / model['sd']) @ w)
        W2.append(net['net.3.weight'].T / n); b2 = b2 + net['net.3.bias'] / n
    L = model['linear']; m = len(L['classes']); hide_self = np.zeros((m, m), np.float32); np.fill_diagonal(hide_self, -1e9)
    place = np.zeros((m, B.K), np.float32); floor = np.full(B.K, -LIMIT, np.float32)
    for j, c in enumerate(L['classes']): place[j, c] = 1; floor[c] = 0
    f32 = lambda x: np.asarray(x, np.float32)
    const = dict(W1=f32(np.concatenate(W1, 1)), b1=f32(np.concatenate(b1)), W2=f32(np.concatenate(W2))[:, :n_out], b2=f32(b2)[:n_out], mean=f32(L['mean']),
                 scale=f32(L['scale']), Wl=f32(L['coef'].T), bl=f32(L['intercept']), hide=hide_self, axis=np.array([1], np.int64),
                 place=place[:, :n_out], floor=floor[:n_out], lo=f32(-LIMIT), hi=f32(LIMIT), half=f32(0.5))
    N = helper.make_node
    nodes = [N('Gemm', ['input', 'W1', 'b1'], ['h']), N('Relu', ['h'], ['r']), N('Gemm', ['r', 'W2', 'b2'], ['nets']),
             N('Sub', ['input', 'mean'], ['xc']), N('Div', ['xc', 'scale'], ['xs']), N('Gemm', ['xs', 'Wl', 'bl'], ['z']),
             N('Unsqueeze', ['z', 'axis'], ['zu']), N('Add', ['zu', 'hide'], ['zo']), N('ReduceLogSumExp', ['zo'], ['others'], axes=[2], keepdims=0),
             N('Sub', ['z', 'others'], ['lg']), N('Clip', ['lg', 'lo', 'hi'], ['lc']), N('Gemm', ['lc', 'place', 'floor'], ['linear']),
             N('Add', ['nets', 'linear'], ['sum']), N('Mul', ['sum', 'half'], ['output'])]
    io = lambda name, d: helper.make_tensor_value_info(name, TensorProto.FLOAT, ['batch', d])
    g = helper.make_graph(nodes, 'battybirdnet_head', [io('input', 1024)], [io('output', n_out)], [numpy_helper.from_array(np.asarray(v), k) for k, v in const.items()])
    mod = helper.make_model(g, opset_imports=[helper.make_opsetid('', 13)]); mod.ir_version = 8; onnx.checker.check_model(mod); onnx.save(mod, path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--work', required=True); ap.add_argument('--out', required=True); ap.add_argument('--name', default='BattyBirdNET-MyArea-256kHz')
    a = ap.parse_args(); import onnxruntime as ort
    with open(f'{a.work}/model.pkl', 'rb') as f: model = pickle.load(f)   # only open model.pkl files that you made yourself
    os.makedirs(a.out, exist_ok=True); path = f'{a.out}/{a.name}_fp32.onnx'; write_onnx(model, path)
    X = np.concatenate([np.load(p)['emb'] for p in sorted(glob.glob(f'{a.work}/selected/*/*.npz'))[:4000]]).astype(np.float32)
    got = ort.InferenceSession(path, providers=['CPUExecutionProvider']).run(None, {'input': X})[0]; ref = predict(model, X)[:, :B.NOISE]
    diff = np.abs(got - ref).max(); flips = int(((got > 0) != (ref > 0)).sum()); print(f'{len(X)} windows: largest difference {diff:.1e}, decisions changed at 0.5: {flips}')
    if not diff <= 1e-4: raise SystemExit('the ONNX file does not match the trained model')
    with open(f'{a.out}/{a.name}_Labels.txt', 'w', encoding='utf-8', newline='\n') as f: f.write('\n'.join(B.label_lines()) + '\n')
    print('written', path)


if __name__ == '__main__': main()
