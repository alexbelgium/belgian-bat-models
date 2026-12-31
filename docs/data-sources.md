# Data sources

[Back to the story](../README.md)

*Chapter 1: finding recordings from here.* To tune a model to Belgium, the first need was Belgian recordings, then enough others to fill the gaps.

This page describes the training list of BattyBirdNET-Belgium **build 10: 25,745 recordings**. BSG-BAT Belgium v2 used an earlier list of 21,751 recordings from the same sources, except BirdWeather.

No audio is redistributed here or with the models. The author, licence and identifier available for each recording are in the [per-recording credits](https://huggingface.co/alexbelgium/BattyBirdNET-Belgium/blob/main/credits_recordings.csv). Some original recordists could not be identified. To download the recordings again, see [below](#getting-the-original-recordings).

## Overview

| Source | Files | Who made the labels | Weight | Used for scoring? |
|---|---:|---|---|---|
| [DaSA](https://dasa.naturalsciences.be/), human-checked | 7,634 | DaSA validators | 1.0 | Yes, part |
| DaSA, checked with BioSonic | 3,493 | Software, then BioSonic | 1.0 if both agree on the species, else 0.5 | No |
| [UGent AudioMoth](https://doi.org/10.5281/zenodo.24526102) | 3,891 | Experts, after software pre-sorting | 0.75 × region | No |
| Garden recordings | 2,632 | BioSonic, and two AI readers for part | 1.0 | Yes, part |
| [Xeno-canto](https://xeno-canto.org) | 2,111 | Recordists | 0.5 × region | No |
| [BattyBirdNET Bavaria](https://github.com/rdz-oss/BattyBirdNET-Analyzer) | 2,093 | Assisted by a model | 0.5 | No |
| [ChirosetEurope](https://doi.org/10.5281/zenodo.20773227) | 1,373 | Curated by experts | 0.5 × region | No |
| [GBIF](https://www.gbif.org) (iNaturalist, Estonian Naturalists' Society) | 1,211 | Citizen science | 0.25 × region | No |
| [BatSpot](https://doi.org/10.5281/zenodo.18977979) | 709 | Researchers, call by call | 1.0 | No |
| [BirdWeather](https://www.birdweather.com/) | 598 | Relabelled from scratch by two AI readers | 0.25 | No |

**Weight** is how much a file counts in the neural networks. The linear part of the model does not use source weights.

**Region** is 1.0 for Belgium, the Netherlands, Luxembourg, Germany, the United Kingdom and France north of 46° N. Elsewhere it is 0.75, or 0.5 for horseshoe bats and pipistrelles, whose call frequency varies more between regions. GBIF files have no coordinates here, so all French ones count as neighbours.

By label type: 18,346 files name one species, 2,715 a group, 307 several species, 4,023 noise, and 354 a bat that is not an output.

## Rules for each source

### DaSA, Digital Animal Sound Archive

Royal Belgian Institute of Natural Sciences. Passive recordings from across Belgium and the North Sea, from 37 collections, under CC0 or CC BY-NC.

- 13,656 recordings were first retrieved: 9,208 with a human-checked label and 4,448 with a software label only. They are not a random sample of the archive.
- Software-only labels were not accepted alone. See [data quality](data-quality.md#dasa-software-labels-and-group-labels).
- Places less than 1 km apart are treated as one site.
- Embargoed recordings are not used.

### UGent AudioMoth

*Human-verified bat acoustics: bat calls and noise*, by J. Vandendriessche, B. Vandendriessche and M. Van De Sijpe, CC0. Recordings from Belgium, Czechia, France, the United Kingdom and Portugal.

- At most 60 files per label and site, and 15 noise files per site and day. Lifting the per-site limit was tested and lowered the average score by 0.6 points.
- The authors explain that some species labels were inferred from the only confirmed species of a group at a site. The weight is reduced for that reason.

### Garden recordings

One garden in Belgium, one recorder at 192 kHz (some clips were stored at 256 kHz), 2025 and 2026. BirdNET-Go saved a clip only when a model detected something, so **bats that were never detected are missing**. At most 15 noise files per night were taken at first; build 10 added checked noise beyond that limit.

### Xeno-canto

212 recordists. Quality A to C, echolocation, feeding or unspecified call types (no social calls), and at most 15 files per recordist and species (30 for rare species) so that no one dominates. Belgian recordings were left out, as they could duplicate DaSA. In build 7, 694 files from neighbouring countries were added, found through the ChirosetEurope catalogue.

### BattyBirdNET Bavaria

The training set of the Bavarian model by R. D. Zinck. Files with a stated confidence below 0.5 and social calls were left out, as were copies of Xeno-canto recordings already in use. For 1,120 files the original recordist could not be identified.

### ChirosetEurope

Recordings by R. Skiba (1,146, some from analogue tape) and M. Schuchmann (227, Bulgaria). At most 10 files from any one original recording.

### GBIF

Labels that a non-specialist cannot separate were widened to a group, for example most *Myotis* and all *Plecotus*. Belgian files were left out because they could not be placed relative to the DaSA sites.

### BatSpot

Danish recordings from Aarhus University with the position of each call. Only the 709 full recordings are used. The dataset's many isolated 16 ms calls do not resemble what the model receives.

### BirdWeather

Clips from 117 public stations, mostly in Belgium and neighbouring countries. **BirdWeather's own species labels were not used.** In a trial of 303 clips, two blind readers confirmed none of the 166 species labels. The trial took high-confidence detections in six categories from a limited number of stations, so it is not a general accuracy figure. The clips are useful mainly as realistic noise and for pipistrelles.

## Getting the original recordings

**[`data/recordings.csv`](../data/recordings.csv)** lists every public recording used: 23,113 for build 10 and 20,465 for BSG-BAT Belgium v2, most of them shared. It also lists the 503 files of the disputed site. The author's garden recordings are not in the list and are not public.

| Source | Where to download | What identifies a file in the list |
|---|---|---|
| DaSA | [dasa.naturalsciences.be](https://dasa.naturalsciences.be/) | Direct link to the audio file, and the DaSA detection number (10 files have the number only) |
| UGent AudioMoth | [Zenodo 24526102](https://doi.org/10.5281/zenodo.24526102) | File name in the deposit |
| Xeno-canto | [xeno-canto.org](https://xeno-canto.org) | Page of the recording (XC number) |
| BattyBirdNET Bavaria | [Archive `Bavaria_no_noise.zip`](https://cloud.h2887844.stratoserver.net/s/5LHQSC7SWqtHSMG) shared by its author | File name in the archive, and the original page when it was found |
| ChirosetEurope | [Zenodo 20773227](https://doi.org/10.5281/zenodo.20773227) | ChirosetEurope identifier |
| GBIF | [iNaturalist](https://doi.org/10.15468/ab3s5x) and [Estonian Naturalists' Society](https://doi.org/10.15468/bmk3ab) datasets | Page of the observation |
| BatSpot | [Zenodo 18977979](https://doi.org/10.5281/zenodo.18977979), folder `full_recordings` | File name in the deposit |
| BirdWeather | [birdweather.com](https://www.birdweather.com/) | Direct link to the clip |

Main columns of the list:

| Column | Meaning |
|---|---|
| `sha256` | Checksum, to confirm that a downloaded file is the one used |
| `label_origin` | For DaSA, how the label was decided (see [data quality](data-quality.md#dasa-software-labels-and-group-labels)) |
| `b10_label`, `b10_label_type`, `b10_candidates` | The label used for build 10, its type, and the species it allows. The type `negative` is a bat that is not an output |
| `b10_weight` | Source weight × region |
| `b10_role`, `bsg_v2_role` | `cv0` to `cv3`: cross-validation part in which the file is scored. `xcv0` to `xcv3`: never scored, and not used to train the model that scores that part. `train`: training only. `test`: first test set, not used for training by BSG-BAT v2. `disputed`: left out |
| `split_group` | Site, station or recordist group. Files of one group stay together |
| `bsg_v2_label`, `bsg_v2_label_type`, `bsg_v2_candidates` | The same for BSG-BAT Belgium v2, when the file was in its list |
| `b10_parts`, `bsg_v2_parts` | For a recording with several species, the label of each one, separated by `;` |
| `bsg_v2_weight` | Weight of the file in BSG-BAT Belgium v2 |

Limits for anyone redoing the work:

- **An exact copy is not possible**, because the garden recordings (2,632 files in build 10) are missing.
- The [training scripts](../scripts/README.md) are shortened versions of those really used. They were checked against the originals, but no model was trained again on the real recordings with them.
- Links can disappear. BirdWeather clips and the Bavarian archive are the most at risk.
- Each source keeps its own licence and terms: check them before downloading.

## Files per species in build 10

"Belgian files for scoring" are the human-checked DaSA and garden files that could be used for cross-validation in the final list. That exact list was never cross-validated itself; the reported results use 7,507 files from slightly earlier lists. "Places" are separate DaSA sites or garden months: a species seen in few places is poorly tested, however many files it has.

| Species | Training files | Belgian files for scoring | Places |
|---|---:|---:|---:|
| *Pipistrellus pipistrellus* | 4,163 | 1,138 | 35 |
| *Myotis daubentonii* | 1,937 | 759 | 23 |
| *Pipistrellus nathusii* | 1,769 | 493 | 54 |
| *Nyctalus noctula* | 1,663 | 520 | 26 |
| *Eptesicus serotinus* | 1,490 | 731 | 44 |
| *Nyctalus leisleri* | 1,101 | 333 | 38 |
| *Pipistrellus pygmaeus* | 1,063 | 22 | 8 |
| *Barbastella barbastellus* | 677 | 26 | 5 |
| *Myotis nattereri* | 618 | 81 | 22 |
| *Myotis mystacinus* | 579 | 300 | 19 |
| *Rhinolophus hipposideros* | 503 | 30 | 10 |
| *Pipistrellus kuhlii* | 478 | 3 | 1 |
| *Rhinolophus ferrumequinum* | 470 | 76 | 15 |
| *Myotis emarginatus* | 403 | 241 | 14 |
| *Plecotus auritus* | 388 | 130 | 17 |
| *Myotis myotis* | 309 | 48 | 22 |
| *Myotis brandtii* | 86 | 34 | 8 |
| *Plecotus austriacus* | 61 | 27 | 9 |
| *Vespertilio murinus* (not an output) | 328 | 39 | 1 |
| *Myotis dasycneme* (not an output) | 223 | 10 | 1 |
| *Myotis bechsteinii* (not an output) | 37 | 8 | 5 |

Training files include the scoring files. A file is never used to train the model that scores it. Files labelled with several species or a group are not counted, including 391 labelled *M. brandtii/mystacinus*.

## Licences

| Licence | Files |
|---|---:|
| CC0 | 9,280 |
| CC BY | 868 |
| CC BY-SA | 456 |
| CC BY-NC | 6,713 |
| CC BY-NC-SA | 4,535 |
| CC BY-NC-ND | 663 |
| BirdWeather terms | 598 |
| Author's own | 2,632 |

The models are published under CC BY-NC-SA 4.0, for non-commercial use. Three points are not legally settled, and comments are welcome:

- **No-derivatives recordings.** 663 Xeno-canto files are CC BY-NC-ND. A further 276 files of the Bavarian set, redistributed as CC BY-NC-SA, appear from their names to come from ChiroVox, where the originals are CC BY-NC-ND. They were not verified one by one. Whether a trained model is a "derivative" of a recording is unresolved.
- **Share-alike recordings.** CC BY-SA does not combine with a non-commercial licence, if a trained model counts as an adaptation.
- **BirdWeather.** There is no licence per clip. The terms allow personal, non-commercial use and restrict copying.

The author has committed to remove the 276 ChiroVox recordings and retrain if the rights holder asks. Any other rights holder with an objection can open an issue.

## Upstream models

- **BirdNET v2.4:** Kahl et al. (2021), [doi:10.1016/j.ecoinf.2021.101236](https://doi.org/10.1016/j.ecoinf.2021.101236).
- **BattyBirdNET:** R. D. Zinck, [BattyBirdNET-Analyzer](https://github.com/rdz-oss/BattyBirdNET-Analyzer).
- **BSG-BAT v0.21:** [doi:10.5281/zenodo.15495676](https://doi.org/10.5281/zenodo.15495676).
- **ONNX conversions and BirdNET-Go:** Tomi P. Hakala and contributors.
