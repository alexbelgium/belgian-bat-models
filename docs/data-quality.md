# Data quality

[Back to the story](../README.md)

*Chapter 2: doubting the labels.* With the recordings collected, the next question was whether their labels could be believed.

A model repeats the errors of its labels. This page explains who decided what each recording contains, how that was checked, and what was found to be wrong.

## Principles

1. **Trust depends on the source.** The author's order was DaSA, BatSpot, garden recordings, Bavaria, then Xeno-canto. Later sources were placed on the same scale.
2. **When unsure, say less.** A doubtful species label becomes a group label.
3. **A software label alone is not enough** for DaSA files.
4. **A bat call is never noise.** This includes social calls. The rule was broken by accident in early builds and corrected in build 10.
5. **Same sound, one copy.** Identical files are removed across all sources. Re-encoded or shortened copies may remain.

## Checks made on every file

- The file opens. If its stated sampling rate is below 100 kHz, it is assumed to be slowed down ten times. This is a guess: the sources do not record it.
- Its checksum is unique.
- Its site or month is known where it is needed for the [split](evaluation.md#keeping-test-data-apart).
- Its licence is recorded.

## The tools used for checking

**BioSonic** is an external automatic identification tool for bat calls. The author trusts it, but the project has not measured its accuracy independently. It has known gaps: in the results seen here it never named *Plecotus austriacus* or *Myotis myotis*, and it never named Leisler's bat alone, only "Leisler or noctule" or the wider nyctaloid group.

**Blind reading by two AI systems.** Claude and OpenAI Codex each received the spectrograms and automatic measurements of a clip, without the existing label or the other's answer. They could choose a species, a group, noise, a social call or "unsure". A label was normally kept only if both agreed. This has limits:

- they are not bat experts, and they read images and measurements, not sound;
- they saw the same images, so they can make the same mistake;
- they agreed on the group for 318 of 330 garden test clips, but agreement is not proof;
- on serotine against Leisler, both failed a control test (see below).

## How labels were checked, by source

### DaSA files with a human check

The human label is the reference and is normally kept, even if BioSonic disagrees. The exceptions are:

- 321 files labelled "*Nyctalus* sp." that BioSonic called serotine or parti-coloured bat were widened to "nyctaloid", which fits both opinions;
- group labels were made more precise in some cases, when BioSonic named a species inside the group;
- one file that BioSonic called noise with at least 90 % confidence was removed.

No human species label was replaced by another species.

### DaSA software labels and group labels

Files with a software label, and files where a person gave only a group, were submitted to BioSonic:

| Result | Action | Files in build 10 |
|---|---|---:|
| Both agree | Kept, full weight | 1,527 |
| BioSonic is more precise than DaSA's group, and compatible with it | BioSonic's label (a species, a smaller group or several species), lower weight | 1,095 |
| They disagree, and BioSonic's confidence is above 50 % | BioSonic's label, lower weight | 680 |
| BioSonic only gives a group containing DaSA's species | DaSA's label, lower weight | 163 |
| BioSonic does not know the species but agrees on the genus | DaSA's label, lower weight | 28 |
| BioSonic hears noise, has low confidence, or contradicts a human | Not used | – |

These files are used for training only, never for scoring.

### Garden recordings

Most have a label from BioSonic alone. In a review of 1,287 garden clips used for scoring, this was the case for 1,004 (78 %). **Garden cross-validation scores therefore mostly measure agreement with BioSonic.** The reserved garden test avoids this by using the blind readings instead.

"Social call" clips are labelled only as *Pipistrellus* sp. At the author's choice, the few clips identified as parti-coloured bat are counted as serotine.

### Other sources

Labels from UGent, BatSpot, ChirosetEurope, Xeno-canto, Bavaria and GBIF were taken as published, within the limits given in [data sources](data-sources.md). They were not checked file by file. They are never used for scoring, so an error there can harm the model but cannot flatter its results.

## Errors found and corrected

| Problem | Consequence | Action |
|---|---|---|
| 291 files could not be opened because of a wrong extension or a damaged ending | Silently missing from build 1, including 141 Leisler's bats | Reader corrected in build 2 |
| BioSonic's "a, b" was read as "a or b" when it means "a and b" | 243 files taught wrongly | Corrected before builds 5 and 6 |
| A BioSonic code for *P. nathusii* was read as "*P. kuhlii* or *P. nathusii*" | 105 garden files labelled too vaguely | Corrected before builds 5 and 6 |
| Garden "noise" that contained bats or social calls | Build 9 learned from 82 suspected clips that they were noise | 145 clips removed in build 10 |
| A mixing error in BSG-BAT Belgium v2 | Unrealistic background in some examples | Known; corrected versions did not pass their rule |

For the garden noise, a clip was removed if **either** reader saw a bat or a social call, or was unsure. Of 40 clips picked at random from the rest, none was judged a bat by both. In a later check of 100 others, again none was confirmed.

## Disputed labels

### One DaSA site with 458 serotine labels

Every model tested failed on all 458 files. BioSonic called 280 of them noise, 166 another species (153 *P. pipistrellus*), 11 an unspecified bat and one a serotine. No expert has settled the matter. All 503 files of that site are left out of training, and results are given with and without it. Setting them aside raises the score, so both figures are published: see [evaluation](evaluation.md#the-first-test-set).

### 216 Leisler labels at three sites

BioSonic often heard a serotine where a person had labelled Leisler's bat.

1. The files were first widened to "nyctaloid".
2. This also **removed the hardest files from the score**, which made the model look better: 81 % correct on 155 files, against 58 % on all 371.
3. The author restored the human label.
4. For 44 files where BioSonic heard no large bat at all, both readers looked again. 34 held no such bat, 4 were unclear and 6 did. The 34 and the 4 were left out, and 178 kept.

### Can serotine and Leisler's bat be told apart from these labels?

A blind check of 100 files was attempted, with 24 known recordings as a control. Neither reader passed the control: Claude named 6 of 12 known Leisler's bats correctly, Codex 1 of 12. The result was discarded and no label was changed. **This needs a human expert.**

## What has not been done

- No independent check by a bat specialist of the garden clips, the disputed sites or a sample of the sources.
- No training run without any BioSonic-derived label, which would show how much the model depends on that tool.
- No search for re-encoded duplicates across sources.
- No measurement of BioSonic's accuracy on Belgian recordings with a confirmed identity.
