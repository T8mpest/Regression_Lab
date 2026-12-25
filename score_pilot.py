"""Replay a fixed, non-blind set of LLM-written task lists. No network calls."""
import csv
import json
from collections import Counter

from benchmark import DATA, METHODS, OUT, ROOT, scores

PILOT = ROOT / "pilot"


def read_rows(path, delimiter=","):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter=delimiter))


def evaluate():
    with (DATA / "cases.jsonl").open(encoding="utf-8") as stream:
        refs = {r["meeting"]: r["reference"] for r in map(json.loads, stream)
                if r["split"] == "test" and r["variant"] == "identity"}
    cutoffs = {r["method"]: float(r["threshold"]) for r in read_rows(OUT / "metrics.csv")}
    inputs = read_rows(PILOT / "lists.tsv", "\t")
    expected = Counter((mid, style) for mid in refs for style in ("literal", "paraphrase"))
    if Counter((r["meeting"], r["style"]) for r in inputs) != expected or len(refs) != 24:
        raise ValueError("Expected one pair per test meeting")
    result = []
    for row in inputs:
        candidate = [{k: row[k + i] for k in ("owner", "due", "action")} for i in ("1", "2")]
        raw = scores(refs[row["meeting"]], candidate)
        flags = {m: int(raw[m] < cutoffs[m]) for m in METHODS}
        result.append(dict(meeting=row["meeting"], style=row["style"],
                           jaccard=raw["lexical"], **flags))
    return result


if __name__ == "__main__":
    result = evaluate()
    with (PILOT / "flags.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(result[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(result)
    for style in ("literal", "paraphrase"):
        group = [r for r in result if r["style"] == style]
        print(style, "lists flagged", {m: sum(r[m] for r in group) for m in METHODS})
        print("Lexical score range", min(r["jaccard"] for r in group), max(r["jaccard"] for r in group))
