# Exploratory check of 48 LLM-written lists

This is a non-blind demonstration of checker behaviour. A conversational language model generated two task lists for each of the 24 test transcripts, M13–M36, in a single shared session on 25 December 2026. The references and the checker design were visible in the conversation. These lists are correlated and have no independent semantic labels. The 48 records are separate from the 432 controlled examples in the main study.

## Task

For each transcript, record one pair of task lists in speaking order. Include the speaker, the due date in YYYY-MM-DD format and an imperative action for each commitment. Preserve dates and quantities. In the literal version retain the action wording and omit the speaker prefix and due date from the action. In the paraphrased version express the same action in different words.

The [original table](lists.tsv) contains the generated lists, including discrepancies. The columns ending in 1 and 2 correspond to the first and second task. The style column describes the requested style. It does not certify correctness. No separate inference calls, independent model snapshots or independently repeated generations are claimed. The scoring stage is reproducible with the saved lists.

## Replay

From the repository root, run `python3 benchmark.py` and then `python3 score_pilot.py`. The latter reads the frozen thresholds and the test references. It rebuilds [flags.csv](flags.csv) without fitting any parameters or contacting a model. A flag of 1 means the checker rejected a list.

| Style | Lists | Exact | Lexical | Fields | Hybrid |
|---|---:|---:|---:|---:|---:|
| Literal | 24 | 1 | 1 | 1 | 1 |
| Paraphrased | 24 | 24 | 24 | 1 | 1 |

All four methods flagged both versions of M35. The transcript puts the deadline for enabling the query result cache on 11 February 2027. Both lists instead record 9 February. This is a repeated discrepancy from one context. The 23 other paraphrases preserve the owner and date pairs but still trigger exact and lexical matching. A passed field check cannot verify intent. The figures above are counts of rejections, not estimates of accuracy or model error rates.
