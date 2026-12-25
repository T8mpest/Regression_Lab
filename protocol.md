# Evaluation protocol

## Research question

Which checks detect altered commitments while accepting harmless rewording and reordering? When a summarisation system changes, a reference list stands for the accepted output and a candidate stands for a possible new output. This experiment evaluates the checks under controlled changes. It does not compare deployed model versions.

## Data and split

The 36 English scenarios are synthetic. Each contains two tasks, distinct owners and deadlines in ISO format. The transcript and the reference list come from the same scenario. The input of each check consists solely of the two task lists. Neither the transcript, the label nor the transformation name is a feature.

The generator creates the following variants for every meeting.

| Expected decision | Variants |
|---|---|
| Accept | Unchanged list, reversed order, small edit, free paraphrase |
| Reject | Wrong owner, deadline shifted by one day, missing task, added task, exchanged owners, explicit negation, incremented quantity, opposite verb |

Labels follow the transformations. Synthetic paraphrases were treated as equivalent by construction, without independent human review. Numbers are written as digits. The only explicit negation tested is “do not”. For the swapped-owner case the dates stay with their original actions.

Meetings M01–M12 supply 144 development cases. Meetings M13–M36 supply 288 test cases. The splits share the same transformation families and contain the same ratio of defective to valid lists. All variants of a given meeting stay together.

## Scoring and calibration

A positive prediction means the checker flags an error. Scores at or above the threshold pass.

1. **Exact** compares ordered lists of parsed records. The order of object keys is immaterial.
2. **Lexical** pools the case-folded word and number tokens of all values, including the owners and date components. Multiset Jaccard divides the sum of the minimum token frequencies by the sum of the maximum frequencies. Two empty multisets have similarity 1.
3. **Fields** compares multisets of owner–deadline pairs. It ignores descriptions.
4. **Hybrid** first requires identical pairs. Within each aligned pair it requires equal sequences of digit groups and equal counts of the word “not”. A failed requirement scores −1. Otherwise the score is the smaller of the two action-level Jaccard similarities. This rule assumes that each reference pair identifies a single task.

Exact and fields use binary scores with threshold 1. For the other checks, the algorithm searches 0.00 to 1.00 in steps of 0.05 on development data only. It maximises balanced accuracy. Ties are resolved by fewer false alarms and then the lower threshold. The test data do not determine the operating point.

## Aggregation

For each method, TP and FN count flagged and missed defects. FP and TN count rejected and accepted valid lists. Sensitivity is TP / (TP + FN), specificity is TN / (TN + FP), and balanced accuracy is their mean. The false alarm rate is one minus specificity. The CSV files report fractions. Multiply a difference by 100 for percentage points.

For each comparator, compute the hybrid minus comparator difference in balanced accuracy per test meeting. Draw 24 meeting IDs with replacement 5,000 times using seed 2027, keeping each meeting’s 12 variants together. Average the paired differences for each draw. Because every meeting has the same class counts, this equals the difference between the two pooled balanced accuracies. The central 95% interval uses the 126th and 4,875th ordered draws, counting from one.

## Limits

The rules were designed with knowledge of the fault families. There are only 24 test meetings, all generated from a common pattern. The bootstrap captures variation within that design. Identical counts across meetings can produce an interval of zero width. The results cannot quantify uncertainty for new languages, failure types or deployment conditions. Independent annotation and unseen outputs are needed for external validation.
