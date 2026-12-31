# Evaluation

[Back to the story](../README.md)

*Chapter 4: trying to prove it wrong.* A model tuned to one area can look good for the wrong reasons. This page explains how that was tested.

## Words used

| Term | Meaning |
|---|---|
| **Species score** (macro top-1) | For each species, the share of files where the right species has the highest score and reaches the threshold. Then the average over species, so rare ones count as much as common ones |
| **Bat detected** | Share of bat files where any bat score reaches the threshold |
| **False alarm** | Share of noise *files* where any bat score reaches the threshold. This is not a number per night |
| **Average precision** (AP) | Quality of the ranking of scores, without choosing a threshold |
| **95 % interval** | Range obtained by redrawing whole sites and months many times. It covers variation between places, not all label errors |
| **Point** | A difference between two percentages |

Only species with at least five files count in the species score. A file's score is the highest over all its windows in the first 30 s.

## Keeping test data apart

Two recordings from one place on one night may hold the same bat and the same background. Splitting them at random would let a model recognise the place rather than the species. So:

- DaSA places less than 1 km apart form one site and are never divided;
- garden recordings are grouped by month. They all come from the same place, so garden scores do not show performance at a new site;
- a seven-day gap was left around the garden months of the first test set;
- only human-checked DaSA files and garden files are used for scoring. Other sources only train;
- files from other sources that share a scored site are not used to train the model that scores it.

**Cross-validation.** Sites and months are divided into four parts. Four models are trained, each without one part, and score the part they did not see. The published model is then trained on everything. Cross-validation thus tests the recipe, not the exact published file.

**Comparing at equal noise.** A model can detect more bats simply by being less strict. Where stated, thresholds are set to aim at 5 % or 3 % false alarms, using only the other parts of the data. The rate actually obtained can differ: for the cleaned model below it was 5.1 % and 4.1 %.

