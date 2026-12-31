# BattyBirdNET-Belgium

[Back to the story](../README.md)

*Chapter 3, first route: a bird model that listens to bats.* The aim was a model for Belgian bats that BirdNET-Go could run live on a small home computer.

Current version: **build 10**, published 23 December 2026. [Model and model card](https://huggingface.co/alexbelgium/BattyBirdNET-Belgium).

## The idea

BirdNET was trained on birds. BattyBirdNET, by R. D. Zinck, showed that its internal representation is also useful for bats if ultrasound is played slowly enough. This project keeps that design and trains only the last, small part on data chosen for Belgium.

This choice was practical. The BirdNET part is unchanged and already supported by BirdNET-Go. The part being trained is small enough to retrain on an ordinary computer.

## From sound to species

1. The recording is resampled to 256 kHz.
2. It is cut into windows of 0.5625 s (144,000 samples).
3. Each window is given to BirdNET v2.4 as if it were 3 s of sound at 48 kHz. This slows it down 5.33 times, so calls at 15 to 120 kHz become 2.8 to 22.5 kHz.
4. BirdNET returns 1,024 numbers describing the window. BirdNET itself is frozen.
5. The Belgian classifier turns these numbers into 17 independent raw scores (logits). BirdNET-Go converts each to a value from 0 to 1 with a sigmoid.
6. A detection is reported when a score reaches the threshold. The recommended value is **0.5**.

Scores are not calibrated probabilities: 0.8 does not mean "80 % sure".

## The 17 outputs

*Barbastella barbastellus*, *Eptesicus serotinus*, *Myotis daubentonii*, *M. emarginatus*, *M. myotis*, *M. mystacinus/brandtii* (one output), *M. nattereri*, *Nyctalus leisleri*, *N. noctula*, *Pipistrellus kuhlii*, *P. nathusii*, *P. pipistrellus*, *P. pygmaeus*, *Plecotus auritus*, *P. austriacus*, *Rhinolophus ferrumequinum*, *R. hipposideros*.

| Species | Treatment | Reason |
|---|---|---|
| *M. brandtii* and *M. mystacinus* | One shared output | Very similar calls; only 5 *M. brandtii* files in the first test set |
| *M. bechsteinii*, *M. dasycneme*, *Vespertilio murinus* | Not outputs. They train as "a *Myotis*" or "a nyctaloid" | 1, 1 and 2 files in the first test set, too few to validate |
| *E. nilssonii*, *Hypsugo savii*, *M. alcathoe* | Not outputs. Used as examples where no output should respond | Rare in or absent from Belgium, or too few files |
| *Tadarida teniotis*, *Miniopterus schreibersii*, *R. euryale*, *M. crypticus* | Never used | Author's choice, outside the Belgian scope |
| *R. mehelyi*, *R. blasii*, *M. capaccinii*, *P. maderensis* | Never used, not even as negatives | They resemble a Belgian species, which the model could learn to suppress |

A noise output is used in training and removed from the published file. Since each score is independent, removing it does not change the bat scores.

## Preparing the training examples

- **First 30 seconds** of each file.
- **Bat files:** the three non-adjacent windows with the most energy between 15 and 120 kHz. This picks loud windows, not verified calls.
- **BatSpot files:** up to six windows, chosen where the dataset's call annotations are.
- **Noise files:** every window, since build 9.
- **Loudness:** each training example gets its own random gain between −10 and +6 dB.
- **Simulated 192 kHz version:** files recorded above 192 kHz are used twice, once as they are and once reduced to 192 kHz, the rate of the garden recorder. Such a recorder captures nothing above 96 kHz.

## Training

**One recording, one example.** (A recording also used in a simulated 192 kHz version counts as two examples.) A label says that a bat is somewhere in the file, not in which window. The windows of a file are therefore pooled into one score that is dominated by the strongest windows (a normalised log-sum-exp, sharpness 5). This is called multiple-instance learning.

**Uncertain labels are kept as uncertain.**

| Label | What the model is taught |
|---|---|
| One species | That species yes. Other species no, at 0.3 of the normal weight, since another bat may be present |
| A group, such as *Myotis* sp. | At least one member of the group. Nothing about which one |
| Several species confirmed together | Every named species yes |
| A list of possible species | At least one of them |
| Noise | No bat |

Groups that may contain a species outside the 17 outputs have half weight.

**Balance.** Files of a class are weighted by 1/√(number of files), so common species do not dominate completely. Each source also has a trust weight, given in [data sources](data-sources.md).

**The classifier itself.** Build 10 averages two parts:

- six small neural networks with different random starts (1,024 inputs, 256 hidden units, dropout 0.5, weight decay 0.001, 20 epochs, AdamW);
- one linear classifier trained on the same BirdNET numbers (C = 0.0003).

The result is `(mean of the six networks + linear classifier) / 2`, computed before the final sigmoid. The network settings came from a comparison of six configurations by cross-validation. All parts are merged into a single ONNX file. On about 20,000 windows of build 9 the exported file and the original gave the same decisions; build 10's export differed by at most 0.000015 in raw score.

## What each version changed

| Build | Date (Dec 2026) | Change | Published? |
|---|---|---|---|
| 1 | 3 | First model | No. A review found 291 training files had never been read |
| 2 | 3 | Reading error fixed | Superseded |
| 3 | 4 | 17 outputs instead of 21; a threshold per species | Yes, replaced the same day |
| 4 | 4 | More BioSonic-checked data; single threshold restored | Yes |
| 5 | 5 | Different base network (BirdNET+ v3.0.1) | No. Slightly better, but about 5.7 times the computing cost |
| 6 | 5 | Build 4 recipe with corrected labels | Yes, on 7 December |
| 7 | 7 | Average with the linear classifier | No. Failed its test rule on garden bats |
| 8 | 16 | Build 7 recipe plus 172 checked garden recordings | Yes |
| 9 | 21 | All noise windows used, more data, six networks | Yes |
| 10 | 23 | Noise labels cleaned, Leisler labels restored, 25 nights reserved | Yes |

The two ideas that helped most:

- **Learning noise as whole recordings (build 9).** Using every window of a noise file as one example makes the training concentrate on the noise that most resembles a bat. In cross-validation, false alarms at 0.5 fell from 6.9 % to 4.2 % of noise files.
- **More data (build 9).** Adding the 1,795 former test files and 1,350 new ones, not all Belgian, raised the species score by 2.9 points at the 5 % noise target (95 % interval +0.9 to +5.3). This was measured before the last label updates of 21 December. Most of that gain also appeared with the former test files alone.

Restoring the Leisler labels in build 10 had a cost: correct DaSA serotines fell from 606 to 590 of 669, and to 585 after the noise was cleaned, while Leisler's bat hardly changed (206 to 207 of 371).

Build 10 is a more modest step. It corrected an error in the project's own data: 82 garden clips used as "noise" in build 9 were suspected of containing bats or social calls. See [data quality](data-quality.md#errors-found-and-corrected).

## Computing cost

On an Intel N150, a low-power processor, one window takes about 80 ms on one thread for build 10, measured while the machine was busy. An earlier measurement on the same network gave 50.5 ms. At 50 % overlap there are 3.56 windows per second of sound, so this is about 0.18 to 0.28 s of one core per second of sound. BirdNET accounts for almost all of it; the Belgian classifier takes under 1 ms.

## Known weaknesses

- Leisler's bat is sometimes called serotine: 68 of 178 files at three sites with disputed labels, but 9 of 155 elsewhere. See [open questions](open-questions.md).
- *P. austriacus* is almost never identified correctly, and *M. emarginatus* in under half of files.
- *P. kuhlii* is effectively untested.
- *R. ferrumequinum* and *M. myotis* are right in under half of files.
- Social calls are only taught for pipistrelles, and only at group level. Those of other species may be missed or misnamed.
- Performance outside north-west Europe is unknown.
