# Open questions

[Back to the story](../README.md)

*The next chapter.* What remains uncertain, and where local knowledge would change the story most.

These are the points where outside review would help most. Please open an [issue](../../../issues) with the number of the question.

## Data and labels

1. **Serotine or Leisler's bat?** Leisler files are called serotine in 77 of 371 cases, and 68 of those come from three sites with disputed labels. At other sites the figure is 9 of 155. Is the model wrong, or are the labels? Would a shared "serotine or Leisler" answer be more honest?
2. **Is BioSonic used too much?** It provides or confirms many training labels and most garden labels. The model may be learning its habits. What independent reference would be suitable?
3. **Can AI readers label a test set?** The garden test depends on two of them agreeing. How many clips should an expert check to know whether this is acceptable?
4. **Are the distant recordings useful?** Danish, Mediterranean and Balkan files add rare species but also other dialects, habitats and equipment. The weights are reasoned guesses.
5. **Which rare species could become reliable outputs?** A proposed minimum is 20 trusted Belgian or neighbouring files from 8 independent sites for testing, and 100 files from 15 recording groups for training. *M. bechsteinii*, *M. dasycneme* and *V. murinus* do not reach it.

## Method

6. **Is a bird network a good base for bats?** Slowing sound 5.33 times fits BirdNET's input. It also means that a window holds only 0.56 s, often too short to see the rhythm of a large bat's calls.
7. **Are the right windows chosen?** For ordinary bat files, the loudest three are used for training. (BatSpot files use the annotated calls, and noise files use every window.) Loud insects or electronics may be picked instead of faint bats.
8. **How should several bats in one file be handled?** Other species are taught as absent at 0.3 of the normal weight. This value was not optimised.
9. **Should scores be calibrated?** One threshold serves all species, although their reliability differs.
10. **What about calls above 96 kHz?** A 192 kHz recorder cannot capture the lesser horseshoe bat's main frequency, at 105 to 112 kHz. A weaker component near 54 kHz remains in most windows. Is that enough for a reliable identification?

## Evaluation

11. **How should the next test be built?** The current idea is new nights, never used for training, with a rule fixed in advance. Whole nights would also give false alarms per night.
12. **Are the intervals realistic?** Some species come from very few places. The 39 *V. murinus* files for scoring in the final list all come from one site.
13. **Is the species score the right goal?** It gives a species with 22 files the same importance as one with 1,175. A home user may care more about common species and false alarms.

## Legal

14. **Do no-derivatives, share-alike and BirdWeather terms affect a trained model?** See [licences](data-sources.md#licences).
