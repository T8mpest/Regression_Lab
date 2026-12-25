# Regression testing for meeting summaries

What if an assistant swaps two task owners but keeps every word in the report? The global token counts stay identical. In this experiment a lexical check missed all 24 such swaps. Comparing each owner with the corresponding deadline caught all 24.

This repository accompanies *Regression Testing of LLM-Based Meeting Summaries with Controlled Fault Injection*. It evaluates four automated checks on synthetic task lists. No model generated the test predictions during the benchmark.

[Study protocol](protocol.md) · [Results by fault type](results/by_variant.csv) · [Download the Ukrainian demo](https://github.com/T8mpest/Regression_Lab/raw/refs/heads/main/results/demo.html)

## Explore one meeting

Save [results/demo.html](results/demo.html) and open it locally in a browser. The file contains all 288 test cases and works offline. Select meeting **M13** and compare these variants.

| Variant in the demo | Change | What to look for |
|---|---|---|
| Протилежна дія | Hide → Show | Only one word changes. The hybrid check misses the reversal. |
| Обмін виконавцями | Alex and Max exchange tasks | A bag of words loses the link between owner and date. |
| Вільний переказ | Update 4 product descriptions → Revise copy for 4 products | The test design accepts this paraphrase. Exact and lexical matching both reject it. |

## Results

Each of 36 synthetic English meetings yields four acceptable lists and eight lists with one injected fault. All variants of the first 12 meetings are reserved for calibration. The remaining 24 meetings yield 192 faulty and 96 valid lists.

| Check | Detected | Missed | False alarms | Detection rate | Balanced accuracy |
|---|---:|---:|---:|---:|---:|
| Exact list match | 192 | 0 | 72 | 100.00% | 62.50% |
| Multiset Jaccard | 161 | 31 | 24 | 83.85% | 79.43% |
| Owner–deadline pairs | 120 | 72 | 0 | 62.50% | 81.25% |
| Hybrid | 168 | 24 | 0 | 87.50% | 93.75% |

Balanced accuracy averages the fraction of defects detected and the fraction of valid lists accepted. The hybrid method accepted all 96 valid lists. Its 24 misses were all verb reversals. The development set selected a lexical threshold of 0.90 and a hybrid threshold of 0.00. At zero, only the hybrid method’s explicit rules affect its decision.

The fault types were known when the rules were designed. Similar templates recur in both splits. These scores describe the checks on this dataset. They cannot establish how frequently any particular language model makes mistakes.

## Separate LLM pilot

[Explore the 48 saved lists and their flags](pilot/README.md). A conversational LLM wrote two lists for each test transcript in one non-blind session. The pilot reuses the thresholds from the main study. Its rejection counts are reported separately and do not enter the accuracy table.

## Reproduce the study

Python 3.10 or later with its standard library is sufficient. The reference run used Python 3.12. Download the [source archive](https://github.com/T8mpest/Regression_Lab/archive/refs/heads/main.zip) or clone the repository. Run these commands from its root.

```sh
python3 -m unittest discover -s tests -v
python3 benchmark.py
python3 demo.py
python3 score_pilot.py
```

On Windows use `py -3` in place of `python3`. In a Git checkout, run `git diff --exit-code -- data results pilot` afterwards. A clean diff means the regenerated outputs match the published snapshot. The offline commands use no credentials or external services.

## Check the numbers

| File | Contents |
|---|---|
| [scenarios.tsv](data/scenarios.tsv) | Task text, two paraphrases and the opposite verb for each scenario |
| [cases.jsonl](data/cases.jsonl) | Synthetic transcripts, reference lists, candidates and labels |
| [calibration.csv](results/calibration.csv) | Development scores for each threshold |
| [decisions.csv](results/decisions.csv) | Raw scores and rejection flags, keyed by meeting and variant |
| [metrics.csv](results/metrics.csv) | Confusion matrices, sensitivity, false alarm rate, balanced accuracy, precision and F1 |
| [paired.csv](results/paired.csv) | Differences in balanced accuracy with paired bootstrap intervals, expressed as fractions |

The optional [model experiment](extensions.md) is separate. Its outputs do not enter the reported results.

## References

1. Ribeiro et al. [Beyond Accuracy: Behavioral Testing of NLP Models with CheckList](https://aclanthology.org/2020.acl-main.442/). ACL, 2020.
2. Gabriel et al. [GO FIGURE: A Meta Evaluation of Factuality in Summarization](https://aclanthology.org/2021.findings-acl.42/). Findings of ACL-IJCNLP, 2021.
