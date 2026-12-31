# Training scripts

These scripts redo the training of [BattyBirdNET-Belgium build 10](../docs/battybirdnet-belgium.md) and [BSG-BAT Belgium v2](../docs/bsg-bat-belgium.md), or train a model for another area. They are shortened versions of the scripts that were really used, without the paths and side experiments of the original project.

You will not get exactly the published models. My garden recordings are not public: about 2,600 of the 25,745 files behind build 10. The files are also read in another order, which changes the random draws. Without your own recordings, you can test the method but not the tuning to one garden.

## What you need

- Python, then `pip install -r requirements.txt`. Only tested with Python 3.13 on Linux. For a graphics card, install the matching version of PyTorch first, from [pytorch.org](https://pytorch.org/get-started/locally/).
- The recordings. [`data/recordings.csv`](../data/recordings.csv) gives the address and checksum of each one. There is no download script: each site has its own rules, and some files come inside large archives.
- For BattyBirdNET: the BirdNET v2.4 embedding model, `birdnet-v2.4-embeddings-fp32-dfttrunc.onnx`, from [tphakala/BattyBirdNET-onnx](https://huggingface.co/tphakala/BattyBirdNET-onnx). SHA-256 starts with `b91139d3c63d55d7`. A normal computer is enough.
- For BSG-BAT: the [BSG-BAT v0.21 package](https://doi.org/10.5281/zenodo.15495676), unzipped, about 40 GB of free space, and preferably a graphics card.

Check the licence of each recording and of both starting models before you share a model trained with them.

## BattyBirdNET

```bash
python make_index.py  --model b10 --audio AUDIO --out work/b10/index.csv
python batty_embed.py --index work/b10/index.csv --birdnet birdnet-v2.4-embeddings-fp32-dfttrunc.onnx --out work/b10
python batty_train.py cv    --index work/b10/index.csv --work work/b10
python evaluate.py    --index work/b10/index.csv work/b10/oof.npz
python batty_train.py final --index work/b10/index.csv --work work/b10
python batty_export.py --work work/b10 --out work/b10/export
```

To add your own recordings, give `--extra my_recordings.csv` to `make_index.py`. The columns are explained by `python make_index.py --help`.

## BSG-BAT

```bash
python make_index.py --model bsg_v2 --audio AUDIO --out work/bsg/index.csv
python bsg_mel.py    --index work/bsg/index.csv --out work/bsg/mel

# cross-validation: last layers first, then the whole network
python bsg_train.py cv --stage last --name last --seed 0 --epochs-run 2 --index work/bsg/index.csv --work work/bsg --bsg BSG
python bsg_train.py cv --stage full --name full --seed 1 --init last/ep1 --index work/bsg/index.csv --work work/bsg --bsg BSG
python evaluate.py --index work/bsg/index.csv work/bsg/full/oof_ep3.npz

# final model, stopped after the epoch chosen above (epochs count from 0; v2 used epoch 3)
python bsg_train.py final --stage last --name final_last --seed 0 --epochs-run 2 --index work/bsg/index.csv --work work/bsg --bsg BSG
python bsg_train.py final --stage full --name final_full --seed 1 --epochs-run 4 --init final_last/ep1 --index work/bsg/index.csv --work work/bsg --bsg BSG
python bsg_export.py --checkpoint work/bsg/final_full/final0_ep3.pt --mel work/bsg/mel --out work/bsg/export
```

For v2, I also used my own recordings (`--extra`), with `--background 0.5 --own-weight 2` in both `--stage full` commands. `--background` mixes in noise from your own recorder and needs your own noise files at 192 kHz. With enough of them, `evaluate.py --noise own` sets the threshold on your recorder only.

## For another area

1. Edit the species in `batlib.py`: `SPECIES_IN`, `GROUPS`, `MERGE`, `DROP` and `COMMON_NAMES`.
2. Replace `data/recordings.csv`, or give all your files with `--extra`. Files given that way are treated as recordings of your own microphone.
3. Keep all recordings of one site, or of one month at one site, in the same fold. Otherwise the results look better than they are.
4. Set some nights of your own recorder aside, never train on them, and write down what counts as a success before you look.

## Good to know

- `evaluate.py` measures cross-validation, not the final model. Check the final model on nights it has never seen.
- A sound file whose header says less than 100 kHz is assumed to be slowed down ten times. This is wrong for ordinary recordings at 48 or 96 kHz: do not include them.
- `bsg_train.py` keeps a known error of v2 in the background mixing, described at the top of the file.
- A stopped run continues where it was, if nothing changed. `--allow-missing` trains even if some recordings could not be prepared.
- `index.csv` and the result files contain your folder names, dates and file checksums. Look at them before you share them.
- `model.pkl` and the `*_state.pt` files can run code when opened. Only open those you made yourself.

## What was checked

- On sampled recordings, the sound windows and spectrograms are identical to those of the original scripts.
- The labels, weights and roles in `recordings.csv` match the lists used for training, for all 23,113 public files of build 10 and all 20,465 of BSG-BAT Belgium v2.
- The published build 10 weights, exported with `batty_export.py`, give the same scores as the published file.
- On made-up data, training gives exactly the same networks as the original code: a few steps for BattyBirdNET, two passes for BSG-BAT with background mixing.
- `evaluate.py` gives the same rates as the original evaluation on stored results.
- Both chains run from start to finish on 80 made-up sounds.

**Not checked:** no model was trained again on the real recordings with these versions, and BSG-BAT training was not run on a graphics card.

## Licence of the scripts

[MIT](LICENSE). It covers the code in this folder only, not the recordings, the starting models or the models trained from them.
