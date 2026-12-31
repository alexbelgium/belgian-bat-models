# How the Belgian bat models were made

This repository explains how two bat sound classifiers for Belgium were built, what they were trained on, how the data were checked, and how well they work. It is written so that others can question the method, suggest better data, or find mistakes. It contains documentation and the [list of public recordings used](data/recordings.csv), with a link or identifier for each. There is no audio and no model file.

| Model | What it is | Current version | Role |
|---|---|---|---|
| [BattyBirdNET-Belgium](https://huggingface.co/alexbelgium/BattyBirdNET-Belgium) | A small bat classifier on top of the BirdNET v2.4 network | build 10 (23 December 2026) | Main model |
| [BSG-BAT Belgium](https://huggingface.co/alexbelgium/BSG-BAT-Belgium) | The University of Helsinki's BSG-BAT network, retrained on Belgian data | v2 (17 December 2026) | Experimental second opinion |

Both run live in [BirdNET-Go](https://github.com/tphakala/birdnet-go) (through [a fork](https://github.com/alexbelgium/birdnet-go)) on a small home computer. Both report 17 bats: 16 species, and one shared answer for whiskered and Brandt's bats.

## The method in short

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

1. **Collect.** About 25,700 recordings are used for build 10. The largest source is DaSA, the Belgian animal sound archive.
2. **Check.** Sources are trusted to different degrees. Uncertain labels are widened to a group ("a *Myotis*"), given less weight, or left out.
3. **Separate.** Recordings from one place, or one month in the garden, stay together, so a model is never scored on recordings close to those it learned from. DaSA sites are held out by place. The garden is a single place, so it is held out by month.
4. **Train.** Each recording is one example, even if only part of it holds a bat. Noise is taught as carefully as bats.
5. **Decide.** From build 7 on, the condition for adopting a change was generally written before the result was known. Several candidates failed and were not published. The exceptions are listed in the [experiment log](docs/experiments.md).

## How good are they?

- **Species are recognised unevenly.** On Belgian sites held out of training, a model very close to build 10 names the right species for about 95 % of common pipistrelle files and 89 % of serotine files, but only 56 % of Leisler's bat, 39 % of Geoffroy's bat and 11 % of grey long-eared bat files. The garden part of these scores mostly measures agreement with an automatic tool, BioSonic.
- **In one garden, build 10 is a small step forward.** On 297 clips it found 31 of 34 pipistrelle social calls, against 27 for a control trained the old way, with no false alarm on 197 noise clips. The control itself found four more than build 9 without any improvement to the recipe, so part of the gain may be chance.
- **BSG-BAT Belgium is weaker overall** for that garden, but much better for the greater horseshoe bat in cross-validation (99 % of 76 files, against 43 % for build 9). That species was never recorded in the garden.

## What to be careful about

- **No bat expert has independently checked the garden test.** Its labels come from two AI systems reading spectrograms separately.
- **The original test set has been used up.** It guided builds 2 to 7, then became training data. New nights are needed for an independent test.
- **Rare species are poorly tested.** Kuhl's pipistrelle has three Belgian files for cross-validation, all from one site, and had none in the original test set.
- **Serotine and Leisler's bat** are often confused, and some of their labels are disputed.
- **False alarms per night are unknown.** Only pre-selected clips were available, not whole nights.

The models are for hobby and research use. They do not replace an expert for impact assessments.

## Read more

| Page | Content |
|---|---|
| [BattyBirdNET-Belgium](docs/battybirdnet-belgium.md) | How the main model works and how it was built |
| [BSG-BAT Belgium](docs/bsg-bat-belgium.md) | How the second model was retrained, and why v3 was rejected |
| [Data sources](docs/data-sources.md) | Where each recording comes from and [how to get it](docs/data-sources.md#getting-the-original-recordings), licences, weights, number of files per species |
| [Data quality](docs/data-quality.md) | How labels were made and double-checked, what was excluded, errors found |
| [Evaluation](docs/evaluation.md) | How test data were kept apart, measures, results and their limits |
| [Experiment log](docs/experiments.md) | What was tried, including what failed |
| [Open questions](docs/open-questions.md) | Where review would help most |

## Comment or contribute

Open an [issue](../../issues) to challenge a choice, report an error or suggest a data source. [CONTRIBUTING.md](CONTRIBUTING.md) says what is most useful. You do not need to know machine learning: field knowledge of bat calls is what this project lacks most.

## Credits and licence

This work rests on BirdNET, BattyBirdNET, BSG-BAT, BirdNET-Go and many recordists. See [data sources](docs/data-sources.md) and the full [credits file](https://huggingface.co/alexbelgium/BattyBirdNET-Belgium/blob/main/CREDITS.md). The text here is under CC BY 4.0. The models are under CC BY-NC-SA 4.0, for non-commercial use only.

AI assistants (Claude and OpenAI Codex) did much of the coding, analysis, blind clip reading and drafting, under the author's direction. The author made the decisions on data, adoption and publication.
