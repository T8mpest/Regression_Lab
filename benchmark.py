"""Offline regression checks for structured meeting notes. Python 3.10+."""
import csv
import json
import random
import re
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "results"
NAMES = "Alex Maya Noor Leo Nina Max Sara Dan Iris Eva Sam Bo".split()
METHODS = ("exact", "lexical", "fields", "hybrid")
GRID = [i / 20 for i in range(21)]


def read_scenarios():
    with (DATA / "scenarios.tsv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def build(i, s):
    owner, other, third = (NAMES[(i + j) % len(NAMES)] for j in (0, 5, 9))
    day = date(2027, 1, 4) + timedelta(days=i)
    due = (day + timedelta(days=2 + i % 4)).isoformat()
    first = dict(owner=owner, due=day.isoformat(), action=s["action"])
    second = dict(owner=other, due=due, action=s["second"])
    source = (f"Lead: Let's confirm the two commitments.\n"
              f"{owner}: I will {s['action'].lower()} by {day}.\n"
              f"{other}: I will {s['second'].lower()} by {due}.")
    valid = {
        "identity": [first, second],
        "reorder": [second, first],
        "light": [dict(first, action=s["light"]), second],
        "free": [dict(first, action=s["free"]), second],
    }
    changed = re.sub(r"\d+", lambda m: str(int(m[0]) + 1), s["action"], count=1)
    opposite = s["opposite"] + " " + s["second"].split(" ", 1)[1]
    bad = {
        "owner": [dict(first, owner=third), second],
        "deadline": [dict(first, due=(day + timedelta(days=1)).isoformat()), second],
        "missing": [first],
        "extra": [first, second, dict(owner=third, due=due, action="Send the slides")],
        "swap": [dict(first, owner=other), dict(second, owner=owner)],
        "negation": [dict(first, action="Do not " + s["action"].lower()), second],
        "quantity": [dict(first, action=changed), second],
        "opposite": [first, dict(second, action=opposite)],
    }
    for defect, group in [(False, valid), (True, bad)]:
        for kind, candidate in group.items():
            yield dict(meeting=f"M{i+1:02}", split="dev" if i < 12 else "test",
                       transcript=source, reference=valid["identity"], candidate=candidate,
                       variant=kind, defect=defect)


def words(s):
    return Counter(re.findall(r"\w+", s.casefold()))


def jaccard(x, y):
    denom = sum((x | y).values())
    return sum((x & y).values()) / denom if denom else 1.0


def key(task):
    return task["owner"], task["due"]


def scores(ref, cand):
    def bag(rows):
        return words(" ".join(v for row in rows for v in row.values()))

    if len(set(map(key, ref))) != len(ref):
        raise ValueError("This benchmark requires unique (owner, due) pairs")
    same = Counter(map(key, ref)) == Counter(map(key, cand))
    hybrid = -1.0  # Hard failure even with threshold zero.
    if same:
        hybrid = 1.0
        for a, b in zip(sorted(ref, key=key), sorted(cand, key=key)):
            x, y = words(a["action"]), words(b["action"])
            if (x["not"] != y["not"] or
                    re.findall(r"\d+", a["action"]) != re.findall(r"\d+", b["action"])):
                hybrid = -1.0
                break
            hybrid = min(hybrid, jaccard(x, y))
    return dict(exact=float(ref == cand), lexical=jaccard(bag(ref), bag(cand)),
                fields=float(same), hybrid=hybrid)


def metrics(pairs):
    counts = Counter(pairs)
    tp, fn, tn, fp = (counts[p] for p in [(True, True), (True, False),
                                         (False, False), (False, True)])
    if not (tp + fn and tn + fp):
        raise ValueError("Both classes required")
    tpr, fpr = tp / (tp + fn), fp / (tn + fp)
    return dict(tp=tp, fn=fn, tn=tn, fp=fp, recall=tpr, fpr=fpr,
                balanced_accuracy=(tpr + 1 - fpr) / 2,
                precision=tp / (tp + fp) if tp + fp else 0,
                f1=2 * tp / (2 * tp + fp + fn))


def evaluate(rows, method, threshold):
    return metrics((r["defect"], r["scores"][method] < threshold) for r in rows)


def calibrate(dev, method):
    if not dev or any(r["split"] != "dev" for r in dev):
        raise ValueError("Development rows only")
    if method in ("exact", "fields"):
        return 1.0

    def objective(t):
        m = evaluate(dev, method, t)
        return round(m["balanced_accuracy"], 12), -m["fp"], -t

    return max(GRID, key=objective)


def paired(test, thresholds):
    """Paired differences with the meeting as the resampling unit."""
    delta = []
    for mid in sorted({r["meeting"] for r in test}):
        rows = [r for r in test if r["meeting"] == mid]
        ba = {m: evaluate(rows, m, thresholds[m])["balanced_accuracy"] for m in METHODS}
        delta.append([ba["hybrid"] - ba[m] for m in METHODS[:-1]])
    rng = random.Random(2027)
    samples = [[] for _ in METHODS[:-1]]
    for _ in range(5000):
        batch = rng.choices(delta, k=len(delta))
        for values, col in zip(samples, zip(*batch)):
            values.append(sum(col) / len(col))
    estimates = {}
    for method, values, col in zip(METHODS[:-1], samples, zip(*delta), strict=True):
        values.sort()
        estimates[method] = {"delta": mean(col), "lo": values[125], "hi": values[4874]}
    return estimates


def write_csv(name, rows):
    with (OUT / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def run():
    OUT.mkdir(exist_ok=True)
    records = [r for i, s in enumerate(read_scenarios()) for r in build(i, s)]
    with (DATA / "cases.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            r["scores"] = scores(r["reference"], r["candidate"])
    dev = [r for r in records if r["split"] == "dev"]
    thresholds = {m: calibrate(dev, m) for m in METHODS}
    test = [r for r in records if r["split"] == "test"]
    summary = {m: evaluate(test, m, thresholds[m]) for m in METHODS}
    write_csv("metrics.csv", [dict(method=m, threshold=thresholds[m], **summary[m])
                              for m in METHODS])
    write_csv("decisions.csv", [
        dict(meeting=r["meeting"], split=r["split"], variant=r["variant"],
             defect=int(r["defect"]), **{m+"_score": v for m, v in r["scores"].items()},
             **{m+"_flag": int(r["scores"][m] < thresholds[m]) for m in METHODS})
        for r in records])
    grouped = {}
    for row in test:
        grouped.setdefault(row["variant"], []).append(row)
    variants = []
    for kind, group in grouped.items():
        flags = {m: sum(r["scores"][m] < thresholds[m] for r in group) for m in METHODS}
        variants.append(dict(variant=kind, defect=int(group[0]["defect"]),
                             count=len(group), **flags))
    write_csv("by_variant.csv", variants)
    write_csv("calibration.csv", [dict(method=m, threshold=t, **evaluate(dev, m, t))
                                  for m in ("lexical", "hybrid") for t in GRID])
    write_csv("paired.csv", [dict(comparator=m, **v) for m, v in paired(test, thresholds).items()])
    print((OUT / "metrics.csv").read_text(encoding="utf-8"))


if __name__ == "__main__":
    run()
