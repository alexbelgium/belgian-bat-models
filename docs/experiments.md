# Experiment log

[Back to the story](../README.md)

*Chapter 4, continued: what was tried and what failed.* Most of the way to a local model was made of small tests, many of them unsuccessful.

What was tried, including what did not work. "Points" are differences in the [species score](evaluation.md#words-used), and square brackets give the 95 % interval.

## BattyBirdNET-Belgium

| Question | Result | Decision |
|---|---|---|
| Does a separate threshold per species help? | No. 59.0 % with thresholds chosen on other data, against 62.7 % with a single one | Single threshold |
| Is the newer BirdNET+ v3.0.1 network better? (build 5) | On the first test, 81 % against 79 %, but about 5.7 times the computing cost | Not used |
| Does averaging with a linear classifier help? (build 7) | +2.4 [+0.5, +3.5] in cross-validation. On the test, garden bats detected fell by 3.5 points, with 3 allowed. The thresholds differed (0.59 against 0.5 for build 6), and garden false alarms also fell, from 9–10 % to 4 % | Rejected as build 7. Used from build 8, after garden recordings were added |
| Does adding noise windows that fooled the model help? | Gains no larger than random variation | Dropped |
| Does using every UGent recording help, without a limit per site? | −0.6 points | Limit kept |
| Does teaching noise as whole recordings help? | False alarms at 0.5 from 6.9 to 4.2 % | Adopted in build 9 |
| Do the former test files and other new data help? | +2.9 [+0.9, +5.3]. All five conditions met | Adopted in build 9 |
| Does cleaning and enlarging the garden noise set help? (effects not separated) | On two held-out blocks of December nights, social calls found rose from 54 to 70 of 87. The species score fell 0.84 points with 0.5 allowed, and 0 once disputed noise clips were left out, a correction made after seeing the result | Adopted in build 10 after the garden test, where it found four more social calls than the control |
| Does giving social calls three times the weight help? | +4 of 87, with 10 required | Rejected |
| Does reporting "a pipistrelle" when no species is sure help? | +9 of 87, with more false alarms | Rejected |
| Do 154 more checked garden clips help? | +3 of 87, with 10 required | Rejected |
| BirdNET+ v3 again, for build 10 | +3.2 [−1.0, +6.1] without horseshoe bats, but fewer garden bats. Much better on *R. ferrumequinum* (43 to 96 %). Whole recipes were compared on part of the files, and 125 files were missing for v3 | Failed its rule |
| Do the restored Leisler labels help? | Leisler unchanged (206 to 207 of 371); DaSA serotines 606 to 590 of 669 from the labels alone, 585 after the noise was cleaned | Kept, because they are the human labels |
| Does correcting the microphone's weak frequencies help? | Recorded background is about 2 dB lower at 28 kHz and 5 dB lower at 55 to 72 kHz than at 40 to 46 kHz. This is not a calibrated measurement. The correction did not help. The written rule formally passed only because it compared different thresholds | Not used |

## BSG-BAT Belgium

| Question | Result | Decision |
|---|---|---|
| Is the original network usable with only a new last part? | 11 to 14 points fewer bats detected than BattyBirdNET build 6 | Improve first |
| Does teaching noise as whole recordings help? | The gap falls to 1 to 2 points | Adopted; full training justified |
| Does adding the original network's own species scores help? | No | Dropped |
| Is a 256 kHz recorder worth it? (simulated on DaSA files) | Large gain for *R. hipposideros* (63 to 90 %), none overall, and a loss for *M. mystacinus/brandtii*. Garden bats detected fell from 90.5 to 88.1 %, only because the thresholds changed. The network had not been trained for that rate | 192 kHz kept |
| Does retraining all layers help? (v1) | Against retraining only the last layers: +1.7 [−0.9, +4.9] on species, +2.2 [+0.8, +4.9] on bats detected. Against BattyBirdNET build 6: +4.0 [−4.5, +7.4] on all sites, not established, and 8.7 points worse in the garden | Published as experimental |
| Does mixing in recorder noise help? | Corrected mixing (v3) was 2.6 points better than no mixing at the garden noise target, but slightly worse at 0.5 (82.5 against 83.2 %), in one run. v2 had no matching control | Kept in v2, not proven |
| Does correcting the mixing help? (v3, v3b) | 2.2 points below v2 | Rejected |
| Does shifting scores towards serotine help? | More serotines found, but false ones rose from 42 to 61 | Rejected |

## Departures from the rules

Rules only help if exceptions are visible.

- **Build 7** failed one cross-validation condition (garden detection −0.9 points). The author allowed it to go on to the test, where it failed and was rejected.
- **Build 9:** 204 clips were added and 88 labels corrected after the cross-validation, so that exact list was not tested.
- **Garden test of build 10:** build 9 had trained on 33 of the 330 clips, so it is not a fair comparison. The control was trained for that reason.
- **Build 10** missed one cross-validation limit, as described in [evaluation](evaluation.md#cross-validation-of-recent-builds). Its exact training list was not cross-validated either.
- **BSG-BAT Belgium v2:** the stopping rule selected no epoch, and the author chose one from an analysis on older files.
- **Microphone correction:** the rule passed but was judged faulty, and the change was not adopted.

## Studies on data

| Study | Finding |
|---|---|
| BirdWeather species labels | 0 of 166 confirmed by blind reading. These were selected high-confidence detections in six categories, from a limited number of stations |
| Garden recordings with a Leisler label from BirdNET-Go | Among 276 clips deliberately chosen from May to August 2026, 119 nyctaloids and 151 noise. The label is a trigger, not an identification |
| Foreign recordings for serotine and Leisler | In a small test using call measurements only, adding foreign data lowered garden serotines from 89 to 74 % of 38. Not tested with the real model |
| Remaining DaSA files | Almost nothing new for rare species. 450 files labelled as pipistrelle social calls and 1,500 labelled as noise were retrieved for a future build. Both readers confirmed social calls in 24 of 32 sampled, and some "noise" files hold bats |
