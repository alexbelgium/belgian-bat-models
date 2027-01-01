# Tuning a bat model to one place, for BirdNET-Go

*How two bat models were adapted to Belgium, and to one garden in it: what worked, what failed, and how you could do the same for your area.*

## The starting point

A microphone in a Belgian garden listens every night. [BirdNET-Go](https://github.com/tphakala/birdnet-go) analyses the sound live on a small home computer, and says which bats are flying.

But the available models were not made for this place. On the first test recordings from Belgian sites, the Bavarian model used by BirdNET-Go noticed 74 % of the bat files and averaged 47 % correct across species. On the garden's noise clips it reported a bat in 48 %. (These clips had been saved because a detector reacted, so they are harder than ordinary noise.)

Bats do not change at the border. What changes is the list of species, the background noise and the recorder. So the question was: **can a model be tuned to one area, using mostly public recordings and home equipment?**

## Chapter 1: finding recordings from here

The best source was Belgian: DaSA, the national animal sound archive. Belgian recordings alone were too few for some species, so seven other public sources were added, with less weight when they were less certain or came from further away. The garden added its own bats and, just as useful, its own noise.

Build 10, the current model, uses about 25,700 recordings. → [Data sources](docs/data-sources.md), with [links to the original recordings](docs/data-sources.md#getting-the-original-recordings)

## Chapter 2: doubting the labels

A model repeats the mistakes of its labels, so they were checked before being trusted. Doubtful species were widened to a group ("a *Myotis*"), given less weight, or left out. A second tool, BioSonic, reviewed the labels that no person had confirmed. Two AI readers looked at selected clips without seeing the existing answer.

This turned up real problems: files that had never been read, codes that had been misunderstood, a site with 458 questionable serotines, and bats hidden among the garden's "noise". → [Data quality](docs/data-quality.md)

## Chapter 3: teaching the model

Two routes were tried:

| Model | Idea | Current version | Role |
|---|---|---|---|
| [BattyBirdNET-Belgium](https://huggingface.co/alexbelgium/BattyBirdNET-Belgium) | Slow the sound down so that BirdNET, a bird model, can hear it. Train only a small bat classifier on top | build 10 (23 December 2026) | Main model |
| [BSG-BAT Belgium](https://huggingface.co/alexbelgium/BSG-BAT-Belgium) | Take a network designed for bats, by a University of Helsinki team, and retrain it | v2 (17 December 2026) | Experimental second opinion |

Both were prepared for the real recorder, which hears nothing above 96 kHz. Both answer with 17 bats: 16 species, and one shared answer for whiskered and Brandt's bats.

One of the most useful steps was about noise, not bats. Treating each noise recording as a whole, so that the model learns from its most bat-like moment, cut false alarms from 6.9 % to 4.2 % of noise files. → [How BattyBirdNET-Belgium was built](docs/battybirdnet-belgium.md), [how BSG-BAT Belgium was built](docs/bsg-bat-belgium.md)

## Chapter 4: trying to prove it wrong

It is easy to believe in your own model. So sites used for scoring were kept out of training, and from build 7 on the condition for success was generally written before the result was known.

```mermaid
flowchart LR
  A[Recordings from 8 public<br/>sources and one garden] --> B[Label checks<br/>and exclusions]
  B --> C[Split by site and month]
  C --> D[Training]
  D --> E[Cross-validation on<br/>sites not trained on]
  E --> F{Rule written<br/>beforehand met?}
  F -- yes --> G[Final model, then<br/>author's decision to publish]
  F -- no --> H[Keep the<br/>previous version]
```

Several ideas failed. A newer BirdNET network was too slow, build 7 missed too many garden bats, and v3 of BSG-BAT Belgium did not beat v2. → [Evaluation](docs/evaluation.md), [experiment log](docs/experiments.md)

## Where it stands

**Tuning to the area helped.** Here are the three models already available and the two Belgian ones, scored on the same 7,507 recordings from Belgian sites and the garden:

| Each at its usual threshold | Bat noticed | Right species | False alarms |
|---|---:|---:|---:|
| BattyBirdNET Bavaria | 70 % | 37 % | 19 % |
| BattyBirdNET Europe | 90 % | 39 % | 60 % |
| Original BSG-BAT | 81 % | 37 % | 20 % |
| BSG-BAT Belgium v2 | **95 %** | **70 %** | 10 % |
| **BattyBirdNET-Belgium build 10** | 94 % | **70 %** | **4 %** |

"Right species" is the average over 16 species, and false alarms are the share of noise files. The two Belgian rows come from cross-validation: each file is scored by a model with the same recipe that had not trained on it, not by the exact published file.

The published build 10 was then compared on garden clips from nights that neither Belgian model had trained on:

| In the garden | Right group of bats (91 clips) | False alarms (197 noise clips) |
|---|---:|---:|
| BattyBirdNET Bavaria | 49 % | 39 % |
| BattyBirdNET Europe | 44 % | 51 % |
| Original BSG-BAT | 23 % | 34 % |
| BSG-BAT Belgium v2 | 79 % | **0 %** |
| **BattyBirdNET-Belgium build 10** | **86 %** | **0 %** |

The comparison is not fully fair to the three other models:

- They were not made for Belgium, and a species they do not know counts as an error. Some of their answers also cover two species. Counting those pairs as one raises their species score to about 45 %, and build 10's to 76 %.
- The Belgian models had learned from the same garden microphone, in other months. That is the purpose of tuning, but it is an advantage only there.
- The garden clips exist because a detector had reacted, probably often the Bavarian model itself. Its false alarms there are therefore likely to be overstated.
- BSG-BAT ran through re-written sound processing, so these are not official results.

Being stricter does not close the gap. With thresholds set to allow about 5 % false alarms, build 10 still gets 71 % of species right, against 29 % for Bavaria and 30 % for the original BSG-BAT. The Europe model stayed above that noise level at every threshold up to 0.99. → [Full comparison, by species](docs/evaluation.md#all-models-on-the-same-files)

What later tests show:

- **Common species are recognised well, others are not.** In cross-validation, build 10's recipe was right for about 95 % of common pipistrelle files and 88 % of serotine files, but 56 % of Leisler's bat, 39 % of Geoffroy's bat and 11 % of grey long-eared bat files.
- **In the garden, build 10 is a small step forward.** It found 31 of 34 pipistrelle social calls, against 27 for a comparison model, with no false alarm on 197 noise clips. Part of that gain may be chance.
- **BSG-BAT Belgium is weaker overall in this garden**, but much better in cross-validation for the greater horseshoe bat, which was never recorded there.

## What the story does not prove

- **No bat expert has checked the garden test.** Its labels come from two AI readers, and most other garden labels from BioSonic alone.
- **The original test set has been used up**: it guided the early builds, then became training data.
- **Rare species are poorly tested.** Kuhl's pipistrelle has three Belgian files for scoring.
- **False alarms per night are unknown**, because only pre-selected clips were available.
- **One garden is one garden.** Results may differ with another recorder or another place.

The models are for hobby and research use. They do not replace an expert for impact assessments.

## Doing this for your own area

What this project would suggest, from its own experience:

1. **List the species of your area**, and leave out those with too few recordings to test.
2. **Look for a national or regional archive first**, then add recordings from neighbouring countries with less weight.
3. **Collect your own noise.** Check that it holds no bats: here, some did.
4. **Set test sites and nights aside before training**, and never train on them.
5. **Imitate your recorder.** Reduce recordings to its sampling rate.
6. **Start with the small classifier.** It can be trained without a graphics card, and BirdNET-Go already supports this type of model.
7. **Write down what would count as success** before looking at the result.

## The next chapter

The story is not finished, and field knowledge of bat calls is what it lacks most. You do not need to know machine learning to help. See the [open questions](docs/open-questions.md) and [how to contribute](CONTRIBUTING.md), or open an [issue](../../issues) to challenge a choice, report an error or suggest a data source.

This repository holds the explanations, the [list of public recordings used](data/recordings.csv) and the [training scripts](scripts/README.md). It contains no audio or model files. The models currently run in [a fork of BirdNET-Go](https://github.com/alexbelgium/birdnet-go).

## Credits and licence

This work rests on BirdNET, BattyBirdNET, BSG-BAT, BirdNET-Go and many recordists. See [data sources](docs/data-sources.md) and the full [credits file](https://huggingface.co/alexbelgium/BattyBirdNET-Belgium/blob/main/CREDITS.md). The text here is under CC BY 4.0, and the code in `scripts/` under the [MIT licence](scripts/LICENSE). The models are under CC BY-NC-SA 4.0, for non-commercial use only.

AI assistants (Claude and OpenAI Codex) did much of the coding, analysis, blind clip reading and drafting, under the author's direction. The author made the decisions on data, adoption and publication.