**Rules before results.** From build 7 on, pass conditions were generally written before a run, and a failure normally meant keeping the previous version. Departures are listed in the [experiment log](experiments.md#departures-from-the-rules).

## The first test set

Before build 1, 2,298 files were set aside: 2,031 from 63 DaSA site groups and 267 from the garden (April 2025 to April 2026).

Build 6 at threshold 0.5, on 62 site groups, without the [disputed site](data-quality.md#one-dasa-site-with-458-serotine-labels):

| Model | Bat detected | Species score | False alarms |
|---|---:|---:|---:|
| **BattyBirdNET-Belgium build 6** (0.5) | 93 % | 79 % | 7 % |
| BattyBirdNET Bavaria (0.7) | 74 % | 47 % | 17 % |
| BatSpot (0.5) | 88 % | 47 % | 67 % |
| Original BSG-BAT (0.9) | 68 % | 38 % | 13 % |

With the disputed site included (all 63 groups):

| Model | Bat detected | Species score | False alarms |
|---|---:|---:|---:|
| **BattyBirdNET-Belgium build 6** (0.5) | 74 % | 72 % | 9 % |
| BattyBirdNET Bavaria (0.7) | 59 % | 42 % | 19 % |
| BatSpot (0.5) | 92 % | 41 % | 68 % |
| Original BSG-BAT (0.9) | 55 % | 32 % | 15 % |

Garden part of the same test:

| Model | Bat detected | Species score | False alarms |
|---|---:|---:|---:|
| **BattyBirdNET-Belgium build 6** (0.5) | 97 % | 97 % | 10 % |
| BattyBirdNET Bavaria (0.7) | 92 % | 63 % | 48 % |
| BatSpot (0.5) | 82 % | 80 % | 20 % |
| Original BSG-BAT (0.9) | 37 % | 16 % | 10 % |

The garden score covers only four species. Its clips had been saved because a detector reacted, and the labels, including those of all 100 noise clips, come from BioSonic.

Read these tables with care:

- The other models were not made for Belgium. A species they do not know counts as an error, which explains part of the gap.
- Each is shown at one usual threshold, not at equal noise. BatSpot and BSG-BAT ran through re-written sound processing, not their original software. These are not official results for those models.
- The disputed site was set aside after the results were seen.

**This test set is no longer independent.** It was consulted for builds 2 to 6 and the build 7 candidate, and its species counts influenced which species became outputs. On 20 December the author decided to use 1,795 of its files for training, from build 9. No later version has been, or can be, scored on it.

## Cross-validation of recent builds

In the garden files used here, BioSonic alone gave 1,004 of 1,287 labels, so the garden part mostly measures agreement with that tool.

| Threshold 0.5, 7,584 files | Species score | AP | Bat detected | False alarms | Garden false alarms |
|---|---:|---:|---:|---:|---:|
| Build 8 recipe | 68.4 % | 0.695 | 93.6 % | 6.9 % | 4.6 % |
| With all noise windows | 68.8 % | 0.707 | 92.8 % | 4.2 % | 2.2 % |
| **Build 9 recipe** | **71.7 %** | **0.725** | 93.6 % | 4.1 % | 2.9 % |

Build 10's changes were tested on cleaned files with the restored Leisler labels, so these figures are **not comparable** with the table above:

| Threshold 0.5, 7,507 files | Species score | AP | Bat detected | False alarms | Garden bats detected |
|---|---:|---:|---:|---:|---:|
| Build 9 noise labels | 69.9 % | 0.713 | 93.6 % | 3.3 % | 94.1 % |
| Cleaned and enlarged noise set | 70.1 % | 0.712 | 94.2 % | 3.6 % | 97.1 % |

Doubtful noise clips were removed and new checked ones added in the same step, so the two effects cannot be separated. The main aim, 25 % fewer garden false alarms, could not be judged: only three alarms were left for the old labels and two for the new, in 1,449 clean noise clips.

One limit set beforehand was missed: at 5 % noise, the species score fell by 0.84 points where 0.5 was allowed. It was unchanged (0.0) once the wrongly labelled noise clips were left out, but that correction was made after seeing the result. The garden test below was then used to decide.

### By species

Same cross-validation, cleaned and enlarged noise set, thresholds aiming at 5 % noise. This is the closest measurement to build 10, not build 10 itself.

| Species | Files | Places | Right species |
|---|---:|---:|---:|
| *Plecotus auritus* | 130 | 17 | 96 % |
| *Pipistrellus pipistrellus* | 1,175 | 35 | 95 % |
| *Myotis daubentonii* | 759 | 23 | 92 % |
| *Eptesicus serotinus* | 737 | 44 | 89 % |
| *Nyctalus noctula* | 523 | 27 | 87 % |
| *Myotis mystacinus/brandtii* | 334 | 19 | 86 % |
| *Rhinolophus hipposideros* | 30 | 10 | 83 % |
| *Myotis nattereri* | 81 | 22 | 80 % |
| *Pipistrellus nathusii* | 499 | 54 | 79 % |
| *Barbastella barbastellus* | 26 | 5 | 73 % |
| *Pipistrellus pygmaeus* | 22 | 8 | 68 % |
| *Nyctalus leisleri* | 371 | 38 | 56 % |
| *Myotis myotis* | 48 | 22 | 48 % |
| *Rhinolophus ferrumequinum* | 76 | 15 | 45 % |
| *Myotis emarginatus* | 241 | 14 | 39 % |
| *Plecotus austriacus* | 27 | 9 | 11 % |

*Pipistrellus kuhlii* has three files here and had none in the first test set, too few to score. The Leisler figure includes the 38 files later left out.

## The garden test

For build 10, 25 garden nights were reserved, and 330 clips drawn at random from them, one per bat pass. Two AI readers labelled them blind, at group level only. The rule was written before the final training, and each new model was tested once. Build 9's result was already known when the margins were chosen; the results of the control and build 10 were not.

Because build 9 had already trained on 33 of these clips, a **control** was trained with build 9's recipe and data but without the reserved nights. The fair comparison is between build 10 and the control. The table leaves out the 33 clips:

| Threshold 0.5, 297 clips | Build 9 | Control | **Build 10** |
|---|---:|---:|---:|
| Pipistrelle social calls found | 23 of 34 | 27 of 34 | **31 of 34** |
| Other bats, right group | 46 of 57 | 45 of 57 | **47 of 57** |
| False alarms on noise | 0 of 197 | 0 of 197 | **0 of 197** |

Nine of the 297 clips had no agreed label and are not counted. On all 330, build 10 found 32 of 35 social calls against 28 for the control, and met all six conditions.

What this does and does not show:

- The gain is four clips on four nights, with none lost. The control itself is four clips better than build 9, although its recipe was not improved (it also lacked 173 training clips). **How much of build 10's gain comes from retraining alone is unknown.**
- By the plan's own estimate, two equally good models would show a gain of three clips in 13 to 25 % of cases.
- No false alarm in 197 clips still allows a true rate of up to about 2 % for this kind of clip, if the clips are independent. Clips from one night may not be.
- It is one garden and one recorder. Species were not tested, only groups.
- The clips exist because a detector had been triggered. Missed bats are not measured.
- This test has now been used. The next version needs new nights.

## What cannot be measured yet

- False alarms per night: no continuous recordings are available.
- Performance on bats that never triggered a recording.
- Leisler's bat in the garden: there is no confirmed recording.
- An independent score for builds 8 to 10 by species.
