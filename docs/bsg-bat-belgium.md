# BSG-BAT Belgium

[Back to the story](../README.md)

*Chapter 3, second route: a network made for bats.* Would a network designed for bats do better than a bird model, once adapted to the same area?

Current version: **v2**, published 17 December 2026, experimental. [Model and model card](https://huggingface.co/alexbelgium/BSG-BAT-Belgium).

## The idea

BSG-BAT is a neural network trained directly on bat calls by a team led by the University of Helsinki ([model](https://doi.org/10.5281/zenodo.15495676), CC BY 4.0; described in Meramo et al., *Methods in Ecology and Evolution* 17(3), 718–726). It knows 21 European species. The aim here was to adapt it to Belgian recordings and to the recorder used at home.

It differs from [BattyBirdNET-Belgium](battybirdnet-belgium.md) in two ways: it was designed for bats rather than birds, and the network itself is retrained here, while BattyBirdNET-Belgium leaves BirdNET unchanged and trains only a small classifier on top. It could therefore make different mistakes and serve as a second opinion.

## From sound to species

1. The recording is resampled to 384 kHz.
2. It is turned into a spectrogram with 128 frequency bands between 9 and 150 kHz, spaced on the mel scale, with power on a logarithmic scale.
3. A window of 512 time steps covers about 1.02 s. A new window starts every 0.5 s.
4. Each window is normalised, and the typical level of each band is subtracted. This removes steady tones and most loudness differences.
5. Six convolution layers and three dense layers (20.8 million parameters) give 17 bat scores plus a background score.

BirdNET-Go computes the spectrogram slightly differently from the original BSG-BAT software. On 50 clips, the original network gave the same best species in 80 % of files with the two methods, and the same "bat or no bat" answer in 96 %. The Belgian version was trained with a copy of BirdNET-Go's method, so that training resembles real use.

## How it was adapted

### Step 1: is it worth it?

First, the original network was frozen and only a new last part was trained, on a normal processor. This took the place of an expensive graphics-card run.

- With noise taught window by window, the result was clearly worse than BattyBirdNET build 6: 11 to 14 points fewer bat files detected at the same noise level.
- With each noise recording taught as **one example**, the gap fell to 1 to 2 points.

That second result justified full training. There, eight windows of each noise recording are drawn at random at each pass, to limit computing time. It was later carried over to BattyBirdNET build 9.

### Step 2: retraining the network

Training used one home graphics card (GTX 1050 Ti), starting from the original weights:

1. The last layer was replaced to match the Belgian species, copying what the original knew about shared species.
2. The last two convolution layers and the dense layers were trained for two epochs.
3. All layers were trained, with a much lower learning rate for the first ones (0.00001) than for the last (0.0003), to preserve what they had learned.

The label rules (groups, several species, weights, pooling) are those of [BattyBirdNET-Belgium](battybirdnet-belgium.md#training). Recordings from the garden counted double, and ChiroVox recordings had a weight of 0.25.

### Step 3: choosing when to stop

Training too long can harm performance. The rule for v1 was written before its results were seen: take the earliest epoch within one point of the best on 192 kHz garden recordings, at a 3 % false-alarm target, with minimum conditions on detection and on other sites. It selected the second epoch.

## v1 and v2

**v1** (16 December) used the steps above.

**v2** (17 December) added:

- 172 checked garden recordings, and corrections to 37 labels;
- **recorder background.** In half of the suitable training examples, background noise from the garden recorder was mixed into recordings from other sources. The aim was to teach the network to ignore that recorder's own sounds.

Two weaknesses of v2 should be known:

- **The stopping rule selected no epoch.** Detection was 93 to 94 %, below the 95 % condition. On the older set of files, which could be compared fairly with v1, the same rule allowed the fourth epoch, and the author chose it. This is a documented departure from the rule.
- **The mixing code had an error**, found after training. A small constant was added twice, which raised empty frequency bands and made the noise level lower than intended.

## Why there is no v3

v3 corrected the mixing and added 11 garden clips that v2 had wrongly called long-eared bats. The rule was fixed beforehand: at least 1.5 points better than v2 on garden species, and no fewer correct serotines.

| Version | Garden species score | Correct serotines | Garden false alarms |
|---|---|---|---|
| **v2** | **84.1 %** | 31 of 55 | 4.5 % |
| v3, corrected mixing | 81.9 % | 30 of 55 | 3.5 % |
| Control, no mixing | 79.3 % | 30 of 55 | 3.1 % |
| v3b, corrected mixing at v2's nominal level | 81.9 % | 31 of 55 | 3.1 % |

Cross-validation on 7,595 files, one random start each, threshold aiming at 3 % garden noise. The 55 serotine files come from only about 15 events, some of their labels are disputed, and parti-coloured bats are counted as serotine. Most garden labels come from BioSonic alone, so the garden columns largely measure agreement with it.

None passed, so **v2 was kept**. This does not show that v2 identifies species better. On the main garden fold, all versions recognised almost the same number of files (265 or 266) when the threshold was ignored. v2 let more noise through there (7.4 % against about 4 %), which worked like a looser threshold.

## Compared with BattyBirdNET-Belgium

Cross-validation on the same 7,584 files (BattyBirdNET build 9):

| | Garden species score, 3 % noise target | Garden serotines | All sites, 5 % noise target |
|---|---|---|---|
| BattyBirdNET build 9 | 96.3 % | 52 of 55 | 71.6 % |
| BSG-BAT Belgium v2 | 84.1 % | 31 of 55 | 68.2 % |
| Average of both | 94.7 % | 47 of 55 | 72.3 % |
| Build 9, with BSG-BAT for horseshoe bats | 96.2 % | 52 of 55 | 75.3 % |

- At the garden target, the false alarms actually obtained were 3.0 % for build 9 and 4.3 % for v2.
- Its clearest advantage is the **greater horseshoe bat**: in cross-validation, 99 % of 76 files against 43 % for build 9. There is no garden recording of this species, so this is untested there.
- Its main weakness is the **serotine** on the garden recorder, often called Leisler's bat. On DaSA recordings it does well (616 of 669). The difficulty therefore seems linked to that recorder or its sounds, but the cause is not proven.
- Requiring both models to agree loses many real detections.

The combinations are measurements only. None is used in a published model.

## Thresholds and cost

| Threshold | Set for |
|---|---|
| 0.87 | 5 % false alarms on all cross-validation noise files |
| 0.83 | 3 % false alarms on garden noise files. Unstable: 0.58 to 0.84 depending on the files left out |

These were set on the cross-validation models and carried over to the final one. The targets themselves were not checked on it. In a later offline check, the final v2 gave 4 false alarms on 84 selected noise clips, at both thresholds.

They apply to whole files, scored over their first 30 seconds. Live use is different: 7 of 13 verified false detections in live use would still exceed 0.87.

The original network takes 66.9 ms per window on an Intel N150, or 0.13 s of one core per second of sound. v2 has the same structure apart from its last layer. Its own cost on that processor was not measured, and sound preparation is not included.

## Known weaknesses

- Serotine and Leisler's bat are confused on the garden recorder.
- In live use, v2 reported long-eared bats on recorder noise. Offline tests do not reproduce most of these, possibly because windows start at other moments or because the two spectrogram programs differ. Offline false-alarm figures are probably too favourable.
- *P. austriacus* is very weak.
- The garden score covers only four species: *P. pipistrellus*, *P. nathusii*, *E. serotinus* and *N. noctula*.
- Each version was trained with one random start, so small differences between versions mean little.
